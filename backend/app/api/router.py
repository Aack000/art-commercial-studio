"""核心工作台、端云应急路由、异步队列、SSE 进度与人工复审路由。"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.admin import read_ops_config_dict
from app.core.audit_helper import add_audit_log, add_notification
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.engines.base import PromptCompiler, ensure_fresh_seed
from app.engines.comfyui_engine import ComfyUIEngine
from app.models.entities import CreditTransaction, User
from app.schemas.studio import (
    MODE_CREDIT_COSTS,
    AuditDecisionRequest,
    GenerationRequest,
    SystemStatusResponse,
    TaskSubmittedResponse,
)
from app.services.queue_service import TaskRuntimeState, task_queue

router = APIRouter(prefix="/api", tags=["studio"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "art-commercial-studio"}


@router.get("/system/status", response_model=SystemStatusResponse)
async def system_status(db: AsyncSession = Depends(get_db)) -> SystemStatusResponse:
    settings = get_settings()
    comfy = ComfyUIEngine()
    comfy_online = await comfy.check_health()
    ops_cfg = await read_ops_config_dict(db)
    return SystemStatusResponse(
        app_name=settings.app_name,
        inference_mode=settings.inference_mode,
        engine_route_mode=ops_cfg.get("engine_route_mode", "auto_failover"),
        cloud_api_fallback_enabled=ops_cfg.get("cloud_api_fallback_enabled", "true") == "true",
        local_engine=settings.local_engine,
        comfyui_online=comfy_online,
        comfyui_url=settings.comfyui_base_url,
        bailian_configured=settings.has_bailian_key(),
        bailian_vlm_model=settings.bailian_vlm_model,
        queue_size=task_queue.queue_size,
        gpu_busy=task_queue.gpu_busy,
    )


@router.post("/tasks", response_model=TaskSubmittedResponse, status_code=202)
async def submit_generation_task(
    req: GenerationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskSubmittedResponse:
    cost = MODE_CREDIT_COSTS.get(req.mode, 15)
    if current_user.credits_balance < cost:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"余额不足：当前剩余 {current_user.credits_balance}，本次需要 {cost}，请前往账户余额页充值或提交额度申请",
        )

    ops_cfg = await read_ops_config_dict(db)
    route_mode = ops_cfg.get("engine_route_mode", "auto_failover")
    fallback_enabled = ops_cfg.get("cloud_api_fallback_enabled", "true") == "true"

    if req.engine_preference == "cloud" or route_mode == "cloud_emergency":
        route = "cloud_bailian_emergency"
    elif route_mode == "auto_failover" and fallback_enabled:
        comfy_ok = await ComfyUIEngine().check_health()
        route = "local_comfyui_qwen21" if comfy_ok else "cloud_bailian_failover"
    else:
        route = "local_comfyui_qwen21"

    compiled = PromptCompiler.compile(
        mode=req.mode,
        user_prompt=req.prompt,
        palette_colors=req.palette_colors,
        style_preset=req.style_preset,
    )
    assigned_seed = ensure_fresh_seed(req.seed, parent_seed=req.parent_seed)
    task_id = str(uuid.uuid4())

    current_user.credits_balance -= cost
    db.add(
        CreditTransaction(
            user_id=current_user.id,
            delta=-cost,
            balance_after=current_user.credits_balance,
            tx_type="task_cost",
            description=f"精修任务 [{req.mode}]（{route} · Seed #{assigned_seed}）",
        )
    )
    add_notification(
        db,
        current_user.id,
        "task",
        f"任务已入队（余额 -{cost}）",
        f"模式：{req.mode} · 路由：{route} · 新 Seed #{assigned_seed}。",
    )
    add_audit_log(
        db,
        current_user,
        "task.submit",
        target=task_id,
        detail=f"mode={req.mode}, cost={cost}, route={route}, seed={assigned_seed}",
    )
    await db.commit()
    await db.refresh(current_user)

    state = TaskRuntimeState(
        task_id=task_id,
        mode=req.mode,
        prompt=req.prompt,
        compiled_prompt=compiled,
        assigned_seed=assigned_seed,
        engine_route=route,
        user_id=current_user.id,
        username=current_user.username,
        credits_charged=cost,
    )
    pos = await task_queue.enqueue(state)
    return TaskSubmittedResponse(
        task_id=task_id,
        status=state.status,
        compiled_prompt=compiled,
        assigned_seed=assigned_seed,
        engine_route=route,
        queue_position=pos,
        credits_charged=cost,
        remaining_credits=current_user.credits_balance,
    )


@router.get("/tasks")
async def list_tasks(_user: User = Depends(get_current_user)) -> list[dict]:
    return [t.__dict__ for t in task_queue.list_tasks()]


@router.get("/tasks/{task_id}/events")
async def stream_task_events(task_id: str) -> StreamingResponse:
    state = task_queue.get_task(task_id)
    if not state:
        raise HTTPException(status_code=404, detail="任务不存在")

    async def event_generator() -> AsyncGenerator[str, None]:
        sub_q = task_queue.subscribe(task_id)
        try:
            yield f"data: {json.dumps(state.__dict__, ensure_ascii=False)}\n\n"
            if state.status in {"completed", "failed"}:
                return
            while True:
                try:
                    event = await asyncio.wait_for(sub_q.get(), timeout=20.0)
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                    if event.get("status") in {"completed", "failed"}:
                        break
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            task_queue.unsubscribe(task_id, sub_q)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/audits/{audit_id}/decision")
async def submit_human_audit(
    audit_id: int,
    req: AuditDecisionRequest,
    reviewer: User = Depends(require_roles("reviewer", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    add_audit_log(
        db,
        reviewer,
        f"audit.{req.decision}",
        target=f"audit:{audit_id}",
        detail=req.comment or "人工复审裁决",
    )
    await db.commit()
    return {
        "audit_id": audit_id,
        "human_status": req.decision,
        "reviewer": reviewer.username,
        "reviewer_comment": req.comment,
        "message": f"审核人员 [{reviewer.display_name}] 已完成复审裁决",
    }

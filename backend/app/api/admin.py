"""管理员专属接口（含最高权限账号治理 + 底层算力运维、端云应急降级开关与操作审计日志）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import build_user_profile
from app.core.audit_helper import add_audit_log, add_notification
from app.core.database import get_db
from app.core.security import require_roles
from app.models.entities import (
    AuditLog,
    CreditRequest,
    CreditTransaction,
    PresetTemplate,
    SystemConfig,
    User,
)
from app.schemas.studio import (
    AdjustCreditsRequest,
    AuditLogOut,
    OpsConfigUpdate,
    UpdateRoleRequest,
    UserProfile,
)
from app.services.queue_service import task_queue

admin_router = APIRouter(prefix="/api/admin", tags=["admin"])


async def read_ops_config_dict(db: AsyncSession) -> dict[str, str]:
    rows = (await db.execute(select(SystemConfig))).scalars().all()
    return {r.key: r.value for r in rows}


@admin_router.get("/users", response_model=list[UserProfile])
async def list_all_users(
    _admin: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[UserProfile]:
    users = (await db.execute(select(User).order_by(asc(User.id)))).scalars().all()
    return [await build_user_profile(u, db) for u in users]


@admin_router.patch("/users/{user_id}/role", response_model=UserProfile)
async def update_user_role(
    user_id: int,
    req: UpdateRoleRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="目标用户不存在")
    if target.id == admin_user.id and (req.role != "admin" or not req.is_active):
        raise HTTPException(status_code=400, detail="不允许管理员降级或停用当前自身账号")

    old_role = target.role
    target.role = req.role
    target.is_active = req.is_active
    add_audit_log(
        db,
        admin_user,
        "admin.role.update",
        target=f"user:{target.username}",
        detail=f"角色 {old_role} -> {req.role}，状态：{'启用' if req.is_active else '停用'}",
    )
    add_notification(
        db,
        target.id,
        "system",
        "您的账号权限已更新",
        f"管理员已将您的角色调整为 [{req.role}]。",
    )
    await db.commit()
    await db.refresh(target)
    return await build_user_profile(target, db)


@admin_router.post("/users/{user_id}/credits", response_model=UserProfile)
async def adjust_user_credits(
    user_id: int,
    req: AdjustCreditsRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    if req.delta == 0:
        raise HTTPException(status_code=400, detail="调账额度不能为 0")
    target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="目标用户不存在")

    next_balance = target.credits_balance + req.delta
    if next_balance < 0:
        raise HTTPException(status_code=400, detail="扣减后余额不能为负数")

    target.credits_balance = next_balance
    db.add(
        CreditTransaction(
            user_id=target.id,
            delta=req.delta,
            balance_after=next_balance,
            tx_type="admin_adjust",
            description=f"管理员 [{admin_user.username}] 调账：{req.reason}",
        )
    )
    add_notification(
        db,
        target.id,
        "credit",
        f"账户余额调整（{'+' if req.delta > 0 else ''}{req.delta}）",
        f"事由：{req.reason}；当前余额 {next_balance}。",
    )
    add_audit_log(
        db,
        admin_user,
        "admin.credits.adjust",
        target=f"user:{target.username}",
        detail=f"变动 {req.delta}，结余 {next_balance}，事由：{req.reason}",
    )
    await db.commit()
    await db.refresh(target)
    return await build_user_profile(target, db)


@admin_router.get("/ops/config")
async def get_ops_config(
    _admin: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    cfg = await read_ops_config_dict(db)
    return {
        "engine_route_mode": cfg.get("engine_route_mode", "auto_failover"),
        "cloud_api_fallback_enabled": cfg.get("cloud_api_fallback_enabled", "true") == "true",
        "auto_failover_threshold": int(cfg.get("auto_failover_threshold", "2")),
        "max_queue_length": int(cfg.get("max_queue_length", "20")),
    }


@admin_router.patch("/ops/config")
async def update_ops_config(
    req: OpsConfigUpdate,
    admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    pairs = {
        "engine_route_mode": req.engine_route_mode,
        "cloud_api_fallback_enabled": "true" if req.cloud_api_fallback_enabled else "false",
        "auto_failover_threshold": str(req.auto_failover_threshold),
        "max_queue_length": str(req.max_queue_length),
    }
    for k, v in pairs.items():
        row = (await db.execute(select(SystemConfig).where(SystemConfig.key == k))).scalar_one_or_none()
        if row:
            row.value = v
        else:
            db.add(SystemConfig(key=k, value=v))
    add_audit_log(
        db,
        admin_user,
        "ops.config.update",
        target="inference_router",
        detail=f"路由策略={req.engine_route_mode}，应急API降级={req.cloud_api_fallback_enabled}，熔断阈值={req.auto_failover_threshold}",
    )
    await db.commit()
    return req.model_dump()


@admin_router.get("/ops/metrics")
async def get_ops_metrics(
    _admin: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user_total = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    tpl_total = (
        await db.execute(select(func.count()).select_from(PresetTemplate).where(PresetTemplate.is_active.is_(True)))
    ).scalar_one()
    pending_credit_reqs = (
        await db.execute(
            select(func.count()).select_from(CreditRequest).where(CreditRequest.status == "pending")
        )
    ).scalar_one()
    tasks = task_queue.list_tasks()
    return {
        "user_total": int(user_total or 0),
        "template_total": int(tpl_total or 0),
        "pending_credit_requests": int(pending_credit_reqs or 0),
        "session_tasks_total": len(tasks),
        "queue_size": task_queue.queue_size,
        "gpu_busy": task_queue.gpu_busy,
    }


@admin_router.post("/ops/tasks/{task_id}/refund-cancel")
async def cancel_task_and_refund(
    task_id: str,
    admin_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """运维中止异常任务并自动原路退还用户伪余额。"""
    state = task_queue.get_task(task_id)
    if not state:
        raise HTTPException(status_code=404, detail="任务不存在")
    if state.refunded:
        return {"ok": True, "message": "该任务已完成退费"}

    state.status = "failed"
    state.step_label = "管理员运维中止（已自动原路退费）"
    state.error = "cancelled_by_ops"
    state.refunded = True

    if state.user_id and state.credits_charged > 0:
        owner = (await db.execute(select(User).where(User.id == state.user_id))).scalar_one_or_none()
        if owner:
            owner.credits_balance += state.credits_charged
            db.add(
                CreditTransaction(
                    user_id=owner.id,
                    delta=state.credits_charged,
                    balance_after=owner.credits_balance,
                    tx_type="task_refund",
                    description=f"任务 {task_id[:8]} 异常中止，原路退还余额 {state.credits_charged}",
                )
            )
            add_notification(
                db,
                owner.id,
                "credit",
                f"任务异常自动退费 +{state.credits_charged}",
                f"任务 {task_id[:8]} 已由运维中止并原路退还余额，当前结余 {owner.credits_balance}。",
            )
    add_audit_log(db, admin_user, "ops.task.refund_cancel", target=task_id, detail=f"退费 {state.credits_charged}")
    await db.commit()
    return {"ok": True, "refunded": state.credits_charged}


@admin_router.get("/audit-logs", response_model=list[AuditLogOut])
async def list_audit_logs(
    _admin: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[AuditLogOut]:
    rows = (await db.execute(select(AuditLog).order_by(desc(AuditLog.id)).limit(60))).scalars().all()
    return [
        AuditLogOut(
            id=r.id,
            actor_username=r.actor_username,
            actor_role=r.actor_role,
            action=r.action,
            target=r.target,
            detail=r.detail,
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]

"""站内消息通知中心 & 预设模板库管理接口。"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_helper import add_audit_log
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.entities import Notification, PresetTemplate, User
from app.schemas.studio import NotificationOut, PresetTemplateCreate, PresetTemplateOut

platform_router = APIRouter(prefix="/api", tags=["platform"])


@platform_router.get("/notifications", response_model=list[NotificationOut])
async def list_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[NotificationOut]:
    rows = (
        await db.execute(
            select(Notification)
            .where(Notification.user_id == current_user.id)
            .order_by(desc(Notification.id))
            .limit(40)
        )
    ).scalars().all()
    return [
        NotificationOut(
            id=n.id,
            category=n.category,
            title=n.title,
            content=n.content,
            is_read=n.is_read,
            created_at=n.created_at.isoformat(),
        )
        for n in rows
    ]


@platform_router.post("/notifications/{notif_id}/read")
async def mark_notification_read(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    item = (
        await db.execute(
            select(Notification).where(Notification.id == notif_id, Notification.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="消息不存在")
    item.is_read = True
    await db.commit()
    return {"ok": True}


@platform_router.post("/notifications/read-all")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await db.execute(
        update(Notification).where(Notification.user_id == current_user.id).values(is_read=True)
    )
    await db.commit()
    return {"ok": True}


@platform_router.get("/templates", response_model=list[PresetTemplateOut])
async def list_templates(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PresetTemplateOut]:
    rows = (
        await db.execute(
            select(PresetTemplate).where(PresetTemplate.is_active.is_(True)).order_by(desc(PresetTemplate.id))
        )
    ).scalars().all()
    return [
        PresetTemplateOut(
            id=t.id,
            name=t.name,
            mode=t.mode,
            category=t.category,
            prompt_template=t.prompt_template,
            palette=json.loads(t.palette_json or "[]"),
            style_preset=t.style_preset,
            description=t.description,
            created_by=t.created_by,
            created_at=t.created_at.isoformat(),
        )
        for t in rows
    ]


@platform_router.post("/templates", response_model=PresetTemplateOut, status_code=201)
async def create_template(
    req: PresetTemplateCreate,
    operator: User = Depends(require_roles("reviewer", "admin")),
    db: AsyncSession = Depends(get_db),
) -> PresetTemplateOut:
    tpl = PresetTemplate(
        name=req.name.strip(),
        mode=req.mode,
        category=req.category.strip(),
        prompt_template=req.prompt_template.strip(),
        palette_json=json.dumps(req.palette, ensure_ascii=False),
        style_preset=req.style_preset,
        description=req.description.strip(),
        created_by=operator.username,
    )
    db.add(tpl)
    add_audit_log(db, operator, "template.create", target=tpl.name, detail=f"模式 {tpl.mode}")
    await db.commit()
    await db.refresh(tpl)
    return PresetTemplateOut(
        id=tpl.id,
        name=tpl.name,
        mode=tpl.mode,
        category=tpl.category,
        prompt_template=tpl.prompt_template,
        palette=req.palette,
        style_preset=tpl.style_preset,
        description=tpl.description,
        created_by=tpl.created_by,
        created_at=tpl.created_at.isoformat(),
    )


@platform_router.delete("/templates/{tpl_id}")
async def delete_template(
    tpl_id: int,
    operator: User = Depends(require_roles("reviewer", "admin")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tpl = (await db.execute(select(PresetTemplate).where(PresetTemplate.id == tpl_id))).scalar_one_or_none()
    if tpl is None:
        raise HTTPException(status_code=404, detail="模板不存在")
    tpl.is_active = False
    add_audit_log(db, operator, "template.delete", target=f"template:{tpl.id}", detail=tpl.name)
    await db.commit()
    return {"ok": True}

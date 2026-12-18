"""操作审计日志与站内消息通知辅助函数。"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import AuditLog, Notification, User

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "user": [
        "studio:generate",
        "studio:edit",
        "pipeline:run",
        "project:manage",
        "credits:self",
        "audit:appeal",
    ],
    "reviewer": [
        "studio:generate",
        "studio:edit",
        "pipeline:run",
        "project:manage",
        "credits:self",
        "audit:review",
        "template:manage",
        "credits:approve_request",
    ],
    "admin": [
        "studio:generate",
        "studio:edit",
        "pipeline:run",
        "project:manage",
        "credits:self",
        "audit:review",
        "template:manage",
        "credits:approve_request",
        "user:manage_roles",
        "credits:admin_adjust",
        "ops:engine_failover",
        "ops:queue_manage",
        "ops:audit_logs",
    ],
}


def add_audit_log(
    db: AsyncSession,
    actor: User | None,
    action: str,
    target: str = "",
    detail: str = "",
) -> None:
    db.add(
        AuditLog(
            actor_id=actor.id if actor else None,
            actor_username=actor.username if actor else "system",
            actor_role=actor.role if actor else "system",
            action=action,
            target=target,
            detail=detail,
        )
    )


def add_notification(
    db: AsyncSession,
    user_id: int,
    category: str,
    title: str,
    content: str,
) -> None:
    db.add(
        Notification(
            user_id=user_id,
            category=category,
            title=title,
            content=content,
        )
    )

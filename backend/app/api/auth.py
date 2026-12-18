"""认证路由：注册（默认 user 角色并赠 500 余额）、登录、获取当前登录态及权限列表。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_helper import ROLE_PERMISSIONS, add_audit_log, add_notification
from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.models.entities import CreditTransaction, Notification, User
from app.schemas.studio import AuthResponse, LoginRequest, RegisterRequest, UserProfile

auth_router = APIRouter(prefix="/api/auth", tags=["auth"])


async def build_user_profile(user: User, db: AsyncSession) -> UserProfile:
    unread = (
        await db.execute(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user.id, Notification.is_read.is_(False))
        )
    ).scalar_one()
    return UserProfile(
        id=user.id,
        username=user.username,
        display_name=user.display_name or user.username,
        email=user.email,
        role=user.role,  # type: ignore[arg-type]
        credits_balance=user.credits_balance,
        is_active=user.is_active,
        permissions=ROLE_PERMISSIONS.get(user.role, []),
        unread_notifications=int(unread or 0),
        created_at=user.created_at.isoformat(),
    )


@auth_router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register_user(req: RegisterRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    existing = await db.execute(
        select(User).where(or_(User.username == req.username, User.email == req.email.lower()))
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="用户名或邮箱已被占用")

    bonus = 500
    user = User(
        username=req.username.strip(),
        display_name=(req.display_name or req.username).strip(),
        email=req.email.strip().lower(),
        password_hash=hash_password(req.password),
        role="user",
        credits_balance=bonus,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    db.add(
        CreditTransaction(
            user_id=user.id,
            delta=bonus,
            balance_after=bonus,
            tx_type="signup_bonus",
            description="新用户注册赠送 500 初始余额",
        )
    )
    add_notification(
        db,
        user.id,
        "credit",
        "注册初始余额 500 已到账",
        "欢迎加入插画作品精修系统，初始余额 500 已入账，可前往侧边栏体验一条龙精修流程。",
    )
    add_audit_log(db, user, "auth.register", target=f"user:{user.username}", detail="新用户自助注册")
    await db.commit()
    await db.refresh(user)
    return AuthResponse(access_token=create_access_token(user), user=await build_user_profile(user, db))


@auth_router.post("/login", response_model=AuthResponse)
async def login_user(req: LoginRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    ident = req.username.strip()
    result = await db.execute(select(User).where(or_(User.username == ident, User.email == ident.lower())))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已停用，请联系管理员恢复")
    add_audit_log(db, user, "auth.login", target=f"user:{user.username}", detail="账号登录验证通过")
    await db.commit()
    return AuthResponse(access_token=create_access_token(user), user=await build_user_profile(user, db))


@auth_router.get("/me", response_model=UserProfile)
async def read_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    return await build_user_profile(current_user, db)

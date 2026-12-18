"""FastAPI 应用入口：挂载三层角色认证、伪余额与额度审批、通知、预设模板、运维与工作台全套路由。"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.admin import admin_router
from app.api.auth import auth_router
from app.api.credits import credits_router
from app.api.platform import platform_router
from app.api.router import router as studio_router
from app.core.database import engine, init_db
from app.core.seed import seed_default_users
from app.services.queue_service import task_queue


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    await seed_default_users()
    task_queue.start()
    try:
        yield
    finally:
        await task_queue.stop()
        await engine.dispose()


app = FastAPI(
    title="基于多模态大模型与端云协同的插画作品精修系统 API",
    description="支持 user / reviewer / admin 三层权限、伪余额账本、端云应急降级与异步任务队列",
    version="0.3.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(credits_router)
app.include_router(platform_router)
app.include_router(admin_router)
app.include_router(studio_router)

"""应用核心配置：统一管理数据库连接、端云推理路由与安全环境变量读取。"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ArtCommercialStudio"
    app_env: str = "development"
    app_debug: bool = True
    jwt_secret_key: str = "dev-secret-change-in-production"

    # 数据库（默认 SQLite 零内存常驻开销，可随时切换 MySQL）
    database_url: str = f"sqlite+aiosqlite:///{(REPO_ROOT / 'storage' / 'app.db').as_posix()}"

    # 端云混合推理配置
    inference_mode: Literal["hybrid", "local", "cloud"] = "hybrid"
    local_engine: Literal["comfyui"] = "comfyui"
    comfyui_base_url: str = "http://127.0.0.1:8188"

    # 阿里云百炼 OpenAI 兼容配置（严禁硬编码或打印密钥，仅通过环境变量安全读取）
    bailian_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    bailian_vlm_model: str = "qwen3.5-flash"

    # 目录路径
    workflows_dir: Path = REPO_ROOT / "workflows"
    storage_dir: Path = REPO_ROOT / "storage"

    def has_bailian_key(self) -> bool:
        """仅返回布尔状态，绝不暴露密钥明文。"""
        return bool(os.environ.get("BAILIAN_API_KEY", "").strip())

    def get_bailian_key_runtime_only(self) -> str | None:
        """仅供云端 SDK 初始化时读取，严禁写入日志或返回给接口。"""
        val = os.environ.get("BAILIAN_API_KEY", "").strip()
        return val or None


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    return settings

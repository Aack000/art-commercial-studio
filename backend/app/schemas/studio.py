"""API 请求与响应 Schema（Pydantic v2）：三角色、伪余额与额度申请、通知、模板、运维配置与审计日志。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TaskMode = Literal["t2i", "coloring", "inpaint", "style_transfer", "turnaround"]
RoleType = Literal["user", "reviewer", "admin"]

MODE_CREDIT_COSTS: dict[str, int] = {
    "t2i": 10,
    "coloring": 15,
    "inpaint": 15,
    "style_transfer": 15,
    "turnaround": 25,
}


# ===== 认证与用户 =====
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    display_name: str = Field(default="", max_length=48)
    email: str = Field(..., min_length=5, max_length=128)
    password: str = Field(..., min_length=6, max_length=64)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=1, max_length=64)


class UserProfile(BaseModel):
    id: int
    username: str
    display_name: str
    email: str
    role: RoleType
    credits_balance: int
    is_active: bool
    permissions: list[str] = Field(default_factory=list)
    unread_notifications: int = 0
    created_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


# ===== 伪余额、流水与额度申请 =====
class RechargeRequest(BaseModel):
    amount: Literal[100, 500, 2000]
    note: str = Field(default="演示环境模拟充值", max_length=120)


class CreditTransactionOut(BaseModel):
    id: int
    delta: int
    balance_after: int
    tx_type: str
    description: str
    created_at: str


class CreditPricingItem(BaseModel):
    mode: TaskMode
    label: str
    cost: int


class CreditSummaryResponse(BaseModel):
    balance: int
    pricing: list[CreditPricingItem]
    transactions: list[CreditTransactionOut]


class CreditApplyRequest(BaseModel):
    amount: int = Field(..., ge=50, le=5000)
    reason: str = Field(..., min_length=4, max_length=200)


class CreditRequestReview(BaseModel):
    decision: Literal["approved", "rejected"]
    review_note: str = Field(default="", max_length=200)


class CreditRequestOut(BaseModel):
    id: int
    user_id: int
    username: str
    display_name: str
    amount: int
    reason: str
    status: str
    review_note: str
    created_at: str
    reviewed_at: str | None = None


# ===== 通知与预设模板 =====
class NotificationOut(BaseModel):
    id: int
    category: str
    title: str
    content: str
    is_read: bool
    created_at: str


class PresetTemplateCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    mode: TaskMode
    category: str = Field(default="通用精修", max_length=40)
    prompt_template: str = Field(..., min_length=4, max_length=1200)
    palette: list[str] = Field(default_factory=list)
    style_preset: str = ""
    description: str = Field(default="", max_length=200)


class PresetTemplateOut(BaseModel):
    id: int
    name: str
    mode: str
    category: str
    prompt_template: str
    palette: list[str]
    style_preset: str
    description: str
    created_by: str
    created_at: str


# ===== 管理员角色、运维配置与审计日志 =====
class UpdateRoleRequest(BaseModel):
    role: RoleType
    is_active: bool = True


class AdjustCreditsRequest(BaseModel):
    delta: int = Field(..., ge=-50000, le=50000)
    reason: str = Field(..., min_length=2, max_length=120)


class OpsConfigUpdate(BaseModel):
    engine_route_mode: Literal["local_primary", "auto_failover", "cloud_emergency"]
    cloud_api_fallback_enabled: bool = True
    auto_failover_threshold: int = Field(default=2, ge=1, le=10)
    max_queue_length: int = Field(default=20, ge=1, le=200)


class AuditLogOut(BaseModel):
    id: int
    actor_username: str
    actor_role: str
    action: str
    target: str
    detail: str
    created_at: str


# ===== 精修任务与审核 =====
class GenerationRequest(BaseModel):
    project_id: int = 1
    parent_version_id: int | None = None
    parent_seed: int | None = None
    mode: TaskMode = "t2i"
    prompt: str = Field(..., min_length=1, max_length=2000)
    negative_prompt: str = ""
    palette_colors: list[str] = Field(default_factory=list)
    style_preset: str | None = None
    width: int = Field(default=768, ge=512, le=1536)
    height: int = Field(default=768, ge=512, le=1536)
    steps: int = Field(default=8, ge=4, le=30)
    seed: int | None = None
    engine_preference: Literal["auto", "local", "cloud"] = "auto"


class TaskSubmittedResponse(BaseModel):
    task_id: str
    status: str
    compiled_prompt: str
    assigned_seed: int
    engine_route: str
    queue_position: int
    credits_charged: int
    remaining_credits: int


class AuditDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    comment: str = ""


class SystemStatusResponse(BaseModel):
    app_name: str
    inference_mode: str
    engine_route_mode: str
    cloud_api_fallback_enabled: bool
    local_engine: str
    comfyui_online: bool
    comfyui_url: str
    bailian_configured: bool
    bailian_vlm_model: str
    queue_size: int
    gpu_busy: bool

"""推理引擎抽象基类、结构化 Prompt 编译器与防同种子过曝守卫。"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

STYLE_PROMPT_MAP: dict[str, str] = {
    "cel_anime": "日系商业赛璐璐动画上色，干净锐利线稿，通透明快二分阴影",
    "impasto": "精致半厚涂插画风格，细腻笔触质感，层次丰富的光影塑造",
    "watercolor": "清新透明水彩手绘插画，柔和纸纹边缘晕染，轻盈通透色调",
    "guofeng": "现代新国风工笔插画，细腻勾线，典雅矿物色质感与留白意境",
    "cyber_neon": "高饱和赛博朋克霓虹夜景风格，电影级冷暖对比轮廓光",
}


def ensure_fresh_seed(requested_seed: int | None, parent_seed: int | None = None) -> int:
    """
    工程铁律（EXP-06B 沉淀）：
    在 Qwen-Image-2.1 迭代编辑中复用父版本 Seed 会触发同种子高频噪声叠加导致画面过曝/油炸。
    因此若指定种子与父版本冲突或未指定，必须生成全新随机种子。
    """
    rng = random.SystemRandom()
    if requested_seed is not None and requested_seed >= 0 and requested_seed != parent_seed:
        return requested_seed
    while True:
        candidate = rng.randint(1, 2**31 - 1)
        if candidate != parent_seed:
            return candidate


class PromptCompiler:
    """将画师工作台的结构化参数编译为 Qwen-Image-2.1 友好中文指令，避免概念泄漏。"""

    @staticmethod
    def compile(
        mode: str,
        user_prompt: str,
        palette_colors: list[str] | None = None,
        style_preset: str | None = None,
    ) -> str:
        parts: list[str] = []
        base = user_prompt.strip()

        if mode == "t2i":
            parts.append(base)
            parts.append("构图干净明确，主体数量与描述严格一致，商业插画成品级光影与细节")
        elif mode == "coloring":
            parts.append("严格保留参考线稿的轮廓结构与线条细节，为画稿进行高质量商业上色")
            if palette_colors:
                color_text = "、".join(palette_colors[:6])
                parts.append(f"主色调严格围绕以下商业色板展开：{color_text}")
            if base:
                parts.append(base)
        elif mode == "inpaint":
            parts.append(f"仅按指令精准修改目标区域，未提及的主体、姿势与整体构图保持高保真一致：{base}")
        elif mode == "style_transfer":
            style_desc = STYLE_PROMPT_MAP.get(style_preset or "", style_preset or "商业插画")
            parts.append(f"保持原画作角色构图与动作不变，将整体画风改造为：{style_desc}")
            if base:
                parts.append(base)
        elif mode == "turnaround":
            parts.append(
                "基于参考角色输出商业级角色三视图设定表（正面、侧面、背面并排展示），"
                "纯浅灰干净背景，三视角服装配饰、发型比例与配色高度一致"
            )
            if base:
                parts.append(base)
        else:
            parts.append(base)

        if style_preset and mode != "style_transfer":
            style_desc = STYLE_PROMPT_MAP.get(style_preset)
            if style_desc:
                parts.append(style_desc)

        return "，".join([p for p in parts if p])


@dataclass
class InferenceInput:
    mode: str
    compiled_prompt: str
    negative_prompt: str = ""
    width: int = 768
    height: int = 768
    steps: int = 8
    seed: int = 1
    input_image_name: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class InferenceOutput:
    engine_name: str
    image_filename: str
    elapsed_seconds: float
    seed_used: int
    raw_meta: dict[str, Any] = field(default_factory=dict)


class BaseInferenceEngine(ABC):
    @abstractmethod
    async def check_health(self) -> bool:
        """检查引擎连通性。"""

    @abstractmethod
    async def generate(self, payload: InferenceInput) -> InferenceOutput:
        """执行生成或编辑任务。"""


class BaseAuditEngine(ABC):
    @abstractmethod
    async def audit_image(self, image_path: str, context_prompt: str = "") -> dict[str, Any]:
        """执行画作合规检测与商业质量修改建议。"""

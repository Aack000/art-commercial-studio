"""阿里云百炼多模态画作审核与商稿修改建议引擎（安全只读环境变量 BAILIAN_API_KEY）。"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.engines.base import BaseAuditEngine

AUDIT_SYSTEM_PROMPT = """你是一位资深商业插画艺术总监与内容合规审核专家。
请对输入的商业画稿进行审核与质量诊断，并严格输出如下 JSON 格式（不要输出 Markdown 代码块）：
{
  "ai_status": "pass | warning | reject",
  "compliance_flags": ["合规风险标签，无风险则为空数组"],
  "scores": {
    "composition": 0-100,
    "color_harmony": 0-100,
    "anatomy_structure": 0-100,
    "commercial_readiness": 0-100
  },
  "suggestions": [
    "具体可执行的商业改稿建议 1",
    "具体可执行的商业改稿建议 2"
  ]
}"""


class BailianAuditEngine(BaseAuditEngine):
    """通过 OpenAI 兼容协议调用阿里云百炼 qwen3.5-flash / qwen3.5-plus / qwen3-vl-plus。"""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def audit_image(self, image_path: str, context_prompt: str = "") -> dict[str, Any]:
        api_key = self.settings.get_bailian_key_runtime_only()
        if not api_key:
            return {
                "ai_status": "skipped_offline",
                "ai_model": self.settings.bailian_vlm_model,
                "compliance_flags": [],
                "scores": {},
                "suggestions": ["未检测到环境变量 BAILIAN_API_KEY，已自动降级为人工复审队列。"],
            }

        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"待审核画作文件不存在: {image_path}")

        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"

        # 延迟导入，避免未配置云端时阻塞离线骨架启动
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=api_key, base_url=self.settings.bailian_base_url)
        user_text = "请审核这张商业画稿并给出结构化评分与改稿建议。"
        if context_prompt:
            user_text += f"\n画师创作意图参考：{context_prompt}"

        resp = await client.chat.completions.create(
            model=self.settings.bailian_vlm_model,
            messages=[
                {"role": "system", "content": AUDIT_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                    ],
                },
            ],
            temperature=0.2,
        )
        raw_content = (resp.choices[0].message.content or "").strip()
        parsed = json.loads(raw_content)
        parsed["ai_model"] = self.settings.bailian_vlm_model
        return parsed

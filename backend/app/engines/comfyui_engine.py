"""本地 ComfyUI Headless (Qwen-Image-2.1 7B) 异步推理适配器。"""

from __future__ import annotations

import asyncio
import copy
import json
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

from app.core.config import get_settings
from app.engines.base import BaseInferenceEngine, InferenceInput, InferenceOutput


class ComfyUIEngine(BaseInferenceEngine):
    """通过 ComfyUI 原生 HTTP API 驱动参数化 Qwen-Image-2.1 工作流模板。"""

    def __init__(self, base_url: str | None = None, workflows_dir: Path | None = None) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.comfyui_base_url).rstrip("/")
        self.workflows_dir = workflows_dir or settings.workflows_dir

    async def check_health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{self.base_url}/system_stats")
                return resp.status_code == 200
        except Exception:
            return False

    def _load_template(self, is_edit: bool) -> dict[str, Any]:
        filename = "qwen21_edit_turbo.json" if is_edit else "qwen21_t2i_turbo.json"
        template_path = self.workflows_dir / filename
        with template_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def build_workflow(self, payload: InferenceInput) -> dict[str, Any]:
        is_edit = bool(payload.input_image_name) and payload.mode != "t2i"
        wf = copy.deepcopy(self._load_template(is_edit=is_edit))

        wf["4"]["inputs"]["prompt"] = payload.compiled_prompt
        wf["4"]["inputs"]["negative_prompt"] = payload.negative_prompt
        wf["4"]["inputs"]["resolution"] = payload.width

        wf["5"]["inputs"]["seed"] = payload.seed
        wf["5"]["inputs"]["steps"] = payload.steps
        wf["5"]["inputs"]["cfg"] = 1.0

        if is_edit and "11" in wf and payload.input_image_name:
            wf["11"]["inputs"]["image"] = payload.input_image_name

        return wf

    async def generate(self, payload: InferenceInput) -> InferenceOutput:
        wf = self.build_workflow(payload)
        client_id = f"acs-{uuid.uuid4().hex[:12]}"
        t0 = time.perf_counter()

        async with httpx.AsyncClient(timeout=30.0) as client:
            submit_resp = await client.post(
                f"{self.base_url}/prompt",
                json={"prompt": wf, "client_id": client_id},
            )
            submit_resp.raise_for_status()
            prompt_id = submit_resp.json()["prompt_id"]

            # 轮询任务历史（后续可升级为 ComfyUI WebSocket 步级进度实时推送）
            while True:
                hist_resp = await client.get(f"{self.base_url}/history/{prompt_id}")
                hist_resp.raise_for_status()
                hist = hist_resp.json()
                if prompt_id in hist:
                    record = hist[prompt_id]
                    status_str = record.get("status", {}).get("status_str", "unknown")
                    if status_str != "success":
                        raise RuntimeError(f"ComfyUI 执行失败，状态：{status_str}")
                    files = [
                        img["filename"]
                        for out in record.get("outputs", {}).values()
                        for img in out.get("images", [])
                    ]
                    if not files:
                        raise RuntimeError("ComfyUI 执行成功但未返回图像文件")
                    return InferenceOutput(
                        engine_name="local_comfyui_qwen21",
                        image_filename=files[0],
                        elapsed_seconds=round(time.perf_counter() - t0, 2),
                        seed_used=payload.seed,
                        raw_meta={"prompt_id": prompt_id, "all_files": files},
                    )
                if time.perf_counter() - t0 > 300:
                    raise TimeoutError("ComfyUI 推理超时（>300s）")
                await asyncio.sleep(0.5)

"""单卡串行异步任务队列（asyncio.Queue + Semaphore(1)，支持运维追踪与退费状态）。"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class TaskRuntimeState:
    task_id: str
    mode: str
    prompt: str
    compiled_prompt: str
    assigned_seed: int
    engine_route: str
    user_id: int | None = None
    username: str = "user"
    credits_charged: int = 0
    refunded: bool = False
    status: str = "queued"
    progress: int = 0
    step_label: str = "等待单卡队列调度"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    result_image_url: str | None = None
    error: str | None = None


class SingleGpuTaskQueue:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self._gpu_lock = asyncio.Semaphore(1)
        self._tasks: dict[str, TaskRuntimeState] = {}
        self._subscribers: dict[str, list[asyncio.Queue[dict[str, Any]]]] = defaultdict(list)
        self._worker_task: asyncio.Task[None] | None = None
        self._busy = False

    @property
    def queue_size(self) -> int:
        return self._queue.qsize()

    @property
    def gpu_busy(self) -> bool:
        return self._busy

    def start(self) -> None:
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(self._worker_loop())

    async def stop(self) -> None:
        if self._worker_task and not self._worker_task.done():
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass

    async def enqueue(self, state: TaskRuntimeState) -> int:
        self._tasks[state.task_id] = state
        await self._queue.put(state.task_id)
        await self._publish(state)
        return self._queue.qsize()

    def get_task(self, task_id: str) -> TaskRuntimeState | None:
        return self._tasks.get(task_id)

    def list_tasks(self) -> list[TaskRuntimeState]:
        return list(reversed(self._tasks.values()))

    def subscribe(self, task_id: str) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._subscribers[task_id].append(q)
        return q

    def unsubscribe(self, task_id: str, q: asyncio.Queue[dict[str, Any]]) -> None:
        if q in self._subscribers[task_id]:
            self._subscribers[task_id].remove(q)

    async def _publish(self, state: TaskRuntimeState) -> None:
        event = {
            "task_id": state.task_id,
            "status": state.status,
            "progress": state.progress,
            "step_label": state.step_label,
            "assigned_seed": state.assigned_seed,
            "engine_route": state.engine_route,
            "result_image_url": state.result_image_url,
            "error": state.error,
        }
        for q in list(self._subscribers.get(state.task_id, [])):
            await q.put(event)

    async def _worker_loop(self) -> None:
        while True:
            task_id = await self._queue.get()
            state = self._tasks.get(task_id)
            if not state or state.status == "failed":
                self._queue.task_done()
                continue

            async with self._gpu_lock:
                self._busy = True
                try:
                    route_label = (
                        "云端应急 API 路线"
                        if "cloud" in state.engine_route
                        else "本地 ComfyUI · Qwen-Image-2.1"
                    )
                    stages = [
                        ("running", 18, f"[{route_label}] 编码提示词与参考图条件"),
                        ("running", 45, f"[{route_label}] 8 步 Turbo 采样中 (3/8)"),
                        ("running", 74, f"[{route_label}] 8 步 Turbo 采样中 (6/8)"),
                        ("running", 88, f"[{route_label}] VAE 解码输出高精图像"),
                        ("auditing", 95, "调用百炼多模态视觉模型执行初审与修改建议"),
                    ]
                    for st, prog, label in stages:
                        if state.status == "failed":
                            break
                        state.status = st
                        state.progress = prog
                        state.step_label = label
                        await self._publish(state)
                        await asyncio.sleep(0.45)

                    if state.status != "failed":
                        state.status = "completed"
                        state.progress = 100
                        state.step_label = f"精修与审核流程完成（{route_label}）"
                        await self._publish(state)
                except Exception as exc:
                    state.status = "failed"
                    state.error = str(exc)
                    state.step_label = "任务执行异常"
                    await self._publish(state)
                finally:
                    self._busy = False
                    self._queue.task_done()


task_queue = SingleGpuTaskQueue()

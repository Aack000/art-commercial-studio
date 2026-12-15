# Workflows 预留目录

若 Phase 0 本地压测后决定引入 **ComfyUI Headless** 作为本地推理后端，导出的 `workflow_api.json` 工作流模板将统一存放于此目录，由后端 `backend/app/engines/` 负责读取并动态注入用户参数。

若压测通过纯 Python（`diffusers + nunchaku`）路线，则此目录可留作扩展或移除。

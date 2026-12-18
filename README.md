# Art Commercial Studio（个人画作商业化辅助修改系统）

面向个人画师与商稿场景的全栈 AI 辅助创作、修改与审核平台：将零散的 AI 绘图工具串联为完整的商稿创作生命周期——上传/生成、版本迭代、智能审核、人工复审与交付。

## 核心能力规划

- **商稿项目与版本树**：记录画作从草图、线稿到每次修改的父子版本关系，支持前后对比。
- **端云双引擎路由**：统一推理引擎抽象，支持本地推理与国内云端 API 一键切换及失败降级。
- **异步任务队列**：单卡互斥调度、任务状态机与实时进度推送（SSE）。
- **基础创作与局部重绘**：文生图、线稿上色、画布涂抹 + 指令局部修改、多画风方案对比。
- **智能审核与人工复审**：VLM 自动合规检查与商稿修改建议，管理员后台复审与交付辅助。

## 技术栈

| 层级 | 选型 |
| :--- | :--- |
| 前端 | Vue 3 + Vite + TypeScript + Pinia + Konva/Fabric.js |
| 后端 | Python FastAPI + SQLAlchemy 2.0 (Async) + Pydantic v2 |
| 数据库 | SQLite (aiosqlite)，可通过 `.env` 切换 MySQL |
| 本地推理 | ComfyUI Headless + **Qwen-Image-2.1**（GGUF Q4_K_M + Qwen3-VL-8B w4a8 + VAE + 8步 Turbo LoRA） |
| 云端 AI | 阿里云百炼（`qwen3.5-flash` / `qwen3.5-plus` / `qwen3-vl-plus` 负责画作审核与修改建议，可选云端编辑保底；通过 `BAILIAN_API_KEY` 环境变量读取） |

## 仓库目录结构

```text
art-commercial-studio/
├── backend/              # Python FastAPI 后端（账号/版本树/任务队列/审核流/推理适配层）
├── frontend/             # Vue 3 + Vite + TypeScript 前端（商稿工作台/局部重绘画布/审核后台）
├── workflows/            # 工作流配置（如采用 ComfyUI Headless，存放 workflow_api.json 模板）
├── scripts/              # 本地环境自检与推理压测脚本
├── docs/                 # 工程文档（规划、ADR 决策记录、环境清单、压测日志）
├── .env.example          # 环境变量模板
└── README.md
```

## 文档索引

- 项目总体规划与里程碑：[docs/plan.md](./docs/plan.md)
- 本地环境搭建清单：[docs/env-setup-checklist.md](./docs/env-setup-checklist.md)
- 本地硬件可行性压测记录：[docs/benchmark-log.md](./docs/benchmark-log.md)
- 架构决策记录（ADR）：
  - [ADR-001：技术栈、目录结构与异步队列选型](./docs/adr/ADR-001-tech-stack-and-repo-layout.md)
  - [ADR-002：端云混合推理引擎与本地模型验证策略](./docs/adr/ADR-002-hybrid-inference-engine.md)

## 快速开始

```bash
# 1. 配置环境变量
cp .env.example .env

# 2. 本地推理环境自检（依赖安装见 docs/env-setup-checklist.md）
python scripts/benchmark_local_qwen.py --check-only

# 3. 后端接口与入口实现后，安装后端依赖并启动
# pip install -r backend/requirements.txt
# uvicorn app.main:app --reload --app-dir backend
```

## 当前状态

项目处于早期工程搭建阶段：已完成仓库骨架、本机推理环境搭建与本地硬件压测，尚未进入正式业务编码。

**本地主力引擎已实测确认**：`ComfyUI Headless + Qwen-Image-2.1（7B）+ 8步 Turbo LoRA` 在本机（RTX 4060 Laptop 8GB + 16GB RAM）通过 90 秒红线——768×768 文生图端到端约 **46.5s**、1024×1024 约 **48s**，指令编辑（新 Seed 修复同种子过曝后）约 **44.4s**，GPU 峰值约 **6.6GB**，画质达标。早期 Qwen-Image 1.0（20B）方案因 16GB 内存下耗时 4~7 分钟已淘汰（完整实测数据见 [docs/benchmark-log.md](./docs/benchmark-log.md)）。

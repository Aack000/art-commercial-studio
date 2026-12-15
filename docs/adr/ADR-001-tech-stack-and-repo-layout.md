# ADR-001：基础技术栈、目录结构与异步队列选型

- **状态**：已采纳（Accepted，V1）
- **日期**：2026-12-15
- **决策背景**：
  本项目为个人独立开发的全栈 AI 应用（规划周期约 5 个月），开发方式侧重 AI 辅助（Vibe Coding）与快速迭代，重视系统完整度、功能丰富度与架构可解释性。目标开发与演示设备为 Windows 笔记本（RTX 4060 Laptop 8GB + 16GB RAM）。

---

## 决策 1：三分离目录架构

在项目工作区下采用严格三分离：
1. `Documents/`（**不纳入 Git**）：存放项目相关的归档文档与素材（如 Word 文档、参考资料 PDF、演示 PPT、大尺寸原图与个人笔记）。
2. `runtime/`（**不纳入 Git**）：存放 Python 虚拟环境（`.venv`）、AI 模型权重缓存（`models/`）与临时生成图，避免撑爆 C 盘或污染 Git 仓库及 IDE 索引。
3. `art-commercial-studio/`（**独立 Git 仓库**）：仅包含前后端源码、纯 Markdown 工程文档（`docs/`）、压测脚本与轻量工作流 JSON，可直接推送 GitHub 发布或打包分发。

---

## 决策 2：前后端核心技术栈

- **前端**：`Vue 3 + Vite + 轻量 TypeScript + Pinia + Element Plus (或 Naive UI) + Konva/Fabric.js`
  - **选 TS 而非纯 JS 的原因**：仅使用基础 `interface` 和响应类型标注（不写复杂泛型体操），学习成本极低，配合 AI 编码能大幅减少前后端字段拼写 Bug，且数据结构一目了然。
- **后端**：`Python FastAPI + SQLAlchemy 2.0 (Async) + Pydantic v2`
  - **放弃 Spring Boot 的原因**：本项目核心围绕 AI 推理、图像处理（Pillow）与大模型 SDK 展开。单人 5 个月内维护 Java + Python 双后端会显著增加联调成本，选纯 Python FastAPI 能把精力集中在业务完整度与体验打磨上。
- **数据库**：开发与默认演示使用 `SQLite (aiosqlite)`，ORM 层严格遵循标准 SQLAlchemy，必要时修改 `.env` 即可无痛切换 `MySQL`。

---

## 决策 3：单卡异步队列方案（MVP 阶段不强制引入 Redis）

- **结论**：使用 FastAPI 进程内 `asyncio.Queue` + 数据库任务表实现持久化异步队列与单卡互斥调度，并将队列封装在 `TaskQueue` 抽象接口后，**暂不强制安装 Redis**。
- **不强上 Redis 的原因**：
  1. 本机仅 16GB 物理内存，Windows 下通过 Docker Desktop / WSL2 运行 Redis 会额外占用 2~4GB 内存，严重挤压本地 AI 模型推理空间。
  2. 单机单卡场景下，`asyncio.Queue` + 数据库状态机已能完整实现并发排队、防显存 OOM、断电状态恢复与 SSE 进度推送，且一键启动最稳妥。
- **扩展性**：后续若部署到 Linux 服务器或需要引入 Redis 缓存/队列，仅需实现 `RedisTaskQueue` 适配器即可无缝替换。

---

## 影响与约束

- **正面**：环境零冗余、内存利用率最高、前后端与 AI 推理统一技术生态，开发效率最大化。
- **约束**：后端代码必须保持扁平、清晰、不过度封装，确保开发者能完整理解并讲解核心链路。

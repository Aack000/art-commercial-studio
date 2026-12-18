# 本地硬件可行性压测记录表（Benchmark Log）

> **用途**：记录 RTX 4060 Laptop (8GB) + 16GB RAM 在不同模型与推理引擎下的真实资源占用与延迟数据，用于：
> 1. 支撑 `ADR-002` 最终推理引擎拍板（纯 Python `diffusers+nunchaku` vs `ComfyUI Headless` vs 轻量 SDXL + 云端百炼）。
> 2. 作为项目技术选型与后续性能优化的一手实测依据。

---

## 1. 测试设备基线（2026-12-15 实测采集）

| 项目 | 参数 |
| :--- | :--- |
| GPU | NVIDIA GeForce RTX 4060 Laptop GPU (8188 MiB, 140W TGP) |
| 驱动 / CUDA | Driver 621.47 / CUDA UMD 13.5 |
| 系统内存 | 16 GB RAM（虚拟内存 Pagefile：24 GB，最大 40 GB，位于 C 盘） |
| 磁盘空间 | E 盘可用 166.28 GB |
| 软件基线 | Windows / Python 3.11.5 / Node v24.11.1 / Git 2.50.0 |
| 空闲态显存占用 | 桌面+浏览器常驻约 1.93 GB（可用约 6.2 GB） |

---

## 2. 压测实验记录表

| 编号 | 日期 | 引擎路线 | 模型 & 量化方案 | 分辨率 / 步数 | 加载耗时(s) | 推理耗时(s) | 峰值显存(GB) | 峰值内存(GB) | 结果评估（通过/OOM/过慢） | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EXP-01 | 2026-12-15 | 纯 Python `diffusers 0.36.0 + nunchaku 1.2.1` | Qwen-Image INT4 SVDQ r32 Lightning v1.1 8步 | 768×768 / 8 steps | 96.73 | 398.23 | 1.68* | 15.18 | 功能通过，速度不达标（远超 90s 红线） | 单次运行；8 步耗时 345s（首步 94.6s，后续约 25~31s/步）+ 解码等约 53s；开启 `enable_vae_tiling()` 后才避免 VAE 解码 OOM；*`max_memory_allocated` 仅统计 PyTorch 分配器，Nunchaku 原生 CUDA 占用未完全计入 |
| EXP-02 | 2026-12-15 | 纯 Python `diffusers 0.36.0 + nunchaku 1.2.1`（两阶段低内存） | Qwen-Image-Edit INT4 SVDQ r32 Lightning v1.0 8步 | 768×768 输入 / 8 steps | 15.31（DiT+VAE；文本编码另计 96.11） | 117.68（12.7~14.0 s/步；端到端约 229.1s 含文本编码） | 1.33* | 15.08 | 功能通过，端到端仍超 90s 红线（约 2.5 倍） | 指令“把背景改为夜晚的城市街景，霓虹灯光，人物和构图保持不变”，人物/构图保持良好；单进程串联管线在 16GB 内存下失败（文本编码器 15.8GB 与 DiT 11.5GB 同时驻留触发 os error 1450 / CUDA OOM），改为独立进程先编码再释放、DiT+VAE 单独加载后成功；*显存为 PyTorch 分配器统计，未含原生 CUDA |
| EXP-03 | 2026-12-15 | ComfyUI Headless v0.49.0 + ComfyUI-GGUF | Qwen-Image GGUF Q4_K_S + Qwen2.5-VL-7B-Instruct Q4_K_M（mmproj BF16） | 768×768 / 20 steps（euler + simple，cfg 2.5） | 含在端到端中（文本编码器+UNet 按需部分加载） | 端到端 235.51（首次）/ 239.90（复测）；采样 20 步约 178~190s（8.7~9.5 s/步） | 约 7.63（nvidia-smi GPU 总占用峰值 7808 MiB） | 未单独采样（UNet 仅约 5.6GB 驻留内存，其余分块卸载） | 功能通过，20 步约 4 分钟仍超 90s 红线 | 通过 HTTP API 提交工作流；需用 Comfy-Org 重打包版 `qwen_image_vae.safetensors`（diffusers 原版 VAE 键名不兼容）；冷/热耗时接近，因 8GB 显存下每轮会重新部分加载模型；画质与提示词匹配良好；服务器启动需 `comfyui-frontend-package`，顶层 `hook_breaker_ac10a0.py` 等文件不可缺 |
| EXP-04 | 暂缓 | 云端 API（阿里云百炼） | Qwen-Image-Edit + Qwen-VL 审核 | 1024×1024 | - | - | - | - | 暂缓（本轮聚焦本地） | 用户已确认云端可用，待本地路线落地后再补测 |
| EXP-05 | 2026-12-15 | **ComfyUI Headless v0.49.0 + ComfyUI-GGUF（最终选定本地路线）** | **Qwen-Image-2.1 GGUF Q4_K_M（7B）+ Qwen3-VL-8B w4a8 + VAE 2.1 + 8步 Turbo LoRA** | 768×768 / 8 steps；1024×1024 / 8 steps | 含在端到端中（GGUF 自动按显存部分加载；1024 时主模型完整驻留 4187 MB） | 端到端 **46.50s**（768）/ **48.20s**（1024 首次）/ **47.96s**（1024 复测）；采样 8 步约 24s（3.1s/步，768）/ 33s（4.24s/步，1024） | **约 6.61 GB**（nvidia-smi GPU 总占用峰值 **6768 MiB**，含桌面/浏览器占用） | **14.64 GB**（系统峰值，含桌面/浏览器） | **通过（≤90s 红线，画质优秀）** | cfg=1.0、euler + simple、Turbo LoRA `p_q_image_2.1_8_steps_v0.1_comfyui_bf16.safetensors`；出图 `runtime/ComfyUI/output/bench_qwen21_turbo_00001_.png`（768）、`bench_qwen21_turbo_1024_00001_.png`（1024）、`bench_qwen21_turbo_1024_run2_00001_.png`；**注意：w4a8 文本编码器必须用原生 `CLIPLoader`（type=qwen_image），不能用 `CLIPLoaderGGUF`** |
| EXP-06 | 2026-12-15 | **ComfyUI Headless v0.49.0 + ComfyUI-GGUF** | **Qwen-Image-2.1 GGUF Q4_K_M + Qwen3-VL-8B w4a8 + VAE 2.1 + 8步 Turbo LoRA（图生图编辑）** | 768×768 输入 / 8 steps | 含在端到端中 | 端到端 **45.55s**；采样 8 步约 25s（3.19s/步） | 同 EXP-05（主模型约 4187 MB） | 未单独采样 | **初测存在画质瑕疵（复用原图种子导致过曝/油炸伪影）** | 输入 `bench_qwen21_turbo_00001_.png`（原图 seed=42），编辑脚本默认也用了 `seed=42`，导致输出 `bench_qwen21_edit_00001_.png` 出现高对比度油炸伪影且背景未彻底替换 |
| EXP-06A | 2026-12-15 | ComfyUI Headless v0.49.0（A/B 排障对照：关闭 Turbo LoRA） | Qwen-Image-2.1 原版（无 LoRA，20 步，同 `seed=42`） | 768×768 输入 / 20 steps | 含在端到端中 | 端到端 **70.99s**（采样 20 步约 45s，2.30s/步） | 同 EXP-05 | 未单独采样 | **复现同等油炸伪影（成功排除 Turbo LoRA 嫌疑）** | 输出 `bench_qwen21_edit_nolora20_00001_.png` 与 EXP-06 出现几乎一致的过曝伪影，证明元凶不是 8 步 Turbo LoRA |
| EXP-06B | 2026-12-15 | **ComfyUI Headless v0.49.0 + 8步 Turbo LoRA（最终修复方案）** | **Qwen-Image-2.1 GGUF Q4_K_M + Qwen3-VL-8B w4a8 + VAE 2.1 + 8步 Turbo LoRA（强制换新 Seed）** | 768×768 输入 / 8 steps | 含在端到端中 | 端到端 **44.40s** | 同 EXP-05（约 6.6 GB） | 同 EXP-05（≤14.64 GB） | **完美通过（≤90s 红线，商稿级干净画质）** | 仅更换新随机种子（`seed=20261215`，不复用原图 `42`），输出 `bench_qwen21_edit_seedfix_00001_.png`：过曝伪影彻底消失，人物/服装/画架/画布线稿高保真保留，背景无缝替换为夜晚霓虹城市街景；**确立工程铁律：版本树中所有子版本编辑任务必须强制生成 `child_seed != parent_seed`** |

---

## 3. 结论摘要

- **【最终结论 · 2026-12-15 20:55 更新】本地路线选定：ComfyUI Headless + Qwen-Image-2.1（7B）+ 8步 Turbo LoRA，已通过 90 秒红线**：
  - **EXP-05（文生图）**：768×768 端到端 **46.50s**、1024×1024 端到端 **48.20s / 47.96s**（8 步采样约 24s / 33s），GPU 总占用峰值 **6768 MiB**、系统内存峰值 **14.64 GB**，画质优秀且符合提示词。
  - **EXP-06 / 06A / 06B（指令编辑与油炸伪影排障闭环）**：初测复用原图 `seed=42` 触发了同种子高频噪声叠加导致画面过曝/油炸；通过对照实验 EXP-06A（关闭 Turbo LoRA 跑 20 步仍复现，排除 LoRA 嫌疑）与 EXP-06B（8 步 Turbo + 更换新 Seed `20261215`），**44.40s** 输出商稿级干净编辑图（`bench_qwen21_edit_seedfix_00001_.png`），人物与画布线稿高保真保留，背景无缝替换为夜晚霓虹城市街景。
  - **选型理由**：2.1 是 7B 统一生成+编辑模型（单模型覆盖文生图与指令编辑，原生支持多达 16 张参考图输入、透明底 RGBA、KV 缓存量化），体积与显存需求远低于 1.0 的 20B 双模型；8 步 Turbo LoRA 把采样压到 24~33 秒。**本地生成与编辑主力就此定案；云端阿里云百炼（`qwen3.5-flash` / `qwen3.5-plus` / `qwen3-vl-plus`）负责画作合规审核与商稿修改建议（不抢占本机 16G 内存），并保留为云端生图/高难三视图保底。**
  - **最小可运行组合**（均已从 ModelScope 下载并校验 SHA-256）：主模型 `qwen_image_2.1_Q4_K_M.gguf`（4.19GB，GGUF `general.architecture=qwen_image`，ComfyUI 通过 `img_mlp.gate_up` 等键自动识别为 `qwen_image21`）+ 文本编码器 `qwen3vl_8b_w4a8.safetensors`（6.31GB，原生 `CLIPLoader` type=`qwen_image`）+ `qwen_image_2.1_vae_bf16.safetensors`（0.68GB）+ `p_q_image_2.1_8_steps_v0.1_comfyui_bf16.safetensors`（0.34GB）。ComfyUI 采样参数：8 步、cfg=1.0、euler + simple、`TextEncodeQwenImage21`（resolution=768/1024）。
  - **复现脚本**：`scripts/benchmark_comfyui_qwen21.py`（文生图）与 `scripts/benchmark_comfyui_qwen21_edit.py`（指令编辑，参考图输入键为 `images.image_1`），服务启动方式见 `docs/env-setup-checklist.md`。

- **【历史记录 · 仅针对 Qwen-Image 1.0（20B）】以下 EXP-01~03 的“本地不达标”结论只适用于 1.0 / 1.0-Edit 两个 20B 模型，已被 EXP-05/06 的 Qwen-Image-2.1 结果取代，保留作为 1.0 与 2.1 的对比依据**：
  - **EXP-01（2026-12-15 实测，Qwen-Image 1.0 20B）**：纯 Python `diffusers + nunchaku` 路线在本机（RTX 4060 Laptop 8GB + 16GB RAM）**可正常出图且画质/指令遵循符合预期**（输出见 `runtime/outputs/bench_run1_768x768_8steps.png`），但 768×768 / 8 步单张耗时 **398.23 秒（约 6.6 分钟）**，约为 90 秒红线的 4.4 倍，峰值物理内存 15.18 GB（16GB 内存几乎打满，逐层 Offload 期间发生严重硬盘分页）。
- **EXP-02（2026-12-15 实测，Qwen-Image-Edit 本地方案）**：
  - 标准单进程 `QwenImageEditPipeline`（文本编码器 15.8GB + DiT 11.5GB 同时驻留）在本机 16GB 内存下不稳定：出现加载阶段 `os error 1450（系统资源不足）` 以及文本编码阶段 `CUDA OOM`，**不可直接用于 16GB 机器的生产调用**。
  - 改为**两阶段低内存方案**后成功：阶段 A 独立进程只加载文本编码器完成图像+指令编码（96.11s，输出 `(1, 754, 3584)` 条件嵌入），退出释放内存；阶段 B 只加载 DiT + VAE（加载 15.31s），单张 8 步编辑 **117.68s**，峰值内存 15.08GB。端到端约 **229s**（约 3.8 分钟），结果见 `runtime/outputs/bench_exp02_edit_768x768_8steps.png`，人物与构图保持良好、背景成功改为夜晚霓虹街景。
  - **判定**：编辑功能与画质通过，但端到端仍为 90s 红线的约 2.5 倍；若业务上可接受异步队列（用户提交后等待），配合“文本编码常驻服务 + 编辑任务排队”可把用户等待压缩到约 2 分钟（仍需在项目中验证），**不建议作为实时交互的本地主引擎**。

- **EXP-03（2026-12-15 实测，路线 B：ComfyUI Headless）**：
  - 已在本机部署 ComfyUI v0.49.0（`runtime/ComfyUI/`，复用同一 `.venv`）+ `ComfyUI-GGUF` 节点，通过纯 HTTP API 驱动 Qwen-Image GGUF Q4_K_S 出图。768×768 / 20 步 / cfg 2.5 / euler+simple：**端到端 235.51s（首次）、239.90s（复测）**，采样约 8.7~9.5s/步，GPU 总占用峰值 **7808 MiB**（8GB 显存基本吃满并溢出部分到内存/分块卸载）。输出见 `runtime/ComfyUI/output/bench_exp03_run1_00001_.png`、`bench_exp03_run2_00001_.png`，画质与提示词匹配良好。
  - 与 EXP-01 对比：ComfyUI 在 20 步（非 Lightning）下仍比 diffusers 单进程 8 步的 398s 更快，核心原因是 **文本编码器与 DiT 不同时占用系统内存**、按需部分加载更成熟；但单张仍约 4 分钟，超过 90s 红线。
  - **判定**：路线 B 工程可用性明显优于纯 diffusers 单进程（部署较复杂：需额外前端包、重打包 VAE、GGUF 节点与 mmproj；且 ComfyUI 提示 cu128 低于 cu130 存在性能折损，若独立环境换 cu130 理论上还能再快一些），但在 **16GB 内存 + 8GB 显存** 的硬约束下，Qwen-Image 级大模型仍不适合“90 秒内实时出图”。若切换到 8 步 Lightning 版 GGUF 权重，采样耗时可降至约 70~80s，加上加载仍约 2 分钟；要稳定达到交互级，应选择 **方案 C（本地轻量 SDXL/Illustrious + 云端 Qwen-Image-Edit 处理重型编辑/三视图）**。

- **1.0 历史总判定（已被 2.1 取代）**：EXP-01/02/03 证明 Qwen-Image 1.0 级 20B 模型在本机 16GB 内存 / 8GB 显存下虽能出图，但耗时 4~7 分钟，无法满足 90s 红线；这也是本项目最终放弃 1.0、改用 Qwen-Image-2.1 的直接原因。**当前最终选型见本节第一条（EXP-05/06）。**

- **环境备注**：本次最终路线（2.1）只需 ComfyUI v0.49 + `comfyui-frontend-package==1.61.21`（`hook_breaker_ac10a0.py` 等根文件需完整）+ `ComfyUI-GGUF`；w4a8 文本编码器必须走原生 `CLIPLoader`；1.0 历史路线才需要 `diffusers==0.36.0` 与 `pipe.enable_vae_tiling()`。

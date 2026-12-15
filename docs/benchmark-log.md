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
| EXP-02 | 待测 | 纯 Python `diffusers + nunchaku` | Qwen-Image-Edit INT4 SVDQ | 768×768 / 8 steps | - | - | - | - | 待测 | 实测画作上色/局部修改指令 |
| EXP-03 | 可选 | ComfyUI Headless | Qwen-Image GGUF Q4 或 SDXL+ControlNet | 768×768 | - | - | - | - | 视 EXP-01 决定 | 仅在方案 A 不达标时补测 |
| EXP-04 | 待测 | 云端 API（阿里云百炼） | Qwen-Image-Edit + Qwen-VL 审核 | 1024×1024 | 0 | - | 0 | <0.1 | 待测 | 国内网络直连延迟与稳定性基线 |

---

## 3. 结论摘要

- **EXP-01（2026-12-15 实测）**：纯 Python `diffusers + nunchaku` 路线在本机（RTX 4060 Laptop 8GB + 16GB RAM）**可正常出图且画质/指令遵循符合预期**（输出见 `runtime/outputs/bench_run1_768x768_8steps.png`），但 768×768 / 8 步单张耗时 **398.23 秒（约 6.6 分钟）**，约为 90 秒红线的 4.4 倍，峰值物理内存 15.18 GB（16GB 内存几乎打满，逐层 Offload 期间发生严重硬盘分页）。
- **判定**：按 ADR-002 验收标准，**方案 A 在当前 16GB 内存配置下不满足交互式使用体验**。建议优先验证 **方案 B（ComfyUI Headless，更成熟的内存/显存调度）**，或将 **方案 C（本地轻量 SDXL / Illustrious 约 10~15 秒出图 + 重型编辑/三视图走云端 DashScope）** 作为主力。ADR-002 状态待结合方案 B 实测后定稿。
- **环境备注**：必须锁定 `diffusers==0.36.0`（`>=0.37` 的 `QwenEmbedRope.forward()` 签名变更会导致 Nunchaku 1.2.1 报 `multiple values for argument 'device'`）；8GB 显存下必须开启 `pipe.enable_vae_tiling()` 防止 VAE 解码 OOM。

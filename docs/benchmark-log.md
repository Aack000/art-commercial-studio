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
| EXP-01 | 待测 | 纯 Python `diffusers + nunchaku` | Qwen-Image INT4 SVDQ (Lightning) | 768×768 / 8 steps | - | - | - | - | 待测 | 首次冷启动 + 连续 3 次热推理 |
| EXP-02 | 待测 | 纯 Python `diffusers + nunchaku` | Qwen-Image-Edit INT4 SVDQ | 768×768 / 8 steps | - | - | - | - | 待测 | 实测画作上色/局部修改指令 |
| EXP-03 | 可选 | ComfyUI Headless | Qwen-Image GGUF Q4 或 SDXL+ControlNet | 768×768 | - | - | - | - | 视 EXP-01 决定 | 仅在方案 A 不达标时补测 |
| EXP-04 | 待测 | 云端 API（阿里云百炼） | Qwen-Image-Edit + Qwen-VL 审核 | 1024×1024 | 0 | - | 0 | <0.1 | 待测 | 国内网络直连延迟与稳定性基线 |

---

## 3. 结论摘要

*（待 EXP-01 ~ EXP-04 完成后填写，并同步更新 `docs/adr/ADR-002-hybrid-inference-engine.md` 状态为 Accepted。）*

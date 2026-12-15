# 本地环境搭建与模型下载清单（Phase 0 实测用）

> **目的**：完成本地推理环境安装与模型下载，避免占用 C 盘空间；全部优先使用**官方源**，并强制将模型下载到工作区的 `runtime\models` 目录。
> **已检测本机基线**：Git `2.50.0`（OK）、Node `v24.11.1`（OK）、Python `3.11.5`（位于 `D:\Python\python.exe`，OK）、RTX 4060 Laptop 8GB / Driver `621.47`（OK）。

---

## 第 0 步：Git 账号配置与首次提交（可完全离线完成）

仓库已在 `art-commercial-studio` 目录初始化完毕（`main` 分支）。首次提交的仓库级身份配置：

```powershell
cd art-commercial-studio

# 1. 配置本仓库的 Git 用户名与邮箱（建议与 GitHub 账号一致）
git config --local user.name "Aack"
git config --local user.email "251287650+Aack000@users.noreply.github.com"

# 2. 检查待提交文件（确认没有把 runtime/ 或 Documents/ 卷进来）
git status

# 3. 首次提交（无需联网）
git add .
git commit -m "chore: 初始化项目骨架、ADR决策文档与压测脚本"
```

远程仓库（GitHub）已关联为 `origin`。若本机 22 端口不可用，使用 443 端口的 SSH 地址即可推送：

```powershell
git remote add origin ssh://git@ssh.github.com:443/Aack000/art-commercial-studio.git
git push -u origin main
```

---

## 第 1 步：检查 Windows 虚拟内存（16GB 内存防爆必看）

运行 20B 量化模型做 CPU Offload 时，16GB 物理内存会借用 SSD 虚拟内存（Pagefile）：
1. 打开 **设置 → 系统 → 系统信息 → 高级系统设置 → 性能(设置) → 高级 → 虚拟内存(更改)**。
2. 确保系统托管已开启，或手动给空间充足的固态盘分配至少 `16384 MB ~ 32768 MB` 虚拟内存。
   （本机当前：C 盘 `pagefile.sys` 初始 24 GB / 最大 40 GB，已满足要求。）

---

## 第 2 步：创建独立的 Python 3.11 虚拟环境

以下命令均在仓库根目录 `art-commercial-studio` 下执行（`..\runtime` 为工作区运行时目录）：

```powershell
D:\Python\python.exe -m venv ..\runtime\.venv
```

激活虚拟环境并锁定模型缓存到 `runtime` 目录（**每次新开终端测试前都要先执行这三行**）：

```powershell
..\runtime\.venv\Scripts\Activate.ps1
$env:HF_HOME = (Join-Path (Resolve-Path ..\runtime).Path "models\huggingface")
$env:MODELSCOPE_CACHE = (Join-Path (Resolve-Path ..\runtime).Path "models\modelscope")
```

*(提示：如果 PowerShell 报执行策略禁止运行脚本，可先执行一次 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)*

---

## 第 3 步：安装 PyTorch (CUDA) 与 Nunchaku 预编译包（版本必须严格对齐！）

> ⚠️ **最关键避坑点**：**先去查 Nunchaku 最新 Windows 预编译轮子支持哪个 `cuXXX` + `torchX.X`，再装对应的 PyTorch！** 顺序反了会导致 `nunchaku` 找不到匹配轮子。

### 3.1 打开 Nunchaku 官方 Release 页挑选轮子
在浏览器打开：[https://github.com/nunchux-ai/nunchaku/releases](https://github.com/nunchux-ai/nunchaku/releases)

在最新版本的 Assets 里，找到符合本机条件的 Windows 轮子（重点看标签）：
- 平台：`win_amd64`
- Python：`cp311-cp311`（对应 Python 3.11 虚拟环境）
- 稳定版 `v1.2.1` 可用：`nunchaku-1.2.1+cu12.8torch2.10-cp311-cp311-win_amd64.whl`（以最新实际文件名为准，记住其中的 **CUDA 版本** 和 **Torch 主次版本**，例如 `cu128` + `torch==2.10.*`）。

### 3.2 安装匹配版本的 PyTorch（官方源）
以轮子标注的 `cu128` 和 `torch 2.10` 为例（如果轮子是 `cu128torch2.7` 就把版本号改成 `2.7.*`）：

```powershell
python -m pip install --upgrade pip
pip install "torch==2.10.*" torchvision --index-url https://download.pytorch.org/whl/cu128
```

安装完验证 CUDA 是否就绪（应输出 `True` 和 `NVIDIA GeForce RTX 4060 Laptop GPU`）：

```powershell
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

### 3.3 安装选中的 Nunchaku 轮子
可直接贴 GitHub Release 的 `.whl` 直链，或下载到 `..\runtime\wheels\` 后本地安装：

```powershell
pip install "..\runtime\wheels\nunchaku-1.2.1+cu12.8torch2.10-cp311-cp311-win_amd64.whl"
```

---

## 第 4 步：安装 Diffusers 推理依赖 & 后端基础依赖（官方源）

> ⚠️ **版本锁定**：Nunchaku `1.2.1` 的 `QwenEmbedRope` 调用签名与 `diffusers >= 0.37` 不兼容（会报 `forward() got multiple values for argument 'device'`），请显式安装 **`diffusers==0.36.0`**。

```powershell
pip install "diffusers==0.36.0" transformers accelerate safetensors sentencepiece protobuf huggingface_hub
pip install -r backend\requirements.txt
```

*(如果官方源某些包下载极慢，可临时在命令末尾加 `-i https://pypi.tuna.tsinghua.edu.cn/simple`)*

---

## 第 5 步：准备测试模型（先测一个最小的，别一口气下几十 G）

先确保第 2 步的 `$env:HF_HOME` 已经设置到 `runtime` 目录，然后检查模型大小与下载方式：

1. **优先测试目标（方案 A：Qwen-Image INT4 SVDQ）**：
   - Nunchaku INT4 量化权重（RTX 4060 为 Ada 架构，务必选 **`int4`**，不要选 50 系专用的 `fp4`！）：
     - 仓库参考：`nunchaku-tech/nunchaku-qwen-image`（优先选带 **Lightning 4步/8步** 的 `svdq-int4_r32-...safetensors`，体积更小、出图快几倍）
     - 或编辑版：`nunchaku-tech/nunchaku-qwen-image-edit`
   - 基础管线配置/Text Encoder/VAE：`Qwen/Qwen-Image`（或 `Qwen/Qwen-Image-Edit`）
   - ⚠️ **体积提醒**：整套包含 `Qwen2.5-VL-7B` 文本编码器，首次下载大约需要 **15~25 GB** 硬盘空间（均会存入 `runtime\models\huggingface`）。
   - 如果 HuggingFace 官方直连超时，可在同一终端临时设置镜像后再跑下载或测试脚本：
     ```powershell
     $env:HF_ENDPOINT = "https://hf-mirror.com"
     ```

2. **云端保底 API（建议顺手注册，免费额度足够项目开发）**：
   - 阿里云百炼 DashScope 控制台：[https://bailian.console.aliyun.com/](https://bailian.console.aliyun.com/)
   - 申请一个 `DASHSCOPE_API_KEY`，复制到仓库根目录 `.env` 文件中（从 `.env.example` 复制一份改名为 `.env`）。

---

## 第 6 步：执行一键可行性压测并记录结果

依赖装好后，在仓库根目录运行压测脚本：

```powershell
# 先跑干跑检查（验证 PyTorch/CUDA/Nunchaku/Diffusers/HF_HOME 是否全通，不下载模型）
python scripts\benchmark_local_qwen.py --check-only
```

`--check-only` 全绿后，再跑真实出图压测（会按指定权重路径拉取模型并输出显存、内存、耗时报告）：

```powershell
python scripts\benchmark_local_qwen.py --transformer-path "<填入_svdq-int4_权重路径或HF仓库文件>" --steps 8 --width 768 --height 768
```

跑完后把终端打印的 **Benchmark Summary** 记录到 `docs/benchmark-log.md`，据此拍板最终采用 **纯 Python 引擎** 还是 **ComfyUI Headless**。

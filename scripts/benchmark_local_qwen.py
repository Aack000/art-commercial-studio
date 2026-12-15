"""
本地硬件可行性基准测试脚本（Phase 0）

用途：
1. --check-only 模式：检查 Python、PyTorch、CUDA、Diffusers、Nunchaku 与 HF_HOME 路径是否就绪（不下载模型）。
2. 压测模式：测试 RTX 4060 Laptop (8GB) + 16GB RAM 下运行 Nunchaku INT4 量化版 Qwen-Image 的
   加载耗时、单张推理耗时、峰值显存与峰值系统内存占用，并自动保存测试图到 runtime/outputs。
"""

from __future__ import annotations

import argparse
import gc
import os
import sys
import time
from pathlib import Path

# 仓库位于 <workspace>/art-commercial-studio，运行时目录位于同级的 <workspace>/runtime
WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HF_HOME = str(WORKSPACE_ROOT / "runtime" / "models" / "huggingface")
DEFAULT_OUTPUT_DIR = str(WORKSPACE_ROOT / "runtime" / "outputs")


def ensure_e_drive_cache() -> str:
    """强制检查并设置 HF_HOME 到 E 盘，防止模型默认下载到 C 盘。"""
    hf_home = os.environ.get("HF_HOME")
    if not hf_home:
        os.environ["HF_HOME"] = DEFAULT_HF_HOME
        hf_home = DEFAULT_HF_HOME
    Path(hf_home).mkdir(parents=True, exist_ok=True)
    return hf_home


def get_ram_used_gb() -> float | None:
    try:
        import psutil  # type: ignore

        vm = psutil.virtual_memory()
        return round(vm.used / (1024**3), 2)
    except Exception:
        return None


def run_check_only() -> int:
    print("=" * 60)
    print("【本地推理环境自检】")
    print("=" * 60)
    hf_home = ensure_e_drive_cache()
    print(f"Python 版本      : {sys.version.split()[0]} ({sys.executable})")
    print(f"HF_HOME 缓存路径 : {hf_home}")
    if hf_home.upper().startswith("C:"):
        print(f"⚠️  警告：HF_HOME 当前指向 C 盘，强烈建议改到 {DEFAULT_HF_HOME}")

    ok = True

    # 1. PyTorch & CUDA
    try:
        import torch

        cuda_ok = torch.cuda.is_available()
        print(f"PyTorch 版本     : {torch.__version__}")
        print(f"CUDA 可用        : {cuda_ok}")
        if cuda_ok:
            props = torch.cuda.get_device_properties(0)
            free_b, total_b = torch.cuda.mem_get_info(0)
            print(
                f"显卡信息         : {props.name} "
                f"(总显存 {total_b / 1024**3:.2f} GB / 当前可用 {free_b / 1024**3:.2f} GB)"
            )
        else:
            ok = False
    except Exception as exc:
        print(f"❌ PyTorch 导入失败: {exc}")
        ok = False

    # 2. Diffusers & Transformers
    for pkg in ("diffusers", "transformers", "accelerate", "safetensors"):
        try:
            mod = __import__(pkg)
            print(f"{pkg:<16}: {getattr(mod, '__version__', '已安装')}")
        except Exception as exc:
            print(f"❌ {pkg} 未安装或导入失败: {exc}")
            ok = False

    # 3. Nunchaku
    try:
        import nunchaku  # type: ignore

        print(f"nunchaku         : {getattr(nunchaku, '__version__', '已安装')}")
    except Exception as exc:
        print(f"❌ nunchaku 未安装或导入失败: {exc}")
        print("   提示：请从 https://github.com/nunchux-ai/nunchaku/releases 下载匹配 cp311 + torch 版本的 .whl 安装")
        ok = False

    # 4. 系统内存
    try:
        import psutil  # type: ignore

        vm = psutil.virtual_memory()
        swap = psutil.swap_memory()
        print(
            f"物理内存         : 已用 {vm.used / 1024**3:.2f} GB / 总计 {vm.total / 1024**3:.2f} GB "
            f"(可用 {vm.available / 1024**3:.2f} GB)"
        )
        print(
            f"虚拟内存(Swap)   : 已用 {swap.used / 1024**3:.2f} GB / 总计 {swap.total / 1024**3:.2f} GB"
        )
    except Exception:
        print("提示：未安装 psutil，跳过系统内存统计（pip install psutil）")

    print("=" * 60)
    if ok:
        print("✅ 环境自检通过！可以开始下一步真实出图压测。")
        return 0
    print("❌ 环境自检未完全通过，请按 docs/env-setup-checklist.md 补全缺失依赖。")
    return 1


def run_benchmark(args: argparse.Namespace) -> int:
    ensure_e_drive_cache()
    import torch
    from diffusers import QwenImagePipeline
    from nunchaku.models.transformers.transformer_qwenimage import (
        NunchakuQwenImageTransformer2DModel,
    )

    if not torch.cuda.is_available():
        print("❌ 未检测到可用 CUDA 显卡，无法执行本地 GPU 压测。")
        return 1

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("【开始本地 Qwen-Image INT4 可行性压测】")
    print(f"基础管线     : {args.base_model}")
    print(f"量化权重     : {args.transformer_path}")
    print(f"分辨率/步数  : {args.width}x{args.height} / {args.steps} steps / 循环 {args.runs} 次")
    print("=" * 60)

    torch.cuda.reset_peak_memory_stats()
    t_load_start = time.perf_counter()

    print("[1/3] 正在加载 Nunchaku INT4 Transformer 权重...")
    transformer = NunchakuQwenImageTransformer2DModel.from_pretrained(args.transformer_path)

    print("[2/3] 正在加载基础管线并配置 8GB 低显存逐层卸载策略...")
    pipe = QwenImagePipeline.from_pretrained(
        args.base_model,
        transformer=transformer,
        torch_dtype=torch.bfloat16,
    )
    # 针对 8GB 显存 + 16GB 内存的低显存关键策略
    transformer.set_offload(True, use_pin_memory=False, num_blocks_on_gpu=args.blocks_on_gpu)
    pipe._exclude_from_cpu_offload.append("transformer")
    pipe.enable_sequential_cpu_offload()
    # 8GB 显存下 Qwen-Image VAE 全图解码峰值显存较高，开启分块解码防 OOM
    pipe.enable_vae_tiling()

    load_seconds = time.perf_counter() - t_load_start
    print(f"模型加载完成，耗时: {load_seconds:.2f} 秒")

    infer_times: list[float] = []
    peak_ram_gb = get_ram_used_gb() or 0.0

    print("[3/3] 开始执行推理测试...")
    for idx in range(1, args.runs + 1):
        t0 = time.perf_counter()
        generator = torch.Generator(device="cpu").manual_seed(args.seed + idx - 1)
        result = pipe(
            prompt=args.prompt,
            width=args.width,
            height=args.height,
            num_inference_steps=args.steps,
            true_cfg_scale=args.cfg,
            generator=generator,
        )
        elapsed = time.perf_counter() - t0
        infer_times.append(elapsed)

        out_path = output_dir / f"bench_run{idx}_{args.width}x{args.height}_{args.steps}steps.png"
        result.images[0].save(out_path)

        cur_ram = get_ram_used_gb()
        if cur_ram and cur_ram > peak_ram_gb:
            peak_ram_gb = cur_ram
        print(f"  - 第 {idx}/{args.runs} 次出图耗时: {elapsed:.2f} 秒 -> 已保存至 {out_path}")

    peak_vram_gb = torch.cuda.max_memory_allocated() / (1024**3)
    gc.collect()
    torch.cuda.empty_cache()

    print("\n" + "=" * 60)
    print("【Benchmark Summary — 请直接复制以下结果记录到 docs/benchmark-log.md】")
    print("=" * 60)
    print(f"加载耗时         : {load_seconds:.2f} s")
    print(f"各次推理耗时     : {[round(x, 2) for x in infer_times]} s")
    print(f"平均推理耗时     : {sum(infer_times) / len(infer_times):.2f} s")
    print(f"峰值显存(VRAM)   : {peak_vram_gb:.2f} GB")
    if peak_ram_gb > 0:
        print(f"峰值物理内存(RAM): {peak_ram_gb:.2f} GB")
    print("=" * 60)
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RTX 4060 (8GB) 本地 Qwen-Image 可行性压测工具")
    parser.add_argument("--check-only", action="store_true", help="仅检查本地环境与依赖，不下载模型")
    parser.add_argument(
        "--base-model",
        default="Qwen/Qwen-Image",
        help="基础管线 HuggingFace 仓库或本地路径（默认：Qwen/Qwen-Image）",
    )
    parser.add_argument(
        "--transformer-path",
        default="",
        help="Nunchaku INT4 量化权重路径（本地 .safetensors 或 HuggingFace 路径）",
    )
    parser.add_argument("--width", type=int, default=768, help="生成宽度（默认 768）")
    parser.add_argument("--height", type=int, default=768, help="生成高度（默认 768）")
    parser.add_argument("--steps", type=int, default=8, help="推理步数（Lightning 模型建议 4 或 8）")
    parser.add_argument("--cfg", type=float, default=1.0, help="CFG 系数（Lightning 常用 1.0，标准版常用 4.0）")
    parser.add_argument("--runs", type=int, default=2, help="连续测试次数（默认 2 次，区分冷热启动）")
    parser.add_argument("--blocks-on-gpu", type=int, default=1, help="常驻显存的 Block 数量（8GB 显卡默认 1）")
    parser.add_argument("--seed", type=int, default=42, help="随机种子")
    parser.add_argument(
        "--prompt",
        default="二次元商业插画风格，一位戴着贝雷帽的少女画师正在阳光明媚的画室里给画稿上色，精细线稿，柔和赛璐璐光影",
        help="测试提示词",
    )
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="测试图片输出目录")
    return parser.parse_args()


if __name__ == "__main__":
    cli_args = parse_args()
    if cli_args.check_only:
        raise SystemExit(run_check_only())
    if not cli_args.transformer_path:
        print("❌ 压测模式必须提供 --transformer-path 参数（指向 Nunchaku INT4 .safetensors 权重）。")
        print("   如果你只想检查环境，请先运行：python scripts/benchmark_local_qwen.py --check-only")
        raise SystemExit(2)
    raise SystemExit(run_benchmark(cli_args))

"""
本地 Qwen-Image-Edit 可行性压测脚本（EXP-02）

用途：使用 Nunchaku INT4 量化权重 + 纯 Python diffusers 管线，对输入画作执行指令编辑，
记录加载耗时、单张编辑耗时、峰值显存与峰值系统内存，并保存编辑前后对比测试图。
"""

from __future__ import annotations

import argparse
import gc
import os
import sys
import time
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HF_HOME = str(WORKSPACE_ROOT / "runtime" / "models" / "huggingface")
DEFAULT_OUTPUT_DIR = str(WORKSPACE_ROOT / "runtime" / "outputs")
DEFAULT_BASE_MODEL = str(WORKSPACE_ROOT / "runtime" / "models" / "qwen-image-edit-base")


def ensure_e_drive_cache() -> str:
    hf_home = os.environ.get("HF_HOME")
    if not hf_home:
        os.environ["HF_HOME"] = DEFAULT_HF_HOME
        hf_home = DEFAULT_HF_HOME
    Path(hf_home).mkdir(parents=True, exist_ok=True)
    return hf_home


def get_ram_used_gb() -> float | None:
    try:
        import psutil  # type: ignore

        return round(psutil.virtual_memory().used / (1024**3), 2)
    except Exception:
        return None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RTX 4060 (8GB) 本地 Qwen-Image-Edit INT4 可行性压测工具")
    parser.add_argument("--base-model", default=DEFAULT_BASE_MODEL, help="Qwen-Image-Edit 基础管线目录")
    parser.add_argument("--transformer-path", required=True, help="Nunchaku INT4 Edit 量化权重 .safetensors 路径")
    parser.add_argument("--image", required=True, help="待编辑输入图片路径")
    parser.add_argument(
        "--prompt",
        default="把背景改为夜晚的城市街景，霓虹灯光，人物和构图保持不变",
        help="编辑指令",
    )
    parser.add_argument("--steps", type=int, default=8, help="推理步数（Lightning 建议 8）")
    parser.add_argument("--cfg", type=float, default=1.0, help="true_cfg_scale（Lightning 常用 1.0）")
    parser.add_argument("--blocks-on-gpu", type=int, default=1, help="常驻显存的 Block 数量（8GB 默认 1）")
    parser.add_argument("--seed", type=int, default=42, help="随机种子")
    parser.add_argument(
        "--precomputed-embeds",
        default="",
        help="可选：预计算的文本/图像条件嵌入 .pt（通过 exp02_encode 阶段生成，可避免 16GB 内存下同时驻留文本编码器与 DiT）",
    )
    parser.add_argument("--output", default=str(Path(DEFAULT_OUTPUT_DIR) / "bench_exp02_edit_768x768_8steps.png"))
    return parser.parse_args()


def run(args: argparse.Namespace) -> int:
    ensure_e_drive_cache()
    import torch
    from diffusers import QwenImageEditPipeline
    from PIL import Image
    from nunchaku.models.transformers.transformer_qwenimage import (
        NunchakuQwenImageTransformer2DModel,
    )

    if not torch.cuda.is_available():
        print("❌ 未检测到可用 CUDA 显卡，无法执行本地 GPU 压测。")
        return 1

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.open(args.image).convert("RGB")

    print("=" * 60)
    print("【开始本地 Qwen-Image-Edit INT4 可行性压测】")
    print(f"基础管线     : {args.base_model}")
    print(f"量化权重     : {args.transformer_path}")
    print(f"输入图片     : {args.image} ({image.width}x{image.height})")
    print(f"编辑指令     : {args.prompt}")
    print(f"步数 / CFG   : {args.steps} steps / true_cfg_scale={args.cfg}")
    print("=" * 60)

    torch.cuda.reset_peak_memory_stats()
    t_load_start = time.perf_counter()

    print("[1/3] 正在加载 Nunchaku INT4 Edit Transformer 权重...")
    transformer = NunchakuQwenImageTransformer2DModel.from_pretrained(args.transformer_path)

    print("[2/3] 正在加载编辑管线并配置 8GB 低显存逐层卸载策略...")
    embed_data = None
    if args.precomputed_embeds:
        # 两阶段低内存模式：文本编码器已在独立进程中完成编码并释放，本进程只驻留 DiT + VAE
        from diffusers import FlowMatchEulerDiscreteScheduler
        from diffusers.models import AutoencoderKLQwenImage

        embed_data = torch.load(args.precomputed_embeds, map_location="cpu")
        scheduler = FlowMatchEulerDiscreteScheduler.from_pretrained(args.base_model, subfolder="scheduler")
        vae = AutoencoderKLQwenImage.from_pretrained(args.base_model, subfolder="vae", torch_dtype=torch.bfloat16)
        pipe = QwenImageEditPipeline(
            scheduler=scheduler,
            vae=vae,
            text_encoder=None,
            tokenizer=None,
            processor=None,
            transformer=transformer,
        )
    else:
        pipe = QwenImageEditPipeline.from_pretrained(
            args.base_model,
            transformer=transformer,
            torch_dtype=torch.bfloat16,
        )
    transformer.set_offload(True, use_pin_memory=False, num_blocks_on_gpu=args.blocks_on_gpu)
    pipe._exclude_from_cpu_offload.append("transformer")
    pipe.enable_sequential_cpu_offload()
    pipe.enable_vae_tiling()

    load_seconds = time.perf_counter() - t_load_start
    print(f"模型加载完成，耗时: {load_seconds:.2f} 秒")

    print("[3/3] 开始执行编辑推理...")
    peak_ram_gb = get_ram_used_gb() or 0.0
    t0 = time.perf_counter()
    generator = torch.Generator(device="cpu").manual_seed(args.seed)
    call_kwargs = {
        "image": image,
        "true_cfg_scale": args.cfg,
        "num_inference_steps": args.steps,
        "generator": generator,
    }
    if embed_data is not None:
        call_kwargs["prompt_embeds"] = embed_data["prompt_embeds"].to("cuda")
        call_kwargs["prompt_embeds_mask"] = embed_data["prompt_embeds_mask"].to("cuda")
    else:
        call_kwargs["prompt"] = args.prompt
    result = pipe(**call_kwargs)
    elapsed = time.perf_counter() - t0
    cur_ram = get_ram_used_gb()
    if cur_ram and cur_ram > peak_ram_gb:
        peak_ram_gb = cur_ram

    result.images[0].save(out_path)
    peak_vram_gb = torch.cuda.max_memory_allocated() / (1024**3)
    gc.collect()
    torch.cuda.empty_cache()

    print("\n" + "=" * 60)
    print("【EXP-02 Benchmark Summary — 请记录到 docs/benchmark-log.md】")
    print("=" * 60)
    print(f"加载耗时         : {load_seconds:.2f} s")
    print(f"单张编辑耗时     : {elapsed:.2f} s")
    print(f"峰值显存(VRAM)   : {peak_vram_gb:.2f} GB")
    if peak_ram_gb > 0:
        print(f"峰值物理内存(RAM): {peak_ram_gb:.2f} GB")
    print(f"输出图片         : {out_path}")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    raise SystemExit(run(parse_args()))

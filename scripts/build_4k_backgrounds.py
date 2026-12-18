"""
4K UHD (3840x2160) 抗锯齿雪山 GIS 背景与预烘焙光学磨砂贴图构建器

- 基底图：本机 RTX 4060 RealESRGAN_x4plus 4x AI 超分雪山（5376x3024 -> 3840x2160）
- V1 地形等高环：原生 4K SDF 精确欧氏距离亚像素抗锯齿（彻底根治 1-bit 锯齿/齿线）
- V2.6 山脊流线 + 香槟金 + TIN：8K (7680x4320) -> 4K (3840x2160) 2x SSAA Lanczos 超采样抗锯齿
- 同步生成 1280x720 预烘焙高斯模糊磨砂贴图（*_frost.webp，5~13KB），实现 0ms 实时模糊开销。
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter, sobel

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import generate_gis_overlay_v2 as v2  # noqa: E402

PROJECT_ROOT = SCRIPT_DIR.parents[1]
SRC_4K = PROJECT_ROOT / "runtime" / "outputs" / "bg_4k"
OUT_BG = SCRIPT_DIR.parent / "frontend" / "public" / "bg"
W, H = 3840, 2160


def load_mono_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def build_v1_overlay_4k_aa(base_4k: Image.Image, mode: str) -> Image.Image:
    """原生 4K SDF 亚像素抗锯齿 V1 地形等高环 + 经纬细网。"""
    w2, h2 = W // 2, H // 2
    base_half = base_4k.resize((w2, h2), Image.Resampling.LANCZOS)
    arr = np.asarray(base_half, dtype=np.float32) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    y_norm = np.linspace(0.0, 1.0, h2, dtype=np.float32)[:, None]
    x_norm = np.linspace(0.0, 1.0, w2, dtype=np.float32)[None, :]

    gx = sobel(gaussian_filter(luma, sigma=2.2), axis=1)
    gy = sobel(gaussian_filter(luma, sigma=2.2), axis=0)
    grad_mag = np.hypot(gx, gy)
    terrain_energy = gaussian_filter(grad_mag, sigma=14.0)
    terrain_norm = terrain_energy / (np.percentile(terrain_energy, 98) + 1e-6)

    mountain_mask = np.clip((y_norm - 0.48) * 5.2, 0.0, 1.0) * np.clip(terrain_norm * 1.9 + 0.28, 0.0, 1.0)
    mountain_mask = gaussian_filter(mountain_mask, sigma=6.0)

    ridge_field = gaussian_filter(luma, sigma=22.0) * 0.58 + gaussian_filter(terrain_norm, sigma=26.0) * 0.42
    dem_half = ridge_field * 0.72 + (1.0 - y_norm) * 0.46 + 0.05 * np.sin(x_norm * np.pi * 3.0)
    dem_half = gaussian_filter(dem_half, sigma=10.5)
    dem_half = (dem_half - dem_half.min()) / (dem_half.max() - dem_half.min() + 1e-6)

    # 双三次平滑插值至原生 4K
    dem = np.asarray(Image.fromarray(dem_half, mode="F").resize((W, H), Image.Resampling.BICUBIC), dtype=np.float32)
    m_mask = np.asarray(
        Image.fromarray(mountain_mask, mode="F").resize((W, H), Image.Resampling.BICUBIC), dtype=np.float32
    )

    # 精确像素级梯度模长 ||∇dem||，用于欧氏像素距离 SDF 抗锯齿
    d_y, d_x = np.gradient(dem)
    grad_len = np.hypot(d_x, d_y) + 1e-5

    if mode == "day":
        grid_rgb = (68, 102, 146)
        grid_alpha_max = 30
        major_rgba = (37, 99, 235, 154)
        minor_rgba = (56, 118, 182, 88)
        block_colors = [(59, 130, 246, 26), (14, 165, 233, 22), (71, 85, 105, 20)]
        marker_rgb = (30, 64, 145)
        text_rgba = (26, 54, 108, 180)
    else:
        grid_rgb = (148, 189, 238)
        grid_alpha_max = 28
        major_rgba = (125, 211, 252, 160)
        minor_rgba = (147, 197, 253, 84)
        block_colors = [(56, 189, 248, 26), (96, 165, 250, 22), (148, 163, 184, 18)]
        marker_rgb = (186, 230, 253)
        text_rgba = (196, 230, 255, 185)

    levels = np.linspace(0.14, 0.90, 22)
    major_cov = np.zeros((H, W), dtype=np.float32)
    minor_cov = np.zeros((H, W), dtype=np.float32)

    for idx, lv in enumerate(levels):
        dist_px = np.abs(dem - lv) / grad_len
        if idx % 3 == 0:
            cov = 1.0 - smoothstep(1.15, 2.45, dist_px)
            major_cov = np.maximum(major_cov, cov)
        else:
            cov = 1.0 - smoothstep(0.60, 1.75, dist_px)
            minor_cov = np.maximum(minor_cov, cov)

    vis_w = np.clip((m_mask - 0.16) * 2.1, 0.0, 1.0)
    major_cov *= vis_w
    minor_cov *= vis_w

    a_min = minor_cov * (minor_rgba[3] / 255.0)
    a_maj = major_cov * (major_rgba[3] / 255.0)
    out_a = a_maj + a_min * (1.0 - a_maj)
    safe_a = np.maximum(out_a, 1e-6)
    ov_arr = np.zeros((H, W, 4), dtype=np.uint8)
    for c in range(3):
        col = (major_rgba[c] * a_maj + minor_rgba[c] * a_min * (1.0 - a_maj)) / safe_a
        ov_arr[:, :, c] = np.clip(col, 0, 255).astype(np.uint8)
    ov_arr[:, :, 3] = np.clip(out_a * 255.0, 0, 255).astype(np.uint8)
    contour_img = Image.fromarray(ov_arr, mode="RGBA")

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cell = 128
    bdraw = ImageDraw.Draw(overlay)
    for row in range(0, H, cell):
        for col in range(0, W, cell):
            mv = float(m_mask[min(row + cell // 2, H - 1), min(col + cell // 2, W - 1)])
            if mv < 0.34 or ((row // cell) * 7 + (col // cell) * 13) % 5 != 0:
                continue
            dv = float(dem[min(row + cell // 2, H - 1), min(col + cell // 2, W - 1)])
            r, g, b, a = block_colors[int(dv * 10) % len(block_colors)]
            sa = int(a * min(1.0, mv * 1.15))
            bdraw.rectangle([col + 4, row + 4, col + cell - 4, row + cell - 4], fill=(r, g, b, sa))
            if ((row // cell) + (col // cell)) % 3 == 0:
                bdraw.rectangle(
                    [col + 4, row + 4, col + cell - 4, row + cell - 4],
                    outline=(r, g, b, min(72, sa * 2)),
                    width=2,
                )

    overlay = Image.alpha_composite(overlay, contour_img)
    draw = ImageDraw.Draw(overlay)
    grid_step = 192
    for x in range(grid_step, W, grid_step):
        cd = abs(x / W - 0.5) * 2.0
        a = int(grid_alpha_max * (0.45 + 0.55 * cd))
        draw.line([(x, 0), (x, H)], fill=(*grid_rgb, a), width=2)
    for y in range(grid_step, H, grid_step):
        a = int(grid_alpha_max * (0.45 if y < H * 0.45 else 0.92))
        draw.line([(0, y), (W, y)], fill=(*grid_rgb, a), width=2)

    for y in range(grid_step, H, grid_step * 2):
        for x in range(grid_step, W, grid_step * 2):
            if 0.25 * W < x < 0.75 * W and y < 0.52 * H:
                continue
            ca = 92 if y > H * 0.5 else 50
            draw.line([(x - 8, y), (x + 8, y)], fill=(*marker_rgb, ca), width=2)
            draw.line([(x, y - 8), (x, y + 8)], fill=(*marker_rgb, ca), width=2)

    font_sm = load_mono_font(28)
    font_xs = load_mono_font(24)
    peaks = [
        (int(W * 0.21), int(H * 0.57), "PK-01 · 5,842m", "33°14'18\"N  91°52'04\"E"),
        (int(W * 0.81), int(H * 0.56), "PK-02 · 5,618m", "33°15'02\"N  92°04'31\"E"),
        (int(W * 0.11), int(H * 0.78), "DEM 30M · CONTOUR 120M", "SLOPE 38.4° · NNE"),
        (int(W * 0.84), int(H * 0.83), "GLACIER SECTOR B4", "ALBEDO 0.82 · CLEAR"),
    ]
    for px, py, title, sub in peaks:
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], outline=(*marker_rgb, 180), width=2)
        draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(*marker_rgb, 215))
        draw.line([(px + 12, py), (px + 56, py - 28)], fill=(*marker_rgb, 135), width=2)
        draw.text((px + 64, py - 48), title, fill=text_rgba, font=font_sm)
        draw.text((px + 64, py - 14), sub, fill=(*text_rgba[:3], int(text_rgba[3] * 0.72)), font=font_xs)

    for i, lon in enumerate(["91°45'E", "91°50'E", "91°55'E", "92°00'E", "92°05'E", "92°10'E"]):
        lx = int(W * (0.08 + i * 0.165))
        draw.line([(lx, H - 28), (lx, H - 8)], fill=(*marker_rgb, 110), width=2)
        draw.text((lx + 12, H - 40), lon, fill=(*text_rgba[:3], 120), font=font_xs)

    return overlay


def build_v2_overlay_4k_ssaa(sky: np.ndarray, mid: np.ndarray, near: np.ndarray, style: str) -> Image.Image:
    """8K (7680x4320) -> 4K (3840x2160) 2x SSAA Lanczos 超采样抗锯齿 V2.6 山脊流线。"""
    orig_line = ImageDraw.ImageDraw.line
    orig_ellipse = ImageDraw.ImageDraw.ellipse
    orig_load_font = v2.load_font

    def scaled_line(self, xy, fill=None, width=0, joint=None):
        return orig_line(self, xy, fill=fill, width=max(1, int(round(width * 2))), joint=joint)

    def scaled_ellipse(self, xy, fill=None, outline=None, width=1):
        return orig_ellipse(self, xy, fill=fill, outline=outline, width=max(1, int(round(width * 2))))

    def scaled_font(size: int):
        return orig_load_font(size * 2)

    ImageDraw.ImageDraw.line = scaled_line  # type: ignore[method-assign]
    ImageDraw.ImageDraw.ellipse = scaled_ellipse  # type: ignore[method-assign]
    v2.load_font = scaled_font
    try:
        return v2.render_v25_overlay(sky, mid, near, style, W, H)
    finally:
        ImageDraw.ImageDraw.line = orig_line  # type: ignore[method-assign]
        ImageDraw.ImageDraw.ellipse = orig_ellipse  # type: ignore[method-assign]
        v2.load_font = orig_load_font


def blend_overlay(
    base_rgb: Image.Image,
    overlay_rgba: Image.Image,
    ov_opacity: float = 0.96,
    scrim_rgba: tuple[int, int, int, int] | None = None,
) -> Image.Image:
    if ov_opacity < 0.999:
        r, g, b, a = overlay_rgba.split()
        a = a.point(lambda val: int(val * ov_opacity))
        overlay_rgba = Image.merge("RGBA", (r, g, b, a))
    comp = Image.alpha_composite(base_rgb.convert("RGBA"), overlay_rgba)
    if scrim_rgba is not None:
        comp = Image.alpha_composite(comp, Image.new("RGBA", comp.size, scrim_rgba))
    return comp.convert("RGB")


def make_frosted_twin(sharp_rgb: Image.Image, is_night: bool) -> Image.Image:
    small = sharp_rgb.resize((1280, 720), Image.Resampling.LANCZOS)
    frosted = small.filter(ImageFilter.GaussianBlur(radius=11))
    return ImageEnhance.Color(frosted).enhance(1.22 if not is_night else 1.18)


def main() -> None:
    t0 = time.time()
    OUT_BG.mkdir(parents=True, exist_ok=True)

    day_4k = ImageEnhance.Contrast(Image.open(SRC_4K / "alpine_day_4k.png").convert("RGB")).enhance(1.04)
    night_4k = ImageEnhance.Contrast(Image.open(SRC_4K / "alpine_night_4k.png").convert("RGB")).enhance(1.06)

    day_1080 = day_4k.resize((1920, 1080), Image.Resampling.LANCZOS)
    night_1080 = night_4k.resize((1920, 1080), Image.Resampling.LANCZOS)
    sky_day = v2.extract_skyline(day_1080, "day")
    sky_night = v2.extract_skyline(night_1080, "night")
    mid_d, near_d = v2.extract_terrain_relief(day_1080)
    mid_n, near_n = v2.extract_terrain_relief(night_1080)

    sky_day_4k = np.interp(np.linspace(0, 1, W), np.linspace(0, 1, len(sky_day)), sky_day).astype(np.float32)
    ws_day_4k = v2.make_highkey_watercolor_base(day_4k, sky_day_4k)

    print("1/2 Rendering V1 4K SDF sub-pixel anti-aliased overlays...")
    ov_day_v1 = build_v1_overlay_4k_aa(day_4k, "day")
    ov_night_v1 = build_v1_overlay_4k_aa(night_4k, "night")

    print("2/2 Rendering V2 8K->4K 2x SSAA overlays...")
    ov_day_v2 = build_v2_overlay_4k_ssaa(sky_day, mid_d, near_d, "day_photo")
    ov_hk_v2 = build_v2_overlay_4k_ssaa(sky_day, mid_d, near_d, "day_highkey")
    ov_night_v2 = build_v2_overlay_4k_ssaa(sky_night, mid_n, near_n, "night_photo")

    variants = [
        ("bg_portal_day_v2", blend_overlay(day_4k, ov_day_v2, 0.96), False),
        ("bg_portal_night_v2", blend_overlay(night_4k, ov_night_v2, 0.96), True),
        ("bg_ws_day_v2", blend_overlay(ws_day_4k, ov_hk_v2, 0.94), False),
        ("bg_ws_night_v2", blend_overlay(night_4k, ov_night_v2, 0.62, scrim_rgba=(9, 16, 30, 88)), True),
        ("bg_portal_day_v1", blend_overlay(day_4k, ov_day_v1, 0.96), False),
        ("bg_portal_night_v1", blend_overlay(night_4k, ov_night_v1, 0.96), True),
        ("bg_ws_day_v1", blend_overlay(day_4k, ov_day_v1, 0.56, scrim_rgba=(241, 246, 253, 96)), False),
        ("bg_ws_night_v1", blend_overlay(night_4k, ov_night_v1, 0.56, scrim_rgba=(9, 16, 30, 96)), True),
    ]

    for name, sharp_img, is_night in variants:
        p_sharp = OUT_BG / f"{name}.webp"
        p_frost = OUT_BG / f"{name}_frost.webp"
        sharp_img.save(p_sharp, "WEBP", quality=92, method=4)
        make_frosted_twin(sharp_img, is_night).save(p_frost, "WEBP", quality=86, method=4)
        print(f"  {name}: 4K={p_sharp.stat().st_size // 1024}KB | frost={p_frost.stat().st_size // 1024}KB")

    print(f"All 8 anti-aliased 4K backgrounds rebuilt in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

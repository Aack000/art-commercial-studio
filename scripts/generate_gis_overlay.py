"""
GIS Data Art 独立透明 PNG 图层生成器

基于真实雪山实景图的山脊轮廓与明暗高程场，提取地形等高线（Contour Isolines）、
经纬坐标网格（Graticule）、半透明坡向/高程数据色块与测绘注记，
主动匹配原图昼/夜冷蓝雪山色系，保证在不破坏真实风景美感的前提下形成高级 GIS 数据艺术叠层。
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, sobel

REPO_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = REPO_ROOT.parent
DAY_SRC = PROJECT_ROOT / "runtime" / "outputs" / "bg_4k" / "alpine_day_4k.png"
NIGHT_SRC = PROJECT_ROOT / "runtime" / "outputs" / "bg_4k" / "alpine_night_4k.png"

OUT_BG_DIR = REPO_ROOT / "frontend" / "public" / "bg"
PREVIEW_DIR = PROJECT_ROOT / "runtime" / "outputs"


def load_mono_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def build_gis_overlay(src_path: Path, mode: str, target_w: int = 1920, target_h: int = 1080) -> tuple[Image.Image, Image.Image]:
    base = Image.open(src_path).convert("RGB").resize((target_w, target_h), Image.Resampling.LANCZOS)
    arr = np.asarray(base, dtype=np.float32) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # 1. 构造对齐真实山脊的平滑伪高程场（DEM）与山体区域掩码
    y_norm = np.linspace(0.0, 1.0, target_h, dtype=np.float32)[:, None]
    x_norm = np.linspace(0.0, 1.0, target_w, dtype=np.float32)[None, :]

    # 利用亮度梯度 + 垂直位置识别下半区雪山轮廓（天空柔和无强梯度，雪岭有丰富肌理）
    gx = sobel(gaussian_filter(luma, sigma=2.2), axis=1)
    gy = sobel(gaussian_filter(luma, sigma=2.2), axis=0)
    grad_mag = np.hypot(gx, gy)
    terrain_energy = gaussian_filter(grad_mag, sigma=14.0)
    terrain_norm = terrain_energy / (np.percentile(terrain_energy, 98) + 1e-6)

    # 山体掩码：集中在图像下方 ~48% 区域并顺着真实山脊柔和过渡
    mountain_mask = np.clip((y_norm - 0.48) * 5.2, 0.0, 1.0) * np.clip(terrain_norm * 1.9 + 0.28, 0.0, 1.0)
    mountain_mask = gaussian_filter(mountain_mask, sigma=6.0)

    # 合成连续平滑的伪高程场：随真实山脊亮度与坡度波动，形成自然有机等高线
    ridge_field = gaussian_filter(luma, sigma=22.0) * 0.58 + gaussian_filter(terrain_norm, sigma=26.0) * 0.42
    dem = ridge_field * 0.72 + (1.0 - y_norm) * 0.46 + 0.05 * np.sin(x_norm * np.pi * 3.0)
    dem = gaussian_filter(dem, sigma=10.0)
    dem = (dem - dem.min()) / (dem.max() - dem.min() + 1e-6)

    # 2. 按昼/夜原图主色调精准校准配色（绝不违和、不抢原图风景主体）
    if mode == "day":
        grid_rgb = (68, 102, 146)
        grid_alpha_max = 30
        major_contour_rgba = (37, 99, 235, 138)    # 锐利冰川钴蓝主等高线
        minor_contour_rgba = (56, 118, 182, 78)    # 锐利雾蓝次等高线
        block_colors = [
            (59, 130, 246, 26),   # 冰川浅蓝高程带
            (14, 165, 233, 22),   # 冰隙青色坡向块
            (71, 85, 105, 20),    # 岩青灰阴影数据块
        ]
        marker_rgb = (30, 64, 145)
        text_rgba = (26, 54, 108, 175)
    else:
        grid_rgb = (148, 189, 238)
        grid_alpha_max = 28
        major_contour_rgba = (125, 211, 252, 142)  # 星夜冰青主等高线
        minor_contour_rgba = (147, 197, 253, 76)   # 银蓝次等高线
        block_colors = [
            (56, 189, 248, 26),
            (96, 165, 250, 22),
            (148, 163, 184, 18),
        ]
        marker_rgb = (186, 230, 253)
        text_rgba = (196, 230, 255, 180)

    overlay = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    ov_arr = np.zeros((target_h, target_w, 4), dtype=np.uint8)

    # 3. 绘制半透明 GIS 高程/坡向栅格色块（仅覆盖真实山体侧翼，留出中间透视空间）
    cell = 64
    block_layer = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(block_layer)
    for row in range(0, target_h, cell):
        for col in range(0, target_w, cell):
            m_val = float(mountain_mask[min(row + cell // 2, target_h - 1), min(col + cell // 2, target_w - 1)])
            if m_val < 0.34:
                continue
            d_val = float(dem[min(row + cell // 2, target_h - 1), min(col + cell // 2, target_w - 1)])
            # 有节奏地稀疏排布数据块，形成 GIS 遥感分类视觉，绝不铺满遮挡雪山
            if ((row // cell) * 7 + (col // cell) * 13) % 5 != 0:
                continue
            color_idx = int(d_val * 10) % len(block_colors)
            r, g, b, a = block_colors[color_idx]
            scaled_a = int(a * min(1.0, m_val * 1.15))
            bdraw.rectangle([col + 2, row + 2, col + cell - 2, row + cell - 2], fill=(r, g, b, scaled_a))
            # 部分高程格加一条细微边界框
            if ((row // cell) + (col // cell)) % 3 == 0:
                bdraw.rectangle(
                    [col + 2, row + 2, col + cell - 2, row + cell - 2],
                    outline=(r, g, b, min(72, scaled_a * 2)),
                    width=1,
                )

    # 4. 像素级零交叉提取 1px 锐利瑞士地形等高线（彻底避免模糊粗带）
    levels = np.linspace(0.14, 0.90, 22)
    contour_mask_major = np.zeros((target_h, target_w), dtype=np.float32)
    contour_mask_minor = np.zeros((target_h, target_w), dtype=np.float32)

    for idx, lv in enumerate(levels):
        above = dem >= lv
        edge = np.zeros_like(above)
        edge[:-1, :] |= above[:-1, :] != above[1:, :]
        edge[:, :-1] |= above[:, :-1] != above[:, 1:]
        is_major = (idx % 3 == 0)
        if is_major:
            # 主等高线略加粗至 ~1.5px 保持高辨识度
            thick = edge.copy()
            thick[1:, :] |= edge[:-1, :]
            contour_mask_major = np.maximum(contour_mask_major, thick.astype(np.float32))
        else:
            contour_mask_minor = np.maximum(contour_mask_minor, edge.astype(np.float32))

    # 严格贴合真实山脊轮廓（天空留白区彻底干净，仅山体与近山脊呈现锐利 GIS 等高线）
    vis_weight = np.clip((mountain_mask - 0.16) * 2.1, 0.0, 1.0)
    contour_mask_major *= vis_weight
    contour_mask_minor *= vis_weight

    # 写入次等高线与主等高线到 RGBA 数组
    for mask_arr, rgba in (
        (contour_mask_minor, minor_contour_rgba),
        (contour_mask_major, major_contour_rgba),
    ):
        a_ch = (mask_arr * rgba[3]).astype(np.uint8)
        sel = a_ch > ov_arr[:, :, 3]
        ov_arr[sel, 0] = rgba[0]
        ov_arr[sel, 1] = rgba[1]
        ov_arr[sel, 2] = rgba[2]
        ov_arr[sel, 3] = a_ch[sel]

    contour_img = Image.fromarray(ov_arr, mode="RGBA")
    overlay = Image.alpha_composite(overlay, block_layer)
    overlay = Image.alpha_composite(overlay, contour_img)

    # 5. 绘制经纬坐标细网格 + 山峰测绘十字点 + 海拔与经纬标尺注记
    draw = ImageDraw.Draw(overlay)
    grid_step = 96
    for x in range(grid_step, target_w, grid_step):
        # 中心文字区域降低网格透明度，保证 DeepSeek 风格首屏极端清爽
        center_dist = abs(x / target_w - 0.5) * 2.0
        a = int(grid_alpha_max * (0.45 + 0.55 * center_dist))
        draw.line([(x, 0), (x, target_h)], fill=(*grid_rgb, a), width=1)
    for y in range(grid_step, target_h, grid_step):
        a = int(grid_alpha_max * (0.45 if y < target_h * 0.45 else 0.92))
        draw.line([(0, y), (target_w, y)], fill=(*grid_rgb, a), width=1)

    # 在经纬交点加极克制的测绘小十字（稀疏分布）
    for y in range(grid_step, target_h, grid_step * 2):
        for x in range(grid_step, target_w, grid_step * 2):
            if 0.25 * target_w < x < 0.75 * target_w and y < 0.52 * target_h:
                continue
            cross_a = 90 if y > target_h * 0.5 else 48
            draw.line([(x - 4, y), (x + 4, y)], fill=(*marker_rgb, cross_a), width=1)
            draw.line([(x, y - 4), (x, y + 4)], fill=(*marker_rgb, cross_a), width=1)

    # 精选 4 个测绘高程标点（避开中间 UI 交互框，落在左右雪峰区域）
    font_sm = load_mono_font(14)
    font_xs = load_mono_font(12)
    peaks = [
        (int(target_w * 0.21), int(target_h * 0.57), "PK-01 · 5,842m", "33°14'18\"N  91°52'04\"E"),
        (int(target_w * 0.81), int(target_h * 0.56), "PK-02 · 5,618m", "33°15'02\"N  92°04'31\"E"),
        (int(target_w * 0.11), int(target_h * 0.78), "DEM 30M · CONTOUR 120M", "SLOPE 38.4° · NNE"),
        (int(target_w * 0.84), int(target_h * 0.83), "GLACIER SECTOR B4", "ALBEDO 0.82 · CLEAR"),
    ]
    for px, py, title, sub in peaks:
        draw.ellipse([px - 4, py - 4, px + 4, py + 4], outline=(*marker_rgb, 175), width=1)
        draw.ellipse([px - 1, py - 1, px + 1, py + 1], fill=(*marker_rgb, 210))
        draw.line([(px + 6, py), (px + 28, py - 14)], fill=(*marker_rgb, 130), width=1)
        draw.text((px + 32, py - 24), title, fill=text_rgba, font=font_sm)
        draw.text((px + 32, py - 7), sub, fill=(*text_rgba[:3], int(text_rgba[3] * 0.72)), font=font_xs)

    # 底部极细经度刻度尺
    for i, lon in enumerate(["91°45'E", "91°50'E", "91°55'E", "92°00'E", "92°05'E", "92°10'E"]):
        lx = int(target_w * (0.08 + i * 0.165))
        draw.line([(lx, target_h - 14), (lx, target_h - 4)], fill=(*marker_rgb, 110), width=1)
        draw.text((lx + 6, target_h - 20), lon, fill=(*text_rgba[:3], 115), font=font_xs)

    composite = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")
    return base, overlay, composite


def main() -> None:
    OUT_BG_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    for mode, src in (("day", DAY_SRC), ("night", NIGHT_SRC)):
        base, overlay, composite = build_gis_overlay(src, mode)
        base_out = OUT_BG_DIR / f"alpine_{mode}.webp"
        ov_out = OUT_BG_DIR / f"gis_overlay_{mode}.png"
        prev_out = PREVIEW_DIR / f"gis_preview_{mode}.jpg"

        base.save(base_out, "WEBP", quality=88)
        overlay.save(ov_out, "PNG", optimize=True)
        composite.save(prev_out, "JPEG", quality=90)
        print(
            f"[{mode}] base={base_out.stat().st_size // 1024}KB | "
            f"gis_png={ov_out.stat().st_size // 1024}KB | preview={prev_out}"
        )


if __name__ == "__main__":
    main()

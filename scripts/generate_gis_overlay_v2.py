"""
GIS Data Art V2.5 高辨识度预览生成器

在 V2 基础上全面强化线条密度、色相对比与真实地形贴合度：
- 解决“白雪底上白线发虚”问题：昼间实景改用 冰川钴蓝 + 岩青蓝 + 饱满暖金主线 组合，存在感媲美 V1 且透视完全顺应平视山脊；
- 强化高白淡蓝水彩工作台版（图 1 同款）山影层次，使纯白流线、香槟金主线与右下角 TIN 三角网根根清晰；
- 加密并提亮夜间版冰青/银白/暖金流线与右下角 Delaunay TIN 三角网。
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, gaussian_filter1d, sobel
from scipy.signal import find_peaks
from scipy.spatial import Delaunay

REPO_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = REPO_ROOT.parent
DAY_SRC = PROJECT_ROOT / "runtime" / "outputs" / "bg_4k" / "alpine_day_4k.png"
NIGHT_SRC = PROJECT_ROOT / "runtime" / "outputs" / "bg_4k" / "alpine_night_4k.png"
PREVIEW_DIR = PROJECT_ROOT / "runtime" / "outputs"


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def extract_skyline(img: Image.Image, mode: str) -> np.ndarray:
    w, h = img.size
    arr = np.asarray(img, dtype=np.float32) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    gx = sobel(gaussian_filter(luma, sigma=1.4), axis=1)
    gy = sobel(gaussian_filter(luma, sigma=1.4), axis=0)
    grad = np.hypot(gx, gy)

    y_start = int(h * 0.44)
    y_end = int(h * 0.86)
    skyline = np.full(w, int(h * 0.65), dtype=np.float32)

    grad_thresh = 0.11 if mode == "day" else 0.055
    for x in range(w):
        col_g = grad[y_start:y_end, x]
        hits = np.where(col_g > grad_thresh)[0]
        if len(hits) > 0:
            skyline[x] = y_start + hits[0]

    skyline = gaussian_filter1d(skyline, sigma=6.5)
    return skyline / float(h)


def extract_terrain_relief(img: Image.Image, n_pts: int = 260) -> tuple[np.ndarray, np.ndarray]:
    """提取中景与近景的真实亮度起伏曲线，让等高流线自然贴合山谷与山脊阴影。"""
    w, h = img.size
    arr = np.asarray(img, dtype=np.float32) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    xs_idx = np.linspace(0, w - 1, n_pts).astype(int)

    mid_band = luma[int(h * 0.60) : int(h * 0.78), :][:, xs_idx].mean(axis=0)
    near_band = luma[int(h * 0.76) : int(h * 0.96), :][:, xs_idx].mean(axis=0)

    mid_rel = gaussian_filter1d(mid_band - mid_band.mean(), sigma=8.0)
    near_rel = gaussian_filter1d(near_band - near_band.mean(), sigma=9.0)
    return mid_rel, near_rel


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    color: tuple[int, int, int, int],
    width: int = 3,
    dash: int = 12,
    gap: int = 9,
) -> None:
    x0, y0 = p0
    x1, y1 = p1
    dist = float(np.hypot(x1 - x0, y1 - y0))
    if dist < 1:
        return
    dx, dy = (x1 - x0) / dist, (y1 - y0) / dist
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + dash)
        draw.line(
            [(x0 + dx * pos, y0 + dy * pos), (x0 + dx * end, y0 + dy * end)],
            fill=color,
            width=width,
        )
        pos += dash + gap


def draw_polyline_smooth(
    draw: ImageDraw.ImageDraw,
    xs: np.ndarray,
    ys: np.ndarray,
    color: tuple[int, int, int, int],
    width: int = 3,
    dashed: bool = False,
) -> None:
    pts = [(float(x), float(y)) for x, y in zip(xs, ys)]
    if not dashed:
        draw.line(pts, fill=color, width=width, joint="curve")
        return
    step = 4
    for i in range(0, len(pts) - step, step * 2):
        draw.line(pts[i : i + step + 1], fill=color, width=width, joint="curve")


def draw_crosshair(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    arm: float,
    color: tuple[int, int, int, int],
    width: int = 3,
) -> None:
    draw.line([(cx - arm, cy), (cx + arm, cy)], fill=color, width=width)
    draw.line([(cx, cy - arm), (cx, cy + arm)], fill=color, width=width)


def draw_node_ring(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    ring_color: tuple[int, int, int, int],
    core_color: tuple[int, int, int, int],
    halo_color: tuple[int, int, int, int] | None = None,
    width: int = 3,
) -> None:
    if halo_color:
        hr = r * 1.65
        draw.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=halo_color)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ring_color, width=width)
    cr = max(3.0, r * 0.44)
    draw.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=core_color)


def make_highkey_watercolor_base(day_base: Image.Image, skyline_norm: np.ndarray) -> Image.Image:
    """图 1 同款：纯白天空 + 层次更丰富、饱和度适中的冰灰蓝水彩山影（让白色流线清晰跳出）。"""
    w, h = day_base.size
    arr = np.asarray(day_base, dtype=np.float32) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    sky_y = skyline_norm[None, :]
    below = np.clip((yy - sky_y + 0.006) / 0.018, 0.0, 1.0)
    below = gaussian_filter(below, sigma=1.8)

    soft_luma = gaussian_filter(luma, sigma=1.4)
    depth_tint = np.clip((yy - sky_y) / 0.44, 0.0, 1.0)

    # 强化中下层冰灰蓝水彩体块（复刻参考图 1 中下方的灰蓝山体，衬托纯白流线与香槟金线）
    shadow = np.clip((1.0 - soft_luma) * 0.85 + np.power(depth_tint, 0.85) * 0.52, 0.0, 0.92)
    m_r = 0.965 - shadow * 0.36
    m_g = 0.980 - shadow * 0.27
    m_b = 0.995 - shadow * 0.18

    out = np.zeros_like(arr)
    out[:, :, 0] = 0.994 * (1.0 - below) + m_r * below
    out[:, :, 1] = 0.996 * (1.0 - below) + m_g * below
    out[:, :, 2] = 0.999 * (1.0 - below) + m_b * below
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def render_v25_overlay(
    skyline_norm: np.ndarray,
    mid_relief: np.ndarray,
    near_relief: np.ndarray,
    style: str,
    out_w: int = 1920,
    out_h: int = 1080,
) -> Image.Image:
    scale = 2
    W, H = out_w * scale, out_h * scale
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # 高对比、与雪山完全和谐的专业 GIS 配色
    if style == "day_photo":
        # 昼间雪山极亮，主线改用冰川钴蓝 + 深岩青蓝 + 饱满香槟暖金，告别白雪吃白线！
        band_rgba_1 = (72, 134, 198, 66)
        band_rgba_2 = (42, 92, 152, 74)
        primary_line = (30, 86, 196, 195)      # 清晰冰川钴蓝主线
        secondary_line = (54, 118, 186, 140)   # 雾青蓝次线
        highlight_line = (255, 255, 255, 190)  # 暗坡提亮白线
        gold_line = (218, 162, 56, 240)        # 饱满香槟金主线
        gold_soft = (212, 160, 66, 175)
        drop_rgba = (28, 72, 158, 185)
        peak_ring = (30, 86, 196, 235)
        peak_halo = (255, 255, 255, 130)
        tin_edge = (36, 98, 206)
        tin_dot = (255, 255, 255)
        tin_dot_ring = (30, 86, 196)
        text_rgba = (24, 58, 128, 230)
        bar_rgba = (218, 162, 56, 240)
    elif style == "day_highkey":
        # 高白淡蓝水彩底图：纯白清晰流线 + 淡冰蓝次线 + 优雅暖香槟金 + 清晰灰蓝垂标
        band_rgba_1 = (118, 160, 196, 68)
        band_rgba_2 = (86, 130, 168, 78)
        primary_line = (255, 255, 255, 245)
        secondary_line = (232, 244, 255, 185)
        highlight_line = (112, 152, 190, 145)
        gold_line = (204, 164, 86, 235)
        gold_soft = (196, 158, 86, 165)
        drop_rgba = (74, 108, 142, 195)
        peak_ring = (84, 120, 156, 225)
        peak_halo = (255, 255, 255, 150)
        tin_edge = (255, 255, 255)
        tin_dot = (86, 134, 176)
        tin_dot_ring = (255, 255, 255)
        text_rgba = (62, 92, 124, 220)
        bar_rgba = (204, 164, 86, 235)
    else:  # night_photo
        band_rgba_1 = (56, 128, 204, 58)
        band_rgba_2 = (34, 88, 154, 68)
        primary_line = (145, 220, 255, 215)    # 清晰冰青主线
        secondary_line = (186, 226, 255, 138)  # 银蓝次线
        highlight_line = (240, 248, 255, 195)
        gold_line = (245, 208, 118, 240)       # 暖星金主线
        gold_soft = (232, 192, 108, 165)
        drop_rgba = (186, 228, 255, 195)
        peak_ring = (224, 244, 255, 240)
        peak_halo = (56, 189, 248, 85)
        tin_edge = (145, 222, 255)
        tin_dot = (245, 208, 118)
        tin_dot_ring = (145, 222, 255)
        text_rgba = (232, 244, 255, 235)
        bar_rgba = (245, 208, 118, 240)

    n_pts = len(mid_relief)
    x_norm = np.linspace(0.0, 1.0, n_pts)
    xs = x_norm * W

    sky_src_x = np.linspace(0.0, 1.0, len(skyline_norm))
    sky_y = np.interp(x_norm, sky_src_x, skyline_norm)
    ridge_far = gaussian_filter1d(sky_y, sigma=2.4) * H

    # 结合真实亮度起伏生成贴合地形的三重景深山脊
    ridge_mid = (
        gaussian_filter1d(sky_y, sigma=6.5) * H
        + H * (0.095 + 0.045 * np.sin(x_norm * np.pi * 2.2 - 0.4))
        - mid_relief * H * 0.14
    )
    ridge_mid = np.clip(ridge_mid, ridge_far + H * 0.036, H * 0.88)

    ridge_near = (
        gaussian_filter1d(sky_y, sigma=11.0) * H
        + H * (0.22 - 0.068 * np.power(x_norm, 1.3))
        - near_relief * H * 0.16
    )
    ridge_near = np.clip(ridge_near, ridge_mid + H * 0.048, H * 0.94)

    # ===== 图层 1：清晰景深半透明冰蓝坡面带 =====
    band_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(band_layer)

    poly_mid = (
        [(float(x), float(y)) for x, y in zip(xs, ridge_mid)]
        + [(float(x), float(y)) for x, y in zip(xs[::-1], ridge_near[::-1])]
    )
    bdraw.polygon(poly_mid, fill=band_rgba_1)

    poly_near = (
        [(float(x), float(y)) for x, y in zip(xs, ridge_near)]
        + [(float(W), float(H)), (0.0, float(H))]
    )
    bdraw.polygon(poly_near, fill=band_rgba_2)
    canvas = Image.alpha_composite(canvas, band_layer)
    draw = ImageDraw.Draw(canvas)

    # ===== 图层 2：19 道严格三层主次分级的山脊流线（互不穿插、主次分明） =====
    # 一级主线（仅 3 条，最清晰）：1 条香槟金核心主线 + 2 条景深分界主线
    # 二级次线（10 条）：透明度约为一级主线的 55%，线宽更细
    # 三级辅助虚线（6 条）：极轻虚线呼吸感
    sub_line = (*secondary_line[:3], int(secondary_line[3] * 0.72))
    faint_line = (*secondary_line[:3], int(secondary_line[3] * 0.44))

    # 1) 远峰带（仅 3 道，严格落在 ridge_far 与 ridge_mid 之间，不越界交叉）
    for k, frac in enumerate((0.20, 0.52, 0.80)):
        ys = ridge_far + (ridge_mid - ridge_far) * frac
        if k == 1:
            draw_polyline_smooth(draw, xs, ys, sub_line, width=2, dashed=False)
        else:
            draw_polyline_smooth(draw, xs, ys, faint_line, width=2, dashed=(k == 2))

    # 2) 中景核心带（9 道，严格插值于 ridge_mid -> ridge_near，零交叉！）
    #    frac=0.0 为一级山脊主轮廓线；frac=0.22 为全图唯一的香槟金一级主线！
    mid_fracs = [0.0, 0.11, 0.22, 0.35, 0.48, 0.61, 0.74, 0.87]
    for k, frac in enumerate(mid_fracs):
        ys = ridge_mid + (ridge_near - ridge_mid) * frac
        if k == 0:
            # 一级主线 #1：中景分界主轮廓
            draw_polyline_smooth(draw, xs, ys, primary_line, width=4, dashed=False)
        elif k == 2:
            # 一级主线 #2：全图视觉焦点香槟金主线
            draw_polyline_smooth(draw, xs, ys, gold_line, width=4, dashed=False)
        elif k in (1, 4, 6):
            # 二级次线
            draw_polyline_smooth(draw, xs, ys, sub_line, width=2, dashed=False)
        elif k == 5:
            # 轻提亮辅助线
            draw_polyline_smooth(draw, xs, ys, (*highlight_line[:3], int(highlight_line[3] * 0.65)), width=2, dashed=False)
        else:
            # 三级微虚线
            draw_polyline_smooth(draw, xs, ys, faint_line, width=2, dashed=True)

    # 3) 近景底坡带（7 道，严格向下平滑延展，不回卷交叉）
    bottom_target = np.full_like(ridge_near, H * 1.04)
    near_fracs = [0.0, 0.16, 0.32, 0.49, 0.66, 0.83]
    for k, frac in enumerate(near_fracs):
        ys = ridge_near + (bottom_target - ridge_near) * frac
        if k == 0:
            # 一级主线 #3：近景分界主轮廓
            draw_polyline_smooth(draw, xs, ys, primary_line, width=4, dashed=False)
        elif k == 2:
            # 呼应型细香槟金次线（明显弱于一级主金线，形成主次呼应）
            draw_polyline_smooth(draw, xs, ys, (*gold_soft[:3], int(gold_soft[3] * 0.72)), width=2, dashed=False)
        elif k in (1, 4):
            draw_polyline_smooth(draw, xs, ys, sub_line, width=2, dashed=False)
        else:
            draw_polyline_smooth(draw, xs, ys, faint_line, width=2, dashed=True)

    # ===== 图层 3：真实主峰顶标 + 清晰高程垂线标尺 =====
    peaks_idx, _ = find_peaks(-ridge_far, distance=30, prominence=H * 0.016)
    if len(peaks_idx) > 0:
        top_peaks = sorted(peaks_idx, key=lambda idx: ridge_far[idx])[:4]
        for idx in top_peaks:
            px, py = float(xs[idx]), float(ridge_far[idx])
            draw_node_ring(draw, px, py, r=9.5, ring_color=peak_ring, core_color=gold_line, halo_color=peak_halo, width=3)
            draw.line([(px, py - 12), (px, py - 42)], fill=drop_rgba, width=2)
            draw_crosshair(draw, px, py - 44, arm=11, color=peak_ring, width=3)

    drop_fracs = [0.08, 0.23, 0.44, 0.57, 0.71, 0.86]
    baseline_y = H * 0.905
    draw_dashed_line(draw, (W * 0.035, baseline_y), (W * 0.36, baseline_y), drop_rgba, width=2, dash=10, gap=8)
    draw_dashed_line(draw, (W * 0.52, baseline_y), (W * 0.96, baseline_y), drop_rgba, width=2, dash=10, gap=8)

    for i, frac in enumerate(drop_fracs):
        idx = int(frac * (n_pts - 1))
        px = float(xs[idx])
        py = float(ridge_mid[idx] if i % 2 == 0 else ridge_near[idx])
        is_gold = i in (1, 3)
        ring_c = gold_line if is_gold else peak_ring
        draw_node_ring(draw, px, py, r=10.5 if is_gold else 8.5, ring_color=ring_c, core_color=tin_dot, halo_color=peak_halo, width=3)
        draw_dashed_line(draw, (px, py + 12), (px, baseline_y), drop_rgba, width=2, dash=10, gap=8)
        draw_crosshair(draw, px, baseline_y, arm=9, color=drop_rgba, width=2)

    # ===== 图层 4：疏密克制的右下角 Delaunay TIN 三角测绘网 =====
    rng = np.random.default_rng(20261218)
    tin_pts = []
    for gx in np.linspace(0.61, 0.995, 8):
        for gy in np.linspace(0.61, 0.995, 6):
            jx = gx + rng.uniform(-0.022, 0.022)
            jy = gy + rng.uniform(-0.022, 0.022)
            col_i = int(np.clip(jx * (n_pts - 1), 0, n_pts - 1))
            if jy * H > ridge_mid[col_i] + H * 0.02:
                tin_pts.append([jx * W, jy * H])

    if len(tin_pts) >= 4:
        pts_arr = np.array(tin_pts, dtype=np.float32)
        tri = Delaunay(pts_arr)
        drawn_edges: set[tuple[int, int]] = set()
        for simplex in tri.simplices:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                i1, i2 = int(simplex[a]), int(simplex[b])
                edge_key = (min(i1, i2), max(i1, i2))
                if edge_key in drawn_edges:
                    continue
                drawn_edges.add(edge_key)
                p1, p2 = pts_arr[i1], pts_arr[i2]
                if np.hypot(p2[0] - p1[0], p2[1] - p1[1]) > W * 0.13:
                    continue
                mx = (p1[0] + p2[0]) * 0.5 / W
                my = (p1[1] + p2[1]) * 0.5 / H
                fade = float(np.clip(((mx - 0.56) / 0.36) * ((my - 0.56) / 0.36) * 1.65, 0.0, 1.0))
                alpha = int(175 * fade)
                if alpha > 14:
                    draw.line([(float(p1[0]), float(p1[1])), (float(p2[0]), float(p2[1]))], fill=(*tin_edge, alpha), width=2)

        for px, py in pts_arr:
            fade = float(np.clip(((px / W - 0.56) / 0.36) * ((py / H - 0.56) / 0.36) * 1.7, 0.0, 1.0))
            a = int(235 * fade)
            if a > 30:
                draw_node_ring(draw, float(px), float(py), r=5.2, ring_color=(*tin_dot_ring, a), core_color=(*tin_dot, a), width=2)

    # ===== 图层 5：清晰微排版注记 =====
    font_label = load_font(25)
    lx, ly = int(W * 0.032), int(H * 0.675)
    draw.text((lx, ly), "RELATIVE", fill=text_rgba, font=font_label)
    draw.text((lx, ly + 31), "ELEVATION", fill=text_rgba, font=font_label)
    draw.line([(lx, ly + 68), (lx + 112, ly + 68)], fill=bar_rgba, width=4)

    rx, ry = int(W * 0.675), int(H * 0.848)
    draw.text((rx, ry), "CONTOUR STUDY", fill=text_rgba, font=font_label)
    draw.line([(rx, ry + 35), (rx + 108, ry + 35)], fill=bar_rgba, width=4)

    return canvas.resize((out_w, out_h), Image.Resampling.LANCZOS)


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    out_w, out_h = 1920, 1080

    day_base = Image.open(DAY_SRC).convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)
    night_base = Image.open(NIGHT_SRC).convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)

    sky_day = extract_skyline(day_base, "day")
    sky_night = extract_skyline(night_base, "night")
    mid_d, near_d = extract_terrain_relief(day_base)
    mid_n, near_n = extract_terrain_relief(night_base)

    # 1. 门户昼间 V2.5
    ov_day = render_v25_overlay(sky_day, mid_d, near_d, "day_photo", out_w, out_h)
    comp_day = Image.alpha_composite(day_base.convert("RGBA"), ov_day).convert("RGB")
    p1 = PREVIEW_DIR / "gis_v25_portal_day.jpg"
    comp_day.save(p1, "JPEG", quality=92)

    # 2. 工作台昼间高白水彩版 V2.5（图 1 呼应方案）
    highkey_base = make_highkey_watercolor_base(day_base, sky_day)
    ov_highkey = render_v25_overlay(sky_day, mid_d, near_d, "day_highkey", out_w, out_h)
    comp_highkey = Image.alpha_composite(highkey_base.convert("RGBA"), ov_highkey).convert("RGB")
    p2 = PREVIEW_DIR / "gis_v25_workspace_day.jpg"
    comp_highkey.save(p2, "JPEG", quality=92)

    # 3. 夜间版 V2.5
    ov_night = render_v25_overlay(sky_night, mid_n, near_n, "night_photo", out_w, out_h)
    comp_night = Image.alpha_composite(night_base.convert("RGBA"), ov_night).convert("RGB")
    p3 = PREVIEW_DIR / "gis_v25_portal_night.jpg"
    comp_night.save(p3, "JPEG", quality=92)

    # 同步保存独立透明 PNG 与高白底图备用
    highkey_base.save(PREVIEW_DIR / "alpine_workspace_day_v25.webp", "WEBP", quality=90)
    ov_day.save(PREVIEW_DIR / "gis_v25_overlay_day.png", "PNG", optimize=True)
    ov_highkey.save(PREVIEW_DIR / "gis_v25_overlay_highkey.png", "PNG", optimize=True)
    ov_night.save(PREVIEW_DIR / "gis_v25_overlay_night.png", "PNG", optimize=True)

    print("V2.5 previews generated:")
    for p in (p1, p2, p3):
        print(f"  - {p} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()

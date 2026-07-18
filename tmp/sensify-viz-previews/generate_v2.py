#!/usr/bin/env python3
"""Генерация 4 PNG-превью визуализаций Sensify (исправленная версия)."""
import math
import random
from PIL import Image, ImageDraw, ImageFont

# Палитра
BG = (8, 12, 28)
BG2 = (15, 20, 45)
TEXT = (240, 244, 255)
SUB = (170, 190, 230)
CYAN = (56, 227, 255)
MAGENTA = (255, 92, 200)
GREEN = (93, 255, 176)
AMBER = (255, 184, 74)
RED = (255, 94, 108)
DIM = (60, 90, 160)


def get_font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


F_TITLE = get_font(38, bold=True)
F_H = get_font(22, bold=True)
F_M = get_font(18)
F_S = get_font(15)
F_XS = get_font(13)


def header(W, H, title, subtitle):
    """Glassmorphism header band."""
    img = Image.new("RGBA", (W, H), BG)
    draw = ImageDraw.Draw(img, "RGBA")
    # Subtle ambient glows (TOP ONLY, not behind chart)
    for cx, cy, r, col, a in [
        (W * 0.06, H * 0.04, 140, MAGENTA, 20),
        (W * 0.94, H * 0.04, 140, CYAN, 18),
    ]:
        for rr in range(int(r), 0, -10):
            alpha = int(a * (1 - rr / r) ** 1.3)
            draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col + (alpha,))
    # Glass header bar
    draw.rounded_rectangle([24, 24, W - 24, 100], radius=18, fill=(255, 255, 255, 14), outline=(255, 255, 255, 35), width=1)
    # Title + subtitle
    draw.text((48, 40), title, font=F_TITLE, fill=TEXT)
    draw.text((50, 86), subtitle, font=F_S, fill=SUB)
    return img, draw


def footer_scale(draw, x, y, w, h, lo, hi, colors, title):
    draw.text((x, y - 22), title, font=F_S, fill=SUB)
    # gradient
    n = len(colors)
    for i, c in enumerate(colors):
        x0 = x + int(w * i / n)
        x1 = x + int(w * (i + 1) / n)
        draw.rectangle([x0, y, x1, y + h], fill=c)
    # ticks
    for i, t in enumerate([str(lo), str(lo + (hi - lo) // 3), str(lo + 2 * (hi - lo) // 3), str(hi)]):
        tx = x + int(w * i / 3) - 8
        draw.text((tx, y + h + 6), t, font=F_XS, fill=SUB)


# =========================================================
# A) HEATMAP (corrected — proper polar geometry)
# =========================================================
def make_heatmap():
    W, H = 720, 720
    img, draw = header(W, H, "A · HEATMAP", "Вид сверху на комнату · 9 зон × 0.75m")

    # Plot area
    cx, cy = W // 2, 400
    R = 230  # outer = 6.75m
    gates_per_ring = 3
    rings = 3  # 0-2.25, 2.25-4.5, 4.5-6.75
    zone_w = R / rings

    # Faint background plate
    draw.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], fill=(20, 30, 60, 120), outline=(80, 120, 200, 90), width=1)

    # Rings
    for i in range(1, rings + 1):
        r = int(zone_w * i)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(80, 120, 200, 100), width=1)
        # range label
        rng = i * 2.25
        draw.text((cx + 6, cy - r - 18), f"{rng:.2f}m", font=F_XS, fill=SUB)

    # Radial dividers (3 sectors of 120°)
    for ang in [0, 120, 240]:
        rad = math.radians(ang - 90)  # 0 = top
        x = cx + R * math.cos(rad)
        y = cy + R * math.sin(rad)
        draw.line([(cx, cy), (x, y)], fill=(80, 120, 200, 100), width=1)

    # 9 zones data (ring, sector): target at (ring=1, sector=1) = 2.5m, energy 78
    energies = {
        (0, 0): 6, (0, 1): 4, (0, 2): 8,
        (1, 0): 22, (1, 1): 78, (1, 2): 18,   # 78 = person
        (2, 0): 5, (2, 1): 11, (2, 2): 7,
    }
    target = (1, 1)

    def energy_color(e):
        if e < 15: return (40, 80, 180, 100)   # blue quiet
        if e < 35: return (93, 255, 176, 160)  # green
        if e < 60: return (255, 184, 74, 200)  # amber
        return (255, 94, 108, 230)             # red

    # Draw zones (back-to-front for proper z-order)
    for i in range(rings):  # 0 = inner
        for j in range(gates_per_ring):
            r_in = zone_w * i
            r_out = zone_w * (i + 1)
            a_lo = (j * 120 - 60) - 90  # sector 0 = top
            a_hi = ((j + 1) * 120 - 60) - 90
            e = energies[(i, j)]
            col = energy_color(e)

            # Draw as filled pie slice
            pts = [(cx, cy)]
            steps = 14
            for k in range(steps + 1):
                a = math.radians(a_lo + (a_hi - a_lo) * k / steps)
                pts.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
            for k in range(steps + 1):
                a = math.radians(a_hi - (a_hi - a_lo) * k / steps)
                pts.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
            draw.polygon(pts, fill=col, outline=(255, 255, 255, 50))

            # Energy number
            a_mid = math.radians((a_lo + a_hi) / 2)
            r_mid = (r_in + r_out) / 2
            tx = cx + r_mid * math.cos(a_mid)
            ty = cy + r_mid * math.sin(a_mid)
            tcol = (255, 255, 255) if e > 30 else (220, 230, 255)
            bbox = draw.textbbox((0, 0), str(e), font=F_H)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((tx - tw / 2, ty - th / 2 - 2), str(e), font=F_H, fill=tcol)

    # Person marker (INSIDE chart, not cropped) — angle 30° upper-right
    i, j = target
    a_mid = math.radians(((j * 120 - 60) + ((j + 1) * 120 - 60)) / 2 - 90)
    r_mid = (zone_w * i + zone_w * (i + 1)) / 2
    px = cx + r_mid * math.cos(a_mid)
    py = cy + r_mid * math.sin(a_mid)
    # arrow pointing INTO the target zone
    draw.line([(px - 50, py - 30), (px - 6, py - 6)], fill=RED, width=2)
    # label LEFT of arrow tip — fits within canvas
    draw.text((px - 175, py - 36), "человек: 78", font=F_S, fill=RED)

    # Radar center marker (small, below chart)
    draw.ellipse([cx - 5, cy + R + 16, cx + 5, cy + R + 26], fill=CYAN)
    draw.text((cx + 10, cy + R + 12), "радар (центр)", font=F_XS, fill=CYAN)

    # Legend
    footer_scale(draw, 80, H - 70, W - 160, 18, 0, 100,
                 [(40, 80, 180), (93, 255, 176), (255, 184, 74), (255, 94, 108)],
                 "Энергия (0-100)")

    img.convert("RGB").save("/home/oleg/.openclaw/workspace/tmp/sensify-viz-previews/a_heatmap.png", "PNG")
    print("OK a_heatmap.png (corrected)")


# =========================================================
# B) BREATHING WAVE
# =========================================================
def make_breathing():
    W, H = 720, 480
    img, draw = header(W, H, "B · BREATHING WAVE", "Синусоида дыхания · 16 уд/мин · live")

    px, py, pw, ph = 70, 160, W - 140, 260
    # Plot bg
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=10, fill=(20, 30, 60, 100), outline=(80, 120, 200, 90), width=1)
    cy = py + ph // 2

    # Grid lines
    for f in [-50, -25, 0, 25, 50]:
        y = cy - int(f * ph / 120)
        col = (120, 160, 255, 130) if f == 0 else (60, 90, 160, 70)
        draw.line([(px + 10, y), (px + pw - 10, y)], fill=col, width=1)
        draw.text((px - 50, y - 8), f"{f:+d}", font=F_XS, fill=SUB)

    # BPM badge
    draw.rounded_rectangle([px + 20, py + 14, px + 200, py + 56], radius=10, fill=GREEN + (40,), outline=GREEN, width=1)
    draw.text((px + 32, py + 18), "16 уд/мин", font=F_H, fill=GREEN)
    draw.text((px + 32, py + 36), "breathing rate", font=F_XS, fill=SUB)

    # Sin wave 16 BPM, 30 sec window
    bpm = 16
    pts = []
    for x in range(20, pw - 20):
        t = x / pw * 30
        omega = 2 * math.pi * bpm / 60
        v = 48 * math.sin(omega * t) + 6 * math.sin(omega * t * 0.27) + 2.5 * random.gauss(0, 1)
        y = cy - int(v * ph / 120)
        pts.append((px + x, y))
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=CYAN + (220,), width=2)

    # X axis
    for sec in range(0, 31, 5):
        x = px + 20 + int((pw - 40) * sec / 30)
        draw.line([(x, py + ph), (x, py + ph + 6)], fill=SUB, width=1)
        draw.text((x - 10, py + ph + 10), f"{sec}s", font=F_XS, fill=SUB)

    # Caption
    draw.text((70, H - 50), "1 точка = 200мс · обновление 5×/сек · real-time", font=F_S, fill=SUB)

    img.convert("RGB").save("/home/oleg/.openclaw/workspace/tmp/sensify-viz-previews/b_breathing.png", "PNG")
    print("OK b_breathing.png")


# =========================================================
# C) OCCUPANCY 24h
# =========================================================
def make_timeline():
    W, H = 720, 480
    img, draw = header(W, H, "C · OCCUPANCY 24h", "Полоса 1440 минут · цвет = интенсивность")

    px, py, pw, ph = 70, 170, W - 140, 220
    # Plot bg
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=10, fill=(20, 30, 60, 100), outline=(80, 120, 200, 90), width=1)

    minutes = 1440
    rooms = {"Спальня": 60, "Кухня": 110, "Гостиная": 160}  # y offsets

    def base_for(h, room):
        if room == "Спальня":
            if 0 <= h < 7: return 75
            if 7 <= h < 9: return 35
            if 9 <= h < 22: return 5
            if 22 <= h: return 70
        if room == "Кухня":
            if 6 <= h < 8: return 60
            if 12 <= h < 14: return 70
            if 18 <= h < 21: return 55
            return 4
        # Гостиная
        if 9 <= h < 18: return 8
        if 18 <= h < 24: return 65
        if 0 <= h < 2: return 30
        return 5

    def energy_color(e):
        if e < 15: return (35, 55, 110)
        if e < 35: return (56, 200, 255)
        if e < 60: return (255, 184, 74)
        return (255, 94, 108)

    random.seed(7)
    for room, y_off in rooms.items():
        for m in range(minutes):
            h = m / 60
            base = base_for(h, room)
            e = max(0, base + random.randint(-10, 12))
            col = energy_color(e)
            x = px + 10 + int((pw - 20) * m / minutes)
            draw.line([(x, py + y_off), (x, py + y_off + 50)], fill=col, width=1)
        # Room label
        draw.text((px - 65, py + y_off + 16), room, font=F_XS, fill=SUB)

    # X axis hours
    for hh in range(0, 25, 3):
        x = px + 10 + int((pw - 20) * hh * 60 / minutes)
        draw.line([(x, py + ph), (x, py + ph + 6)], fill=SUB, width=1)
        draw.text((x - 12, py + ph + 10), f"{hh:02d}:00", font=F_XS, fill=SUB)

    # Legend
    footer_scale(draw, 80, H - 60, W - 160, 16, 0, 100,
                 [(35, 55, 110), (56, 200, 255), (255, 184, 74), (255, 94, 108)],
                 "")

    img.convert("RGB").save("/home/oleg/.openclaw/workspace/tmp/sensify-viz-previews/c_timeline.png", "PNG")
    print("OK c_timeline.png")


# =========================================================
# D) 3D ISOMETRIC ROOM
# =========================================================
def make_3d():
    W, H = 720, 720
    img, draw = header(W, H, "D · 3D КОМНАТА", "Изометрия · высота = энергия зоны")

    # iso grid 3x3
    cell = 60
    dx, dy = cell * 0.866, cell * 0.5

    # Real energy data: 1 person at center-back, moderate on right
    energies = [
        [6, 12, 5],   # back row
        [22, 78, 14], # mid (target center)
        [8, 16, 4],   # front
    ]

    cx, cy = W // 2, 380

    def iso_xy(row, col):
        x = cx + (col - 1) * cell * 0.866 - (row - 1) * cell * 0.866
        y = cy + (col - 1) * cell * 0.5 + (row - 1) * cell * 0.5
        return x, y

    def col_for(e):
        if e > 60: return (255, 94, 108, 230), (200, 50, 70, 200), (140, 30, 50, 200)
        if e > 30: return (255, 184, 74, 200), (200, 140, 50, 180), (140, 90, 30, 180)
        if e > 15: return (56, 227, 255, 180), (40, 160, 200, 160), (30, 100, 140, 160)
        return (60, 90, 160, 130), (40, 60, 110, 110), (25, 40, 80, 110)

    # Draw back-to-front
    for row in range(2, -1, -1):
        for col in range(2, -1, -1):
            x, y = iso_xy(row, col)
            e = energies[row][col]
            h = e * 3
            ct, cr, cl = col_for(e)
            # left face
            draw.polygon([
                (x, y - h + cell),
                (x - cell * 0.866, y - h + cell * 0.5),
                (x - cell * 0.866, y + cell * 0.5),
                (x, y + cell),
            ], fill=cl, outline=(0, 0, 0, 100))
            # right face
            draw.polygon([
                (x, y - h + cell),
                (x + cell * 0.866, y - h + cell * 0.5),
                (x + cell * 0.866, y + cell * 0.5),
                (x, y + cell),
            ], fill=cr, outline=(0, 0, 0, 100))
            # top
            draw.polygon([
                (x, y - h),
                (x + cell * 0.866, y - h + cell * 0.5),
                (x, y - h + cell),
                (x - cell * 0.866, y - h + cell * 0.5),
            ], fill=ct, outline=(0, 0, 0, 100))
            # energy label
            draw.text((x - 10, y - h - 22), str(e), font=F_S, fill=TEXT)

    # Radar at front center
    rx, ry = iso_xy(2, 1)
    draw.ellipse([rx - 8, ry + 18, rx + 8, ry + 34], fill=CYAN)
    draw.text((rx - 25, ry + 38), "RADAR", font=F_XS, fill=CYAN)

    # Person marker
    px, py = iso_xy(1, 1)
    draw.text((px + 8, py - 240), "← человек", font=F_M, fill=RED)

    # Floor grid
    pts_outline = []
    for col in range(4):
        x, y = iso_xy(0, col)
        pts_outline.append((x, y))
    for row in range(1, 4):
        x, y = iso_xy(row, 2)
        pts_outline.append((x, y))
    for col in range(2, -1, -1):
        x, y = iso_xy(2, col)
        pts_outline.append((x, y))
    for row in range(1, -1, -1):
        x, y = iso_xy(row, 0)
        pts_outline.append((x, y))
    for i in range(len(pts_outline) - 1):
        draw.line([pts_outline[i], pts_outline[i + 1]], fill=(80, 120, 200, 150), width=2)
    draw.line([pts_outline[-1], pts_outline[0]], fill=(80, 120, 200, 150), width=2)

    # Direction labels
    draw.text((W // 2 - 30, H - 90), "Back ↑", font=F_S, fill=SUB)
    draw.text((W // 2 - 30, H - 65), "Front ↓", font=F_S, fill=SUB)
    draw.text((30, H // 2), "← Left", font=F_S, fill=SUB)
    draw.text((W - 80, H // 2), "Right →", font=F_S, fill=SUB)

    img.convert("RGB").save("/home/oleg/.openclaw/workspace/tmp/sensify-viz-previews/d_3d_room.png", "PNG")
    print("OK d_3d_room.png")


if __name__ == "__main__":
    random.seed(42)
    make_heatmap()
    make_breathing()
    make_timeline()
    make_3d()
    print("All 4 done.")

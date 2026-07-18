#!/usr/bin/env python3
"""Генерация 4 PNG-превью визуализаций Sensify для Олега."""
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Glassmorphism-палитра
BG = (5, 9, 20)
GLASS = (20, 28, 56, 110)
BORDER = (120, 160, 255, 50)
TEXT = (240, 244, 255)
SUB = (160, 180, 220)
CYAN = (56, 227, 255)
MAGENTA = (255, 92, 200)
GREEN = (93, 255, 176)
AMBER = (255, 184, 74)
RED = (255, 94, 108)

# Попробуем достать шрифт
def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
    ]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()

F_BIG = get_font(32)
F_MID = get_font(20)
F_SMALL = get_font(16)
F_TINY = get_font(13)


def glass_bg(size, title, subtitle):
    """Создаёт glassmorphism-фон с заголовком."""
    img = Image.new("RGBA", size, BG)
    draw = ImageDraw.Draw(img, "RGBA")
    # Тонкие градиентные круги
    for cx, cy, r, col, a in [
        (size[0] * 0.2, size[1] * 0.15, 280, MAGENTA, 35),
        (size[0] * 0.85, size[1] * 0.85, 320, CYAN, 30),
        (size[0] * 0.6, size[1] * 0.5, 200, GREEN, 18),
    ]:
        for rr in range(int(r), 0, -8):
            alpha = int(a * (1 - rr / r))
            draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col + (alpha,))
    # Заголовок
    draw.text((30, 25), title, font=F_BIG, fill=TEXT)
    draw.text((30, 70), subtitle, font=F_SMALL, fill=SUB)
    return img


def add_legend_bar(draw, x, y, w, h, labels, colors):
    """Горизонтальная цветовая шкала."""
    for i, (lo, hi, col) in enumerate(zip(labels[:-1], labels[1:], colors)):
        x0 = x + int(w * lo / labels[-1])
        x1 = x + int(w * hi / labels[-1])
        draw.rectangle([x0, y, x1, y + h], fill=col)
    for i, lab in enumerate(["0", "25", "50", "75", "100"]):
        tx = x + int(w * i / 4) - 10
        draw.text((tx, y + h + 8), lab, font=F_TINY, fill=SUB)


# =========================================================
# A) HEATMAP — вид сверху, 9 зон по 0.75m
# =========================================================
def make_heatmap():
    W, H = 720, 720
    img = glass_bg((W, H), "A · HEATMAP", "Вид сверху · 9 зон × 0.75m")
    draw = ImageDraw.Draw(img, "RGBA")

    cx, cy = W // 2, H // 2 + 30
    R = 280
    # Кольца 1.5m / 3m / 4.5m / 6m / 6.75m
    for r, label in zip([R // 4, R // 2, R * 3 // 4, R, int(R * 6.75 / 6.75)], ["1.5m", "3m", "4.5m", "6m", "6.75m"]):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(80, 120, 200, 90), width=1)
        draw.text((cx + 5, cy - r - 4), label, font=F_TINY, fill=SUB)

    # Угловые оси
    for ang in range(0, 360, 30):
        rad = math.radians(ang)
        x = cx + R * math.cos(rad)
        y = cy + R * math.sin(rad)
        draw.line([(cx, cy), (x, y)], fill=(80, 120, 200, 50), width=1)

    # 9 зон, человек на 2.5m под углом 30°
    zone_radius = R / 4  # 0-1.5m, 1.5-3m, 3-4.5m
    target_gate = 1  # 2.5m
    target_angle = math.radians(30)
    for i in range(3):  # кольцо (зона 0-2)
        for j in range(3):  # сектор (зона 0-2)
            r_inner = zone_radius * i
            r_outer = zone_radius * (i + 1)
            a_lo = j * 120 - 60
            a_hi = (j + 1) * 120 - 60
            # Конвертация в координаты через бикубическую
            # energy 0..100
            if i == 1 and j == 0:
                energy = 75  # цель
                col = (255, 92, 100, 220)  # красный
            elif i == 1 and j == 1:
                energy = 35
                col = (255, 184, 74, 160)  # янтарь
            elif i == 0 and j == 1:
                energy = 20
                col = (93, 255, 176, 110)  # зелёный
            else:
                energy = 4 + random.randint(0, 8)
                col = (56, 100, 200, 80)  # синий

            # 4 точки углов сектора
            pts = []
            for rr in [r_inner, r_outer]:
                for aa in [a_lo, a_hi]:
                    rad = math.radians(aa)
                    pts.append((cx + rr * math.cos(rad), cy + rr * math.sin(rad)))
            draw.polygon(pts, fill=col)
            # Подпись энергии
            r_mid = (r_inner + r_outer) / 2
            a_mid = math.radians((a_lo + a_hi) / 2)
            tx = cx + r_mid * math.cos(a_mid) - 12
            ty = cy + r_mid * math.sin(a_mid) - 8
            draw.text((tx, ty), str(energy), font=F_SMALL, fill=TEXT)

    # Метка "человек"
    rad = math.radians(30)
    px = cx + (zone_radius * 1.5) * math.cos(rad)
    py = cy + (zone_radius * 1.5) * math.sin(rad)
    draw.text((px + 15, py - 20), "← человек", font=F_SMALL, fill=RED)
    draw.ellipse([px - 12, py - 12, px + 12, py + 12], outline=RED, width=3)

    # Легенда
    add_legend_bar(draw, 60, H - 70, W - 120, 18, [0, 25, 50, 75, 100],
                   [(56, 100, 200), (93, 255, 176), (255, 184, 74), (255, 92, 100), (255, 30, 60)])
    draw.text((30, H - 50), "Энергия (0-100)", font=F_TINY, fill=SUB)
    draw.text((W - 110, H - 50), "Дальше от радара →", font=F_TINY, fill=SUB)

    img.convert("RGB").save("/home/oleg/.openclaw/workspace/tmp/sensify-viz-previews/a_heatmap.png", "PNG")
    print("OK a_heatmap.png")


# =========================================================
# B) BREATHING WAVE — реальная синусоида 16 BPM
# =========================================================
def make_breathing():
    W, H = 720, 480
    img = glass_bg((W, H), "B · BREATHING WAVE", "Реальная синусоида · 16 уд/мин")
    draw = ImageDraw.Draw(img, "RGBA")

    # Plot area
    px, py = 60, 130
    pw, ph = W - 120, H - py - 100
    draw.rectangle([px, py, px + pw, py + ph], outline=(80, 120, 200, 80), width=1)

    # Centerline
    cy = py + ph // 2
    draw.line([(px, cy), (px + pw, cy)], fill=(120, 160, 255, 100), width=1)

    # Sin wave 16 BPM за 30 сек = 8 циклов
    pts = []
    for x in range(pw):
        t = x / pw * 30  # 30 секунд
        bpm = 16
        omega = 2 * math.pi * bpm / 60
        # + шум + slow drift
        v = 50 * math.sin(omega * t) + 8 * math.sin(omega * t * 0.3) + 3 * random.gauss(0, 1)
        y = cy - v
        pts.append((px + x, y))

    # Glow line
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=CYAN + (200,), width=2)

    # BPM label
    draw.text((px + 20, py + 20), "16 уд/мин", font=F_BIG, fill=GREEN)
    draw.text((px + 20, py + 60), "Дыхательный ритм", font=F_SMALL, fill=SUB)

    # X axis time
    for sec in range(0, 31, 5):
        x = px + int(pw * sec / 30)
        draw.line([(x, py + ph), (x, py + ph + 6)], fill=SUB + (200,), width=1)
        draw.text((x - 8, py + ph + 12), f"{sec}s", font=F_TINY, fill=SUB)

    # Y axis amplitude
    for amp, lab in [(50, "+50"), (25, "+25"), (0, "0"), (-25, "-25"), (-50, "-50")]:
        y = cy - int(amp * ph / 100)
        draw.line([(px - 6, y), (px, y)], fill=SUB + (200,), width=1)
        draw.text((px - 50, y - 8), lab, font=F_TINY, fill=SUB)

    # Caption
    draw.text((60, H - 60), "График обновляется 5×/сек · 1 точка = 200мс", font=F_TINY, fill=SUB)

    img.convert("RGB").save("/home/oleg/.openclaw/workspace/tmp/sensify-viz-previews/b_breathing.png", "PNG")
    print("OK b_breathing.png")


# =========================================================
# C) OCCUPANCY TIMELINE 24h
# =========================================================
def make_timeline():
    W, H = 720, 480
    img = glass_bg((W, H), "C · OCCUPANCY 24h", "Горизонтальная полоса · 1px = 1 мин")
    draw = ImageDraw.Draw(img, "RGBA")

    # Plot
    px, py = 60, 140
    pw, ph = W - 120, 200
    draw.rectangle([px, py, px + pw, py + ph], outline=(80, 120, 200, 80), width=1)

    # 1440 минут (24h)
    # Имитация: ночью спит (presence), утром уходит, днём работает (2 импульса), вечером дома
    minutes = 1440
    for m in range(minutes):
        h = m / 60
        # Базовая занятость
        if 0 <= h < 7:
            base = 70 + random.randint(-10, 10)  # спит
        elif 7 <= h < 9:
            base = 40 + random.randint(-20, 20)  # собирается
        elif 9 <= h < 12:
            base = 5 + random.randint(-3, 5)  # ушёл на работу
        elif 12 <= h < 14:
            base = 35 + random.randint(-10, 10)  # обед дома?
        elif 14 <= h < 18:
            base = 8 + random.randint(-5, 8)
        elif 18 <= h < 23:
            base = 55 + random.randint(-15, 15)  # вечер дома
        else:
            base = 70 + random.randint(-10, 5)

        # Color
        if base < 15:
            col = (40, 60, 120)  # синий тишина
        elif base < 35:
            col = (56, 200, 255)  # голубой
        elif base < 60:
            col = (255, 184, 74)  # янтарь
        else:
            col = (255, 94, 108)  # красный

        x = px + int(pw * m / minutes)
        draw.line([(x, py), (x, py + ph)], fill=col, width=1)

    # X axis hours
    for hh in range(0, 25, 3):
        x = px + int(pw * hh * 60 / minutes)
        draw.line([(x, py + ph), (x, py + ph + 6)], fill=SUB + (200,), width=1)
        draw.text((x - 8, py + ph + 12), f"{hh:02d}:00", font=F_TINY, fill=SUB)

    # Y axis: rooms (3 трека)
    for room, name in enumerate(["Спальня", "Кухня", "Гостиная"]):
        y = py + 40 + room * 50
        draw.text((px - 55, y - 8), name, font=F_TINY, fill=SUB)

    # Legend
    add_legend_bar(draw, 60, H - 80, W - 120, 16, [0, 25, 50, 75, 100],
                   [(40, 60, 120), (56, 200, 255), (255, 184, 74), (255, 94, 108), (180, 30, 60)])
    draw.text((30, H - 50), "Пусто", font=F_TINY, fill=SUB)
    draw.text((W // 2 - 30, H - 50), "Присутствие", font=F_TINY, fill=SUB)
    draw.text((W - 90, H - 50), "Активность", font=F_TINY, fill=SUB)

    img.convert("RGB").save("/home/oleg/.openclaw/workspace/tmp/sensify-viz-previews/c_timeline.png", "PNG")
    print("OK c_timeline.png")


# =========================================================
# D) 3D ISOMETRIC ROOM
# =========================================================
def make_3d():
    W, H = 720, 720
    img = glass_bg((W, H), "D · 3D КОМНАТА", "Изометрия · высота = энергия зоны")
    draw = ImageDraw.Draw(img, "RGBA")

    # Изометрическая сетка 3x3
    cx, cy = W // 2, H // 2 + 30
    cell = 80
    dx, dy = cell * 0.866, cell * 0.5  # iso projection

    energies = [
        [8, 12, 5],   # back row
        [25, 78, 15], # middle row (target in center)
        [10, 18, 6],  # front row
    ]

    # Floor grid
    for i in range(4):
        # горизонтали
        x0 = cx - 1.5 * cell * 0.866 + i * cell * 0.866
        y0 = cy - 1.5 * cell * 0.5 + i * cell * 0.5
        x1 = cx - 1.5 * cell * 0.866 + i * cell * 0.866
        y1 = cy + 1.5 * cell * 0.5 - i * cell * 0.5
        # use polygon via 4 corners
        pass

    # 9 колонн
    for row in range(3):
        for col in range(3):
            x = cx + (col - 1) * cell * 0.866 - (row - 1) * cell * 0.866
            y = cy + (col - 1) * cell * 0.5 + (row - 1) * cell * 0.5
            h = energies[row][col] * 3  # max ~300px
            # Top face
            top = [
                (x, y - h),
                (x + cell * 0.866, y - h + cell * 0.5),
                (x, y - h + cell),
                (x - cell * 0.866, y - h + cell * 0.5),
            ]
            # Right face
            right = [
                (x, y - h + cell),
                (x + cell * 0.866, y - h + cell * 0.5),
                (x + cell * 0.866, y + cell * 0.5),
                (x, y + cell),
            ]
            # Left face
            left = [
                (x, y - h + cell),
                (x - cell * 0.866, y - h + cell * 0.5),
                (x - cell * 0.866, y + cell * 0.5),
                (x, y + cell),
            ]

            if energies[row][col] > 60:
                col_top, col_side, col_left = (255, 94, 108, 230), (200, 50, 70, 200), (140, 30, 50, 200)
            elif energies[row][col] > 30:
                col_top, col_side, col_left = (255, 184, 74, 200), (200, 140, 50, 180), (140, 90, 30, 180)
            elif energies[row][col] > 15:
                col_top, col_side, col_left = (56, 227, 255, 180), (40, 160, 200, 160), (30, 100, 140, 160)
            else:
                col_top, col_side, col_left = (60, 90, 160, 130), (40, 60, 110, 110), (25, 40, 80, 110)

            draw.polygon(left, fill=col_left)
            draw.polygon(right, fill=col_side)
            draw.polygon(top, fill=col_top)
            # Энергия
            draw.text((x - 10, y - h - 18), str(energies[row][col]), font=F_TINY, fill=TEXT)

    # Метка радара
    rx, ry = cx, cy + 1.5 * cell
    draw.ellipse([rx - 10, ry - 10, rx + 10, ry + 10], fill=CYAN)
    draw.text((rx - 30, ry + 14), "RADAR", font=F_TINY, fill=CYAN)

    # Caption
    draw.text((30, H - 60), "Back → Front · Left ← Right", font=F_TINY, fill=SUB)
    draw.text((W - 200, H - 60), "Красный = человек", font=F_TINY, fill=RED)

    img.convert("RGB").save("/home/oleg/.openclaw/workspace/tmp/sensify-viz-previews/d_3d_room.png", "PNG")
    print("OK d_3d_room.png")


if __name__ == "__main__":
    random.seed(42)
    make_heatmap()
    make_breathing()
    make_timeline()
    make_3d()
    print("Done.")

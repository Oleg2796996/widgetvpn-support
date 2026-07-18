#!/usr/bin/env python3
"""Generate CatTrack App Icon: black cat silhouette on yellow background."""

from PIL import Image, ImageDraw
import math

SIZE = 1024
BG_COLOR = (255, 215, 0)  # Golden yellow
CAT_COLOR = (20, 20, 20)  # Near black

def draw_cat_silhouette(size=1024):
    img = Image.new("RGBA", (size, size), (255, 215, 0, 255))
    draw = ImageDraw.Draw(img)

    cx, cy = size // 2, size // 2 + size * 0.05
    s = size * 0.38  # cat body scale

    # Body (ellipse)
    body_left = cx - s * 0.52
    body_right = cx + s * 0.52
    body_top = cy - s * 0.22
    body_bottom = cy + s * 0.5
    draw.ellipse([body_left, body_top, body_right, body_bottom], fill=CAT_COLOR)

    # Head (circle, partly overlapping body)
    head_r = s * 0.38
    head_cx = cx
    head_cy = cy - s * 0.3
    draw.ellipse([head_cx - head_r, head_cy - head_r,
                  head_cx + head_r, head_cy + head_r], fill=CAT_COLOR)

    # Left ear (triangle)
    ear_pts = [
        (head_cx - head_r * 0.15, head_cy - head_r * 0.6),
        (head_cx - head_r * 0.72, head_cy - head_r * 1.25),
        (head_cx - head_r * 0.35, head_cy - head_r * 0.85),
    ]
    draw.polygon(ear_pts, fill=CAT_COLOR)

    # Right ear (triangle)
    ear_pts_r = [
        (head_cx + head_r * 0.15, head_cy - head_r * 0.6),
        (head_cx + head_r * 0.72, head_cy - head_r * 1.25),
        (head_cx + head_r * 0.35, head_cy - head_r * 0.85),
    ]
    draw.polygon(ear_pts_r, fill=CAT_COLOR)

    # Inner left ear (slightly lighter for depth)
    ear_inner_pts = [
        (head_cx - head_r * 0.28, head_cy - head_r * 0.68),
        (head_cx - head_r * 0.58, head_cy - head_r * 1.08),
        (head_cx - head_r * 0.35, head_cy - head_r * 0.85),
    ]
    draw.polygon(ear_inner_pts, fill=(60, 60, 60))

    # Inner right ear
    ear_inner_pts_r = [
        (head_cx + head_r * 0.28, head_cy - head_r * 0.68),
        (head_cx + head_r * 0.58, head_cy - head_r * 1.08),
        (head_cx + head_r * 0.35, head_cy - head_r * 0.85),
    ]
    draw.polygon(ear_inner_pts_r, fill=(60, 60, 60))

    # Eyes (yellow/green for contrast)
    eye_r = s * 0.09
    eye_y = head_cy - s * 0.02
    eye_yellow = (255, 230, 50)
    draw.ellipse([head_cx - head_r * 0.42 - eye_r, eye_y - eye_r,
                  head_cx - head_r * 0.42 + eye_r, eye_y + eye_r], fill=eye_yellow)
    draw.ellipse([head_cx + head_r * 0.42 - eye_r, eye_y - eye_r,
                  head_cx + head_r * 0.42 + eye_r, eye_y + eye_r], fill=eye_yellow)
    # Pupils
    pupil_r = eye_r * 0.5
    draw.ellipse([head_cx - head_r * 0.42 - pupil_r, eye_y - pupil_r,
                  head_cx - head_r * 0.42 + pupil_r, eye_y + pupil_r], fill=(0, 0, 0))
    draw.ellipse([head_cx + head_r * 0.42 - pupil_r, eye_y - pupil_r,
                  head_cx + head_r * 0.42 + pupil_r, eye_y + pupil_r], fill=(0, 0, 0))

    # Nose (small triangle)
    nose_y = head_cy + s * 0.12
    nose_pts = [
        (head_cx, nose_y - s * 0.05),
        (head_cx - s * 0.06, nose_y + s * 0.04),
        (head_cx + s * 0.06, nose_y + s * 0.04),
    ]
    draw.polygon(nose_pts, fill=(80, 50, 50))

    # Mouth (two curves)
    mouth_y = head_cy + s * 0.2
    draw.arc([head_cx - s * 0.15, mouth_y - s * 0.08,
             head_cx, mouth_y + s * 0.05], start=0, end=180, fill=(60, 40, 40), width=max(2, int(s * 0.025)))
    draw.arc([head_cx, mouth_y - s * 0.08,
             head_cx + s * 0.15, mouth_y + s * 0.05], start=0, end=180, fill=(60, 40, 40), width=max(2, int(s * 0.025)))

    # Tail (bezier-like curve using thick line)
    tail_start = (body_right - s * 0.1, body_top + s * 0.15)
    tail_curve_1 = (body_right + s * 0.35, body_top - s * 0.15)
    tail_curve_2 = (body_right + s * 0.25, cy - s * 0.4)
    tail_end = (body_right + s * 0.05, cy - s * 0.5)

    # Approximate tail with thick path
    tail_path = [
        (tail_start[0], tail_start[1]),
        (tail_curve_1[0], tail_curve_1[1]),
        (tail_curve_2[0], tail_curve_2[1]),
        (tail_end[0], tail_end[1]),
    ]
    for i in range(len(tail_path) - 1):
        draw.line([tail_path[i], tail_path[i+1]], fill=CAT_COLOR, width=max(8, int(s * 0.12)))

    return img

# Create 1024x1024 for App Store
icon = draw_cat_silhouette(1024)
icon.save("/home/oleg/.openclaw/workspace/CatTrack/AppIcon.png")
print("Saved: AppIcon.png (1024x1024)")

# Create various sizes for device
sizes = [20, 29, 40, 58, 60, 76, 80, 87, 120, 128, 152, 167, 180, 256, 512]
for s in sizes:
    img = draw_cat_silhouette(s)
    out_name = f"/home/oleg/.openclaw/workspace/CatTrack/AppIcon-{s}.png"
    img.save(out_name)
    print(f"Saved: AppIcon-{s}.png")

print("Done!")
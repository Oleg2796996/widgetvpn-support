import imageio.v3 as iio
from PIL import Image, ImageDraw
from pathlib import Path
import numpy as np
video = Path('/home/oleg/.openclaw/media/inbound/file_76---72c30420-4f0b-4b30-b11e-5415be71d351.mp4')
frames = []
meta = iio.immeta(video)
print('meta', meta)
# sample 4 frames evenly if possible
try:
    n = iio.imiter(video)
    # can't count easily; read sequentially and select some frames
    all_frames = []
    for idx, frame in enumerate(iio.imiter(video)):
        all_frames.append(frame)
        if idx > 300:
            break
    print('frames_read', len(all_frames))
    if not all_frames:
        raise SystemExit('no frames')
    picks = [0, len(all_frames)//3, 2*len(all_frames)//3, len(all_frames)-1]
    thumbs = []
    for p in picks:
        arr = all_frames[p]
        img = Image.fromarray(arr)
        img.thumbnail((320, 240))
        canvas = Image.new('RGB', (340, 270), 'white')
        canvas.paste(img, (10, 10))
        d = ImageDraw.Draw(canvas)
        d.text((10, 245), f'frame {p}', fill='black')
        thumbs.append(canvas)
    total_w = sum(im.width for im in thumbs)
    max_h = max(im.height for im in thumbs)
    sheet = Image.new('RGB', (total_w, max_h), 'gray')
    x = 0
    for im in thumbs:
        sheet.paste(im, (x, 0))
        x += im.width
    out = Path('/home/oleg/.openclaw/workspace/video_contact.jpg')
    sheet.save(out, quality=90)
    print('saved', out)
except Exception as e:
    print('ERR', type(e).__name__, e)

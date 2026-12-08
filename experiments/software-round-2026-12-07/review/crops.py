# python crops.py <out.png> <x> <y> <size> <label=master.tiff> [...] [--mask=<dump prefix>] [--white=<v>] [--rgb]
"""Native 1:1 crops of linear masters side by side, one display transform for all panels: white at
the FIRST master's 99.5th percentile of luminance in the crop (or --white), sRGB curve, no
resampling; luminance (0.2126 R + 0.7152 G + 0.0722 B) or, with --rgb, colour (each channel over
the same white). With --mask a last panel shows the glint layer's mask (plane grid, each value
replicated 2 x 2). Origin and size are master px; printed in the panel labels.
Same transform as experiments/night-2026-12-07/gs3/crops.py, plus --rgb and --white."""
import json, sys
import numpy as np, tifffile
from PIL import Image, ImageDraw

out, X, Y, S = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
opts = [a for a in sys.argv[5:] if a.startswith('--')]
arms = [a.split('=', 1) for a in sys.argv[5:] if not a.startswith('--')]
mask = next((a[len('--mask='):] for a in opts if a.startswith('--mask=')), None)
rgb = '--rgb' in opts
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
data = [(lab, np.asarray(tifffile.memmap(p)[Y:Y + S, X:X + S, :3]).astype(np.float32)) for lab, p in arms]
white = next((float(a[len('--white='):]) for a in opts if a.startswith('--white=')), None)
if white is None:
    white = float(np.percentile(data[0][1] @ LW, 99.5))


def disp(a):
    v = np.clip(a / white, 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


panels = [(lab, disp(d if rgb else d @ LW)) for lab, d in data]
if mask:
    meta = json.loads(open(mask + '.json').read())
    m = np.fromfile(mask + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
    mm = np.repeat(np.repeat(m[Y // 2:(Y + S) // 2 + 1, X // 2:(X + S) // 2 + 1], 2, 0), 2, 1)
    mm = mm[Y % 2:Y % 2 + S, X % 2:X % 2 + S]
    mm = (np.clip(mm, 0, 1) * 255).astype(np.uint8)
    panels.append(('mask', np.repeat(mm[..., None], 3, 2) if rgb else mm))
W = S * len(panels) + 4 * (len(panels) - 1)
img = Image.new('RGB' if rgb else 'L', (W, S + 14), 0)
for i, (lab, p) in enumerate(panels):
    img.paste(Image.fromarray(p), (i * (S + 4), 14))
    ImageDraw.Draw(img).text((i * (S + 4) + 2, 1), f'{lab} ({X},{Y}) {S}px', fill=(255, 255, 255) if rgb else 255)
img.save(out)
print(out, 'white', white)

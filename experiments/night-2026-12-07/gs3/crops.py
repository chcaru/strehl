# python crops.py <out.png> <x> <y> <size> <label=master.tiff> [<label=master.tiff> ...] [--mask=<dump prefix>]
"""Native 1:1 crops of several linear masters side by side, one display transform: luminance
(0.2126 R + 0.7152 G + 0.0722 B), white at the FIRST master's 99.5th percentile in the crop, the sRGB
curve, no resampling. With --mask, a last panel shows the glint layer's mask (plane grid, each value
replicated 2 x 2) in grey. Origin (x, y) and size are master px; printed with the panel labels."""
import sys
import numpy as np, tifffile
from PIL import Image, ImageDraw

out, X, Y, S = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
arms = [a.split('=', 1) for a in sys.argv[5:] if not a.startswith('--')]
mask = next((a[len('--mask='):] for a in sys.argv[5:] if a.startswith('--mask=')), None)
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
lums = [(lab, np.asarray(tifffile.memmap(p)[Y:Y + S, X:X + S, :3]).astype(np.float32) @ LW) for lab, p in arms]
white = float(np.percentile(lums[0][1], 99.5))


def disp(a):
    v = np.clip(a / white, 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


panels = [(lab, disp(l)) for lab, l in lums]
if mask:
    import json
    meta = json.loads(open(mask + '.json').read())
    m = np.fromfile(mask + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
    mm = np.repeat(np.repeat(m[Y // 2:(Y + S) // 2 + 1, X // 2:(X + S) // 2 + 1], 2, 0), 2, 1)
    mm = mm[Y % 2:Y % 2 + S, X % 2:X % 2 + S]
    panels.append(('glint-layer mask', (np.clip(mm, 0, 1) * 255).astype(np.uint8)))
W = S * len(panels) + 4 * (len(panels) - 1)
img = Image.new('L', (W, S + 14), 0)
for i, (lab, p) in enumerate(panels):
    img.paste(Image.fromarray(p), (i * (S + 4), 14))
    ImageDraw.Draw(img).text((i * (S + 4) + 2, 1), f'{lab} ({X},{Y}) {S}px', fill=255)
img.save(out)
print(out, 'white', white)

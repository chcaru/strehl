# python crops.py <out.png> <x> <y> <size> <white> label=master[@dy,dx] [...] [--mask=<dump prefix>] [--green]
"""Native 1:1 crops side by side, one display transform for every panel (after
software-round-2026-12-07/review/crops.py): luminance (0.2126 R + 0.7152 G + 0.0722 B), or green
with --green, over the given white (the off render's tone white), clipped, sRGB curve, no
resampling. A panel may be read at an integer offset (@dy,dx: the single frame's placement against
the merge, from anchor.py's registration). With --mask a last panel shows the glint layer's mask.
Origin and size are master px of the merge; the labels print them and any offset."""
import json
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

out, X, Y, S, white = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
opts = [a for a in sys.argv[6:] if a.startswith('--')]
arms = [a.split('=', 1) for a in sys.argv[6:] if not a.startswith('--')]
mask = next((a[len('--mask='):] for a in opts if a.startswith('--mask=')), None)
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)


def disp(a):
    v = np.clip(a / white, 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


panels = []
for lab, p in arms:
    dy = dx = 0
    if '@' in p:
        p, o = p.split('@')
        dy, dx = (int(v) for v in o.split(','))
        lab = f'{lab} @{dy:+d},{dx:+d}'
    d = np.asarray(tifffile.memmap(p)[Y + dy:Y + dy + S, X + dx:X + dx + S, :3]).astype(np.float32)
    panels.append((lab, disp(d[..., 1] if '--green' in opts else d @ LW)))
if mask:
    meta = json.loads(open(mask + '.json').read())
    m = np.fromfile(mask + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
    mm = np.repeat(np.repeat(m[Y // 2:(Y + S) // 2 + 1, X // 2:(X + S) // 2 + 1], 2, 0), 2, 1)
    panels.append(('mask', (np.clip(mm[Y % 2:Y % 2 + S, X % 2:X % 2 + S], 0, 1) * 255).astype(np.uint8)))
W = S * len(panels) + 4 * (len(panels) - 1)
img = Image.new('L', (W, S + 14), 0)
for i, (lab, p) in enumerate(panels):
    img.paste(Image.fromarray(p), (i * (S + 4), 14))
    ImageDraw.Draw(img).text((i * (S + 4) + 2, 1), f'{lab} ({X},{Y}) {S}px w{white:g}', fill=255)
img.save(out)
print(out)

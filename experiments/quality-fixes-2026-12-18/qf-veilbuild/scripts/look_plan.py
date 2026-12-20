"""qf-veilbuild: an orientation view (not evidence) of where the plan acts: today's master at 1/8 scale (one plan
cell a pixel), display v / white with the sRGB curve, acted cells tinted red at half strength.

    python -I look_plan.py <today master> <plan dump prefix> <white> <out.png>
"""
import sys

import numpy as np
import tifffile
from PIL import Image

pt, pre, white, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
gw, gh = int(info['width']), int(info['height'])
act = np.fromfile(pre + '-act.f32', dtype='<f4').reshape(gh, gw)
m = tifffile.memmap(pt, mode='r')
H, W = m.shape[:2]
c = W // gw
small = np.zeros((gh, gw, 3), np.float32)
for r in range(gh):
    small[r] = np.asarray(m[r * c:(r + 1) * c, :gw * c]).astype(np.float32).reshape(c, gw, c, 3).mean(axis=(0, 2))
v = np.clip(small / white, 0, 1)
v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
a = (np.nan_to_num(act) > 0)[..., None]
v = np.where(a, 0.5 * v + 0.5 * np.array([1.0, 0.0, 0.0]), v)
Image.fromarray((v * 255 + 0.5).astype(np.uint8)).save(out)
print('wrote', out, gw, 'x', gh)

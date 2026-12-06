"""One site, several arms side by side at 6x, one display (white at the given percentile of the last arm,
or at an absolute level written `w=<level>`, e.g. the whole frame's p99.5 for a normal white).
  python zipper-crops.py <name> x0 y0 size pct|w=<level> <arm> [...]"""
import gc
import sys

import numpy as np
from PIL import Image

import period2 as p2

name, x0, y0, s, q = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
arms = sys.argv[6:]
crops = [p2.load(t, (x0, y0, x0 + s, y0 + s)) for t in arms]
if q.startswith('w='):
    W = float(q[2:])
else:
    W = max(float(np.percentile(crops[-1], float(q))), 0.01)
tiles = []
for a in crops:
    tiles += [np.clip(a / W, 0, 1) ** (1 / 2.2), np.ones((s, 1, 3))]
img = np.concatenate(tiles[:-1], 1)
z = 6
img = np.repeat(np.repeat(img, z, 0), z, 1)
Image.fromarray((img * 255 + .5).astype(np.uint8)).save('C:/strehl-scratch/impl-2026-12-05/%s.png' % name)
print(name, img.shape, 'arms', arms, 'white', round(W, 4))
gc.collect()

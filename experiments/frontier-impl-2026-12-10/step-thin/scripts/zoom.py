"""Inspection aid (not for the owner): from a strip of 384 px panels, cut the same window from chosen panels and
enlarge it by nearest neighbour, side by side.

  python -I zoom.py <strip.png> <out.png> <y0> <x0> <size> <factor> <panel,panel,...>
"""
import sys

import numpy as np
from PIL import Image

src, out, y0, x0, s, f, panels = sys.argv[1:8]
y0, x0, s, f = int(y0), int(x0), int(s), int(f)
a = np.asarray(Image.open(src))
ims = []
for p in (int(v) for v in panels.split(',')):
    ox = p * (384 + 4)
    c = a[y0:y0 + s, ox + x0:ox + x0 + s]
    ims.append(np.repeat(np.repeat(c, f, 0), f, 1))
    ims.append(np.zeros((s * f, 6, 3), np.uint8))
Image.fromarray(np.concatenate(ims[:-1], 1)).save(out)

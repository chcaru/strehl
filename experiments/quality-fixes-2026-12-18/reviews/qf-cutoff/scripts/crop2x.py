"""Review qf-cutoff: crops of renders that share frames and alignment, at native scale or enlarged by whole pixels.

    python -I crop2x.py <out.png> <x> <y> <size> <scale> <black> <white> <label=render dir> ...

A size x size window at master pixel (x, y) of each render, one display transform for all panels
((v - black) / (white - black), clipped, sRGB curve), each master pixel repeated scale x scale times (no
resampling), panels left to right with 6 px white gaps. A JSON beside the PNG records origins, size, scale and
transform.
"""
import json
import os
import sys

import numpy as np
import tifffile
from PIL import Image


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


out, x, y, s, k = sys.argv[1], *map(int, sys.argv[2:6])
black, white = float(sys.argv[6]), float(sys.argv[7])
panels, rec = [], []
for lab, d in (a.split('=', 1) for a in sys.argv[8:]):
    m = tifffile.memmap(os.path.join(d, 'master.tiff'))
    c = srgb((np.asarray(m[y:y + s, x:x + s, :3], np.float64) - black) / (white - black))
    panels.append(np.repeat(np.repeat(c, k, 0), k, 1))
    rec.append(dict(label=lab, master=os.path.join(d, 'master.tiff'), origin_xy=[x, y]))
row = []
for i, p in enumerate(panels):
    if i:
        row.append(np.ones((s * k, 6, 3)))
    row.append(p)
Image.fromarray((np.clip(np.concatenate(row, 1), 0, 1) * 255 + 0.5).astype(np.uint8)).save(out)
json.dump(dict(size=s, scale=k, transform='(v - %g) / (%g - %g), clipped, sRGB curve; pixels repeated %dx%d' % (
    black, white, black, k, k), panels=rec), open(out[:-4] + '.json', 'w'), indent=1)
print(out)

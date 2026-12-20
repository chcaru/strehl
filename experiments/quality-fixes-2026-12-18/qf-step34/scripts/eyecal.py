"""qf-step34: a crop strip that calibrates the eye: step 17 | step 34 | step 17 blurred by a 0.5 px Gaussian (the
audit's blur05 plant, which the whole-frame audit reads as 0.90 of B1 power) | step 68, all through rv.py's T1
(the master's unit as reference white), the same transform for every panel; nearest-neighbour zoom.

    python -I eyecal.py <out.png> <x> <y> <size> <zoom> <s17 master> <s34 master> <s68 master>
"""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi


def show(lin):
    x = np.where(lin <= 0.8, lin, 0.8 + 0.2 * (1 - np.exp(-(lin - 0.8) / 0.8)))
    x = np.clip(x, 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    return (x * 255 + 0.5).astype(np.uint8)


out, x, y, s, z = sys.argv[1], *map(int, sys.argv[2:6])
p17, p34, p68 = sys.argv[6:9]
m = 16


def reg(p):
    return np.asarray(tifffile.memmap(p)[y - m:y + s + m, x - m:x + s + m]).astype(np.float32)


a17 = reg(p17)
blur = np.stack([ndi.gaussian_filter(a17[..., c], 0.5) for c in range(3)], -1)
panels = []
for a in (a17, reg(p34), blur, reg(p68)):
    d = show(a[m:m + s, m:m + s])
    if z > 1:
        d = d.repeat(z, 0).repeat(z, 1)
    panels += [d, np.full((d.shape[0], 4, 3), 255, np.uint8)]
Image.fromarray(np.concatenate(panels[:-1], axis=1)).save(out)
print(out, 'origin', x, y, 'size', s, 'zoom', z)

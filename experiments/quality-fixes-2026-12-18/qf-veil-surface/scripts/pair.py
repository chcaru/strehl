"""Lane qf-veil-surface (c): the rule-57 pair, today's picture against the composite, at native scale.

    python -I pair.py <four-shot master.tiff> <composite npz (member-1 dump)> <x> <y> <s> <out.png>

Today: the four-shot, restored linear master at the owner's settings (render cu-4shot-today). The composite cannot
be rendered at those settings outside the engine (the four-shot CPU fold does not fit; the dump is luminance only),
so it is carried over as a luminance ratio: r = composite / today, both the member-1 dump's rebuilds on the fold's
plane grid, enlarged 2x (bilinear) onto master px and multiplied into the four-shot master's RGB. Where the matte
is 0 the ratio is exactly 1. One display for both panels: (v - 0.00025) / (1.1539 - 0.00025), clipped, sRGB curve
(the qh-shadow review's transform for this picture). x, y, s in master px; 4 px white gap.
"""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import zoom

mp, zp, x, y, s, outp = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
m = tifffile.memmap(mp)
z = np.load(zp)
c0 = z['cut0']
T, A = z['today'].astype(np.float64), z['arm'].astype(np.float64)
r = np.where(np.abs(T) > 1e-9, A / np.where(np.abs(T) > 1e-9, T, 1), 1.0)
r = np.where(np.abs(A - T) > 0, r, 1.0)
px, py, n = x // 2 - c0[0], y // 2 - c0[1], s // 2
assert px >= 1 and py >= 1 and px + n + 1 <= r.shape[1] and py + n + 1 <= r.shape[0], 'outside the dump'
rr = zoom(r[py - 1:py + n + 1, px - 1:px + n + 1], 2, order=1)[2:2 + s, 2:2 + s]
today = np.asarray(m[y:y + s, x:x + s, :3], np.float64)
comp = today * np.clip(rr, 0, 4)[..., None]


def disp(v):
    v = np.clip((v - 0.00025) / (1.1539 - 0.00025), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


gap = np.full((s, 4, 3), 255, np.uint8)
Image.fromarray(np.hstack([disp(today), gap, disp(comp)])).save(outp)
print(outp, 'ratio in the crop: min', round(float(rr.min()), 3), 'max', round(float(rr.max()), 3),
      'share changed', round(float((np.abs(rr - 1) > 1e-6).mean()), 3))

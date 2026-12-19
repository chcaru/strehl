"""Review qf-review-veil: grey crops of a dump rebuild, today | arm (| more arms), at PLANE scale 1:1 (the fold's own
grid: one plane px to one screen px; the master is 2x). Not a finished picture: luminance of the fold's rebuild.

    python -I crops.py <master.tiff> <out.png> <x> <y> <s> <npz> [npz ...]

x, y, s in MASTER px (the crop is s/2 plane px). Display: the rebuild's luma is mapped to the master's linear
luminance by a least-squares line fitted on the crop (master reduced 2x2), then the review's transform for this
picture, (v - 0.00025) / (1.1539 - 0.00025), and the sRGB curve, identical for every panel. Panels: today's rebuild,
then each npz's arm; 4 px white gaps.
"""
import sys

import numpy as np
import tifffile
from PIL import Image

mp, outp, x, y, s = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
zs = [np.load(p) for p in sys.argv[6:]]
c = zs[0]['cut0']
px, py, n = x // 2 - c[0], y // 2 - c[1], s // 2
assert px >= 0 and py >= 0 and px + n <= zs[0]['today'].shape[1] and py + n <= zs[0]['today'].shape[0], 'outside'
m = tifffile.memmap(mp)
M = np.asarray(m[y:y + s, x:x + s, :3], np.float64) @ np.array([0.2126, 0.7152, 0.0722])
M = M.reshape(n, 2, n, 2).mean((1, 3))
T = zs[0]['today'][py:py + n, px:px + n].astype(np.float64)
a, b = np.polyfit(T.ravel(), M.ravel(), 1)


def disp(v):
    v = np.clip((a * v + b - 0.00025) / (1.1539 - 0.00025), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


panels = [disp(T)] + [disp(z['arm'][py:py + n, px:px + n].astype(np.float64)) for z in zs]
gap = np.full((n, 4), 255, np.uint8)
row = panels[0]
for p in panels[1:]:
    row = np.hstack([row, gap, p])
Image.fromarray(row).save(outp)
print(outp, 'fit', a, b, 'r', np.corrcoef(T.ravel(), M.ravel())[0, 1])

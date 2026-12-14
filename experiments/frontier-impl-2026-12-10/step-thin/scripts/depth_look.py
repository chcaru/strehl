"""A depth map (focus index per cell, page 0 of a render's depth TIFF) as a picture beside a histogram, to choose a
slab that holds the subject's finest structures.

  python -I depth_look.py <depth.tif> <out.png> [lo hi]   lo..hi: 0-based plane indices to outline (the slab)
"""
import sys

import numpy as np
import tifffile
from PIL import Image

a = tifffile.TiffFile(sys.argv[1]).pages[0].asarray().astype(np.float64)
ok = np.isfinite(a) & (a >= 0)
v = a[ok]
n = int(np.nanmax(v)) + 1
hist = np.bincount(np.clip(v.round().astype(int), 0, n - 1), minlength=n)
print('cells with focus', ok.sum(), 'of', a.size, 'planes', n)
for i in range(0, n, 4):
    print('%3d-%3d %6d' % (i, i + 3, hist[i:i + 4].sum()))
img = np.zeros(a.shape + (3,), np.uint8)
t = np.where(ok, a / max(n - 1, 1), 0)
img[..., 0] = (255 * t).astype(np.uint8)
img[..., 1] = (255 * (1 - np.abs(2 * t - 1))).astype(np.uint8)
img[..., 2] = (255 * (1 - t)).astype(np.uint8)
img[~ok] = 0
if len(sys.argv) > 4:
    lo, hi = int(sys.argv[3]), int(sys.argv[4])
    ins = ok & (a >= lo) & (a <= hi)
    img[ins] = [255, 255, 255]
Image.fromarray(img).resize((a.shape[1] * 2, a.shape[0] * 2), Image.NEAREST).save(sys.argv[2])

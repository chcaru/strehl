"""Where two linear masters differ: share of pixels, by level of the first, and a downsampled map.

usage: diffwhere.py <run a> <run b> <out.png>   (runs under $NEXT_ROOT/runs)
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
a_run, b_run, out = sys.argv[1:4]
a = tifffile.imread(f"{ROOT}/{a_run}/master.tiff", maxworkers=8)[..., 1].astype(np.float64)
b = tifffile.imread(f"{ROOT}/{b_run}/master.tiff", maxworkers=8)[..., 1].astype(np.float64)
d = np.abs(b - a)
print(f"identical pixels {np.mean(d == 0) * 100:.2f} %; |diff| > 1e-6: {np.mean(d > 1e-6) * 100:.2f} %")
for lo, hi in ((0, 1e-3), (1e-3, 1e-2), (1e-2, 1e-1), (1e-1, 1), (1, 1e9)):
    m = (a >= lo) & (a < hi)
    if m.any():
        print(f"level {lo:g}..{hi:g}: {m.mean() * 100:.1f} % of pixels, differ {np.mean(d[m] > 1e-6) * 100:.2f} %, "
              f"mean |diff| / mean level {d[m].mean() / max(a[m].mean(), 1e-12):.4f}")
h, w = a.shape
s = 8
m = (d[:h // s * s, :w // s * s] > 1e-6).reshape(h // s, s, w // s, s).mean(axis=(1, 3))
Image.fromarray((m * 255).astype(np.uint8)).save(out)

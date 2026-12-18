"""Matched native crops of the step renders at one place: the full render (step 17) and each arm, the arm
registered to the full render at that place by phase correlation of the linear masters' green over a
512 px window centred on the crop, rounded to whole pixels (no resampling). Panels are result.tiff (the
develop at the desktop's settings, sRGB 16-bit), top byte, no other transform; 4 px white gaps.

Usage: python -I pairs.py <out.png> <y> <x> <size> <full dir> <arm dir> [<arm dir> ...]
Prints each arm's offset.
"""
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

out, y, x, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
dirs = [Path(p) for p in sys.argv[5:]]
F = tifffile.memmap(str(dirs[0] / "master.tiff"))
H, W = F.shape[:2]
cy, cx = y + n // 2, x + n // 2
w = 256
ya, xa = max(0, cy - w), max(0, cx - w)
yb, xb = min(H, cy + w), min(W, cx + w)
a = np.asarray(F[ya:yb, xa:xb, 1], dtype=np.float64)


def shift(a, b):
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    R = np.fft.fft2((a - a.mean()) * win) * np.conj(np.fft.fft2((b - b.mean()) * win))
    R /= np.maximum(np.abs(R), 1e-12)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)
    dy = iy - a.shape[0] if iy > a.shape[0] / 2 else iy
    dx = ix - a.shape[1] if ix > a.shape[1] / 2 else ix
    return int(dy), int(dx)


panels = []
for i, d in enumerate(dirs):
    oy, ox = (0, 0)
    if i:
        X = tifffile.memmap(str(d / "master.tiff"))
        dy, dx = shift(a, np.asarray(X[ya:yb, xa:xb, 1], dtype=np.float64))
        oy, ox = -dy, -dx
    try:
        R = tifffile.memmap(str(d / "result.tiff"))
    except Exception:
        R = tifffile.imread(str(d / "result.tiff"))
    panels.append((np.asarray(R[y + oy:y + oy + n, x + ox:x + ox + n, :3]) >> 8).astype(np.uint8))
    print(d.name, "offset", oy, ox)
gap = np.full((n, 4, 3), 255, np.uint8)
row = [panels[0]]
for p in panels[1:]:
    row += [gap, p]
Image.fromarray(np.concatenate(row, axis=1)).save(out)
print("wrote", out)

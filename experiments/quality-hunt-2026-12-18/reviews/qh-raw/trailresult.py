"""How many hot-site trails survive into the stack's developed sRGB result (ground key on, the desktop's
default render settings; lane qh-atlas's n11-decode8 result.tiff, read-only)?

For each hot site over MINEX: its trail u = c + (x - c) * a, a in 1.000 .. 1.027 (hotmap.py), and the
largest excess along it (within 1 px) of the result's brightest channel over its 5 x 5 median, in 8-bit
codes. Placebo: the same trails shifted by 40 to 90 px. Reported: the share of trails with an excess of
at least 4 and 8 codes, real against placebo, and the median local level there.

Usage: python trailresult.py RESULT.tiff HOT.npz MINEX
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage

res = tifffile.imread(sys.argv[1]).astype(np.float32) / 257.0
H, W = res.shape[:2]
z = np.load(sys.argv[2])
sel = z["ex"] >= float(sys.argv[3])
hx, hy = z["x"][sel].astype(float), z["y"][sel].astype(float)
cx, cy = W / 2.0, H / 2.0
A = np.arange(1.0, 1.0271, 0.0005)
rng = np.random.default_rng(4)


def excess_along(dx, dy):
    out, lvl = [], []
    for x, y in zip(hx, hy):
        u = np.rint(cx + (x - cx) * A + dx).astype(int)
        v = np.rint(cy + (y - cy) * A + dy).astype(int)
        x0, x1 = max(u.min() - 4, 0), min(u.max() + 5, W)
        y0, y1 = max(v.min() - 4, 0), min(v.max() + 5, H)
        if x1 - x0 < 9 or y1 - y0 < 9:
            out.append(np.nan); lvl.append(np.nan)
            continue
        c = res[y0:y1, x0:x1]
        e = (c - ndimage.median_filter(c, size=(5, 5, 1))).max(axis=2)
        e = ndimage.maximum_filter(e, 3)
        ok = (u >= x0) & (u < x1) & (v >= y0) & (v < y1)
        out.append(float(e[v[ok] - y0, u[ok] - x0].max()))
        lvl.append(float(np.median(c.max(axis=2))))
    return np.array(out), np.array(lvl)


real, lvl = excess_along(0, 0)
plac = [excess_along(*(rng.choice([-1, 1], 2) * rng.uniform(40, 90, 2))) for _ in range(6)]
for t in (4, 8):
    dark = lvl < 20
    pd = [np.nanmean(q[0][q[1] < 20] >= t) for q in plac]
    print(f"  dark surroundings (local median under 20 codes; {dark.sum()} trails): excess >= {t} codes "
          f"{100 * np.nanmean(real[dark] >= t):.1f} % (placebo {100 * np.mean(pd):.1f} +- {100 * np.std(pd):.1f} %); "
          f"count {int(np.sum(real[dark] >= t))}")
    p = [np.nanmean(q[0] >= t) for q in plac]
    print(f"hot >= {sys.argv[3]} DN ({len(hx)} sites): trails with an excess of >= {t} codes in the result "
          f"{100 * np.nanmean(real >= t):.1f} % (placebo {100 * np.mean(p):.1f} +- {100 * np.std(p):.1f} %); "
          f"their median local level {np.nanmedian(lvl[real >= t]):.1f} codes")

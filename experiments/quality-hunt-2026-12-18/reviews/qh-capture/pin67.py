"""Review of qh-capture entry 07's picture claim: where do planes 7 and 8 (1-based; 0-based 6 and 7, focus
60,102 and 60,119), whose highlight ratio the fusion refused, win the fold, and do their glints render
differently from the fused planes' glints?

Input: a render folder (master.tiff linear float, result.tiff developed 16-bit, result.depth.tif: page 0
the fractional 0-based plane index per 16 px cell, page 1 the peak's contrast). Cells are classed by their
plane: "refused" if the index rounds to 6 or 7, "fused" if it rounds to 2..5 or 8..11. In each class:
the brightest pixels' level in the linear master (max channel), as percentiles, and the share of pixels over
thresholds tied to the refused planes' own ceiling (the level where the base exposure clips, measured as
the 99.99th percentile of the refused class). Also the cells with the most pixels at that ceiling, for crops.

Usage: python -I pin67.py <render dir> <out.txt>
"""
import sys
from pathlib import Path

import numpy as np
import tifffile

d, out = Path(sys.argv[1]), Path(sys.argv[2])
dep = tifffile.imread(d / "result.depth.tif")
idx, con = dep[0], dep[1]
M = tifffile.memmap(d / "master.tiff")
C = 16
H, W = idx.shape
L = []
r = np.rint(idx).astype(int)
refused = (r == 6) | (r == 7)
fused = ((r >= 2) & (r <= 5)) | ((r >= 8) & (r <= 11))
L.append(f"cells: refused-plane {refused.sum()}, fused-plane neighbours {fused.sum()}, of {idx.size}")


def cellmax(mask, rows=64):
    vals = []
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        blk = np.asarray(M[y * C:(y + 1) * C, x * C:(x + 1) * C, :])
        vals.append(blk.max(axis=2).ravel())
    return np.concatenate(vals) if vals else np.zeros(0)


vr = cellmax(refused)
vf = cellmax(fused)
for name, v in (("refused 6-7", vr), ("fused 2-5, 8-11", vf)):
    q = np.percentile(v, [50, 99, 99.9, 99.99, 100])
    L.append(f"{name}: pixels {v.size}; max channel percentiles 50/99/99.9/99.99/max " + " ".join(f"{x:.4g}" for x in q))
# The base exposure's clip in master units: the plateau in the refused planes' top values.
top = np.sort(vr)[-2000:]
L.append(f"refused class, the 2000 brightest pixels: min {top.min():.4g}, median {np.median(top):.4g}, max {top.max():.4g}")
hist, edges = np.histogram(vr[vr > np.percentile(vr, 99)], bins=40)
L.append("refused class histogram of the top 1 %: " + " ".join(f"{e:.3g}:{h}" for e, h in zip(edges[:-1], hist)))
cap = np.percentile(vr, 99.99)
for t in (0.5 * cap, 0.9 * cap, 1.1 * cap, 2 * cap, 10 * cap):
    L.append(f"share over {t:.4g}: refused {np.mean(vr > t) * 1e6:.1f} ppm, fused {np.mean(vf > t) * 1e6:.1f} ppm")
# Cells with most pixels near the cap (within 10 %), refused class.
cnt = np.zeros_like(idx)
ys, xs = np.nonzero(refused)
for y, x in zip(ys, xs):
    blk = np.asarray(M[y * C:(y + 1) * C, x * C:(x + 1) * C, :]).max(axis=2)
    cnt[y, x] = np.sum(blk > 0.9 * cap)
order = np.argsort(cnt.ravel())[::-1][:12]
L.append("refused cells with most pixels over 0.9 x cap (cell y, x -> pixel origin y, x; count; plane):")
for o in order:
    y, x = divmod(int(o), W)
    L.append(f"  {y},{x} -> {y * C},{x * C}; {int(cnt[y, x])}; {idx[y, x]:.2f}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))

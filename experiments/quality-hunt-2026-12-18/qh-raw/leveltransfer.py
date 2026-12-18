"""How much of a plane's light level reaches the finished master (the cost of no per-plane gain, P1).

Inputs: a capture, its fresh master and depth map (another lane's render, read-only), and the plane-level
series of member 1 (`w_p`, the whole-frame level over its 9-plane running median, from series.py).
Per depth cell (8 x 8 lattice px = 16 x 16 sensor px) whose depth lies in the range of planes studied, the
elected plane p = round(depth) + 1. Expected coarse brightness at the cell with nominal light: the mean over
planes j = p-3..p+3, j != p, of the member-1 frame's cell mean (green, Gaussian sigma 6 lattice px) divided
by (1 + w_j). Ratio = master cell mean (green, same blur, 16 x 16 binning) over that. Cells are grouped by p;
the median ratio per p is normalised by the median over all p, and regressed on w_p. Slope 1: the plane's
level reaches the master in full at coarse scale; 0: the fusion averages it away.
Placebo: the same regression on w_p shuffled over planes (200 draws).
Usage: python leveltransfer.py RUN MASTER DEPTH.tif LEVELS.npy P_LO P_HI
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage

import rawio

run, master, depthf, levf, plo, phi = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
w = np.load(levf)  # index 0 = plane 1
dd = tifffile.imread(depthf).astype(np.float64)
depth = np.where(dd[1] > 0, dd[0], np.nan)  # page 0 focus index, page 1 the peak's contrast (0: filled)
print("depth map", depth.shape, "measured cells", int(np.isfinite(depth).sum()))
fi = rawio.frame_index(run)
m1 = {v["plane"]: n for n, v in fi.items() if v["tier"] == "base" and v["member"] == 1}
CELL = 8
H, W = depth.shape


def cellmean(x, c):
    h, ww = H * c, W * c
    x = x[:h, :ww]
    return x.reshape(H, c, W, c).mean(axis=(1, 3))


planes = range(max(1, plo - 3), min(len(w), phi + 3) + 1)
cells = {}
for p in planes:
    pth = rawio.restore(os.path.join(run, m1[p] + ".straw"), os.path.join(rawio.TMP, "lt"))
    a, info = rawio.read_tiff(pth)
    os.remove(pth)
    act, _ = rawio.active(a, info)
    g = (act[0::2, 1::2].astype(np.float32) + act[1::2, 0::2]) / 2 - 512
    cells[p] = cellmean(ndimage.gaussian_filter(g, 6), CELL)
mm = tifffile.memmap(master)
mg = ndimage.gaussian_filter(np.array(mm[..., 1], dtype=np.float32), 12)
mc = cellmean(mg, 2 * CELL)
del mg
elected = np.where(np.isfinite(depth), np.round(np.nan_to_num(depth, nan=-9)), -9).astype(int) + 1
# local form: master/expected at a cell against the same at spatially adjacent cells elected from other planes
ratio = np.full(depth.shape, np.nan)
for p in range(plo, phi + 1):
    sel = elected == p
    js = [j for j in range(p - 3, p + 4) if j != p and j in cells]
    if sel.sum() < 30 or len(js) < 4:
        continue
    exp = np.mean([cells[j] / (1 + w[j - 1]) for j in js], axis=0)
    ok = sel & (exp > 50)
    ratio[ok] = mc[ok] / exp[ok]
steps, dw, pl = [], [], []
for y in range(1, H - 1):
    for x in range(1, W - 1):
        p = elected[y, x]
        if not np.isfinite(ratio[y, x]):
            continue
        nb = [(elected[y + dy, x + dx], ratio[y + dy, x + dx]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
              if (dy or dx) and np.isfinite(ratio[y + dy, x + dx]) and 1 <= abs(elected[y + dy, x + dx] - p) <= 2]
        if len(nb) < 2:
            continue
        rn = np.mean([r for _, r in nb])
        steps.append(ratio[y, x] / rn - 1)
        dw.append(w[p - 1] - np.mean([w[q - 1] for q, _ in nb]))
        pl.append(p)
steps, dw, pl = np.array(steps), np.array(dw), np.array(pl)
print(f"boundary cells {len(steps)}; local step against the level difference: slope {np.polyfit(dw, steps, 1)[0]:+.3f}, corr {np.corrcoef(dw, steps)[0, 1]:+.3f}")
rng = np.random.default_rng(5)
# placebo: shuffle the plane levels over planes, recompute dw
plac = []
for _ in range(200):
    ws = rng.permutation(w)
    d2 = np.array([ws[p - 1] for p in pl]) - (np.array([w[p - 1] for p in pl]) - dw - 0)  # approx: shuffle own level only
    plac.append(np.polyfit(d2, steps, 1)[0])
print(f"placebo slope (own plane's level shuffled) {np.mean(plac):+.3f} +- {np.std(plac):.3f}")
for p in sorted(set(pl)):
    s_ = pl == p
    if s_.sum() >= 15 and abs(w[p - 1]) > 0.015:
        print(f"  plane {p}: level {100 * w[p - 1]:+.2f} %, mean level difference to its neighbours {100 * dw[s_].mean():+.2f} %, master step {100 * np.median(steps[s_]):+.2f} % (n {s_.sum()})")
calm = np.abs(dw) < 0.003
print(f"calm boundaries (|level difference| < 0.3 %): median step {100 * np.median(steps[calm]):+.2f} %, spread (IQR) {100 * np.subtract(*np.percentile(steps[calm], [75, 25])):.2f} %")

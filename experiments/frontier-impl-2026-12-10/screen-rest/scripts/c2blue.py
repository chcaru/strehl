"""C2's near-end red (lane screen-rest, follow-up of 2026-12-14).

The claim (capture.md, C2 step 4): red is sharp at larger lens units than green, and larger units focus
closer, so on the nearest surfaces of a stack whose span ends at them, red's best focus lies past the last plane
and red is soft there; the span should run past the nearest surface by red's offset plus one coherent width
(about 25 units near focus 22 600, 76 to 104 near 56 500).

  python c2red.py <tag> <master.tiff> <depth.tif> <planes> <step units> [plant]

For each 64 px master tile whose depth cells (filled values) lie within 1.5 planes of each other, with at least a quarter of them confident (contrast over 0): the fine-band
(0.15 to 0.35 cycles/px, difference of Gaussians on scene-linear values) rms of red and of green, each over its
own tile mean, and their ratio. Tiles are binned by how many planes lie between their depth and the stack's
near end. If the claim holds in this picture, the ratio falls in the bins nearest the end, against the middle
of the stack. `plant`: red is first blurred by a Gaussian of 1.2 px in tiles within 6 planes of the end (the
control: the measure must see it).
"""
import json
import sys

import numpy as np
import scipy.ndimage as ndi
import tifffile

tag, mpath, dpath = sys.argv[1], sys.argv[2], sys.argv[3]
planes, step = int(sys.argv[4]), float(sys.argv[5])
plant = len(sys.argv) > 6 and sys.argv[6] == 'plant'
m = tifffile.memmap(mpath)
dt = tifffile.TiffFile(dpath)
focus, contrast = dt.pages[0].asarray(), dt.pages[1].asarray()
H, W = m.shape[:2]
T = int(__import__("os").environ.get("TILE", "64"))
cell = 16  # 8 plane px, 2 master px each
rows = []
for y in range(0, H - T, T):
    for x in range(0, W - T, T):
        cy, cx = y // cell, x // cell
        f = focus[cy:cy + T // cell, cx:cx + T // cell]
        c = contrast[cy:cy + T // cell, cx:cx + T // cell]
        ok = c > 0
        if f.size == 0 or ok.mean() < 0.25 or f.max() - f.min() > 1.5:
            continue
        pad = 8
        y0, x0 = max(0, y - pad), max(0, x - pad)
        blk = np.asarray(m[y0:y + T + pad, x0:x + T + pad], np.float64)
        if blk[..., 1].mean() < 0.005:
            continue
        to_end = (planes - 1) - float(np.median(f))
        r, g = blk[..., 2], blk[..., 1]   # BLUE in place of red (control)
        if plant and to_end <= 6:
            r = ndi.gaussian_filter(r, 1.2)
        def band(a):
            return ndi.gaussian_filter(a, 0.6) - ndi.gaussian_filter(a, 1.6)
        sl = (slice(y - y0, y - y0 + T), slice(x - x0, x - x0 + T))
        br, bg = band(r)[sl], band(g)[sl]
        rr = br.std() / max(r[sl].mean(), 1e-6)
        rg = bg.std() / max(g[sl].mean(), 1e-6)
        if rg <= 0:
            continue
        rows.append((to_end, rr / rg, x, y))
rows = np.array(rows)
bins = [(0, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 15), (15, 1000)]
res = {'tag': tag, 'planes': planes, 'step_units': step, 'plant': plant, 'tiles': int(len(rows)), 'bins': []}
mid = rows[(rows[:, 0] >= 8)][:, 1]
for lo, hi in bins:
    s = rows[(rows[:, 0] >= lo) & (rows[:, 0] < hi)]
    if len(s) < 5:
        res['bins'].append({'planes_to_end': [lo, hi], 'tiles': int(len(s))})
        continue
    bs = [np.median(np.random.default_rng(i).choice(s[:, 1], len(s))) for i in range(200)]
    res['bins'].append({'planes_to_end': [lo, hi], 'units_to_end': [lo * step, hi * step], 'tiles': int(len(s)),
                        'red_over_green_median': float(np.median(s[:, 1])),
                        'ci90': [float(np.percentile(bs, 5)), float(np.percentile(bs, 95))]})
near = rows[rows[:, 0] < 2]
order = np.argsort(near[:, 1]) if len(near) else []
res['nearest_tiles_lowest_ratio'] = [[int(near[i, 2]), int(near[i, 3]), round(float(near[i, 1]), 3), round(float(near[i, 0]), 2)] for i in order[:6]]
print(json.dumps(res, indent=1))

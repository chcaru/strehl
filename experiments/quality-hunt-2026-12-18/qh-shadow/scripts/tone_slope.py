"""Lane qh-shadow, test 1: the default develop's local slope (8-bit sRGB codes per linear unit) by channel and level,
from the master and its developed TIFF at the same pixels (develop keeps the geometry), so that a linear noise
sigma can be read as display codes. Binned medians of code against the linear value of the same channel over
4 M sampled pixels; the slope is the binned curve's derivative.

    python tone_slope.py <master.tiff> <developed.tiff> <out.json>
"""
import json
import sys

import numpy as np
import tifffile

m = tifffile.memmap(sys.argv[1])
d = tifffile.memmap(sys.argv[2])
rng = np.random.default_rng(3)
ys = rng.integers(0, m.shape[0], 400)
lin, cod = [], []
for y in ys:
    lin.append(np.asarray(m[y, ::9, :3], dtype=np.float64))
    cod.append(np.asarray(d[y, ::9, :3], dtype=np.float64) / 65535 * 255)
lin, cod = np.concatenate(lin), np.concatenate(cod)
edges = np.geomspace(0.001, 1.0, 41)
res = {}
for c, n in enumerate('RGB'):
    x, yv = lin[:, c], cod[:, c]
    cen, med = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = (x >= lo) & (x < hi)
        if s.sum() > 200:
            cen.append(float(np.median(x[s])))
            med.append(float(np.median(yv[s])))
    cen, med = np.array(cen), np.array(med)
    slope = np.gradient(med, cen)
    res[n] = dict(level=cen.tolist(), code=med.tolist(), slope=slope.tolist())
    print(n, ' '.join('%.4f:%.0f/%.0f' % (a, b, s) for a, b, s in zip(cen[::3], med[::3], slope[::3])))
json.dump(res, open(sys.argv[3], 'w'), indent=1)

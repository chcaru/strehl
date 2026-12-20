"""qf-step34: the places to look at, chosen by rule from the step-17 reference render only (before any subset arm
was looked at), 384 px squares on a 128 px grid.

- club-a, club-b: the antenna club, the hunt log's places (1500, 1450) and (2112, 1472) (qh-capture section 10.9).
- edge-p99, edge-p90: subject squares ranked by B1 power (DoG 1/2 px) of the linear luma, restricted to squares
  whose depth-map cells have contrast in 75 % or more and no cell at a slab end; the squares at the 99th and 90th percentile.
- smooth: the flattest lit square: level between the subject's 40th and 80th percentile, lowest B0 power (DoG
  0.5/1 px) relative to level squared.

    python -I places.py <ref dir> <out.txt>
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

d, out = sys.argv[1], sys.argv[2]
m = tifffile.memmap(d + '/master.tiff')
H, W = m.shape[:2]
y = np.empty((H, W), np.float32)
for y0 in range(0, H, 1024):
    a = np.asarray(m[y0:y0 + 1024], dtype=np.float32)
    y[y0:y0 + 1024] = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
g = [ndi.gaussian_filter(y, s) for s in (0.5, 1.0, 2.0)]
b0, b1 = (g[0] - g[1]) ** 2, (g[1] - g[2]) ** 2
dm = tifffile.imread(d + '/result.depth.tif')
dep, con = dm[0], dm[1]
S, STEP = 384, 128
rows = []
for yy in range(0, H - S + 1, STEP):
    for xx in range(0, W - S + 1, STEP):
        c = con[yy // 16:(yy + S) // 16, xx // 16:(xx + S) // 16]
        dd = dep[yy // 16:(yy + S) // 16, xx // 16:(xx + S) // 16]
        lv = float(y[yy:yy + S, xx:xx + S].mean())
        rows.append((xx, yy, lv, float(b0[yy:yy + S, xx:xx + S].mean()), float(b1[yy:yy + S, xx:xx + S].mean()),
                     bool((c > 0).mean() >= 0.75), bool(((dd < 0.5) | (dd > 62.5)).any()), float(np.median(dd))))
lv = np.array([r[2] for r in rows])
subj = lv > 4 * np.percentile(lv, 10)
lines = ['places from %s (384 px squares, 128 px grid; %d squares, %d subject)' % (d, len(rows), int(subj.sum()))]
lines.append('club-a 1500 1450 (hunt log)')
lines.append('club-b 2112 1472 (hunt log)')
cand = [r for r, s in zip(rows, subj) if s and r[5] and not r[6]]
cand.sort(key=lambda r: r[4])
for name, q in (('edge-p99', 0.99), ('edge-p90', 0.90)):
    r = cand[min(len(cand) - 1, int(q * len(cand)))]
    lines.append('%s %d %d (B1 power %.3g, level %.3f, median depth %.1f; of %d in-focus subject squares)' % (
        name, r[0], r[1], r[4], r[2], r[7], len(cand)))
sl = np.array([r[2] for r, s in zip(rows, subj) if s])
lo, hi = np.percentile(sl, [40, 80])
mid = [r for r, s in zip(rows, subj) if s and lo <= r[2] <= hi]
r = min(mid, key=lambda r: r[3] / r[2] ** 2)
lines.append('smooth %d %d (B0 power / level^2 %.3g, level %.3f, median depth %.1f)' % (r[0], r[1], r[3] / r[2] ** 2, r[2], r[7]))
open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('\n'.join(lines))

"""Review of qf-step34: how well do the arms' own depth maps agree with step 17's, cell by cell?

    python -I depth-agree.py <lane runs dir>

The lane's banding measure sorts cells into "on a kept plane" and "midway" by the step-17 depth map's
fractional sharpest plane. If that index is uncertain by a large part of a plane, the two classes mix and a
real banding is diluted. Step 34's own map (index into its 32 frames, x 2) and step 68's (x 4) are independent
estimates from fewer planes; their scatter against step 17's bounds the classification error from above.
"""
import sys

import numpy as np
import tifffile

runs = sys.argv[1]
d17 = tifffile.imread(runs + '/s17-def/result.depth.tif').astype(np.float64)
d34 = tifffile.imread(runs + '/s34-giv/result.depth.tif').astype(np.float64)
d68 = tifffile.imread(runs + '/s68-giv/result.depth.tif').astype(np.float64)
d17g = tifffile.imread(runs + '/s17-giv/result.depth.tif').astype(np.float64)
print('shapes', d17.shape, d34.shape, d68.shape)


def fillval(d):
    v, c = np.unique(d[0][d[1] > 0], return_counts=True)
    return v[np.argmax(c)], c.max()


for name, d in (('s17', d17), ('s34', d34), ('s68', d68)):
    f, n = fillval(d)
    print('%s: contrast>0 cells %d, most common depth %.3f held by %d cells' % (name, int((d[1] > 0).sum()), f, n))

print('s17-def vs s17-giv depth identical:', bool(np.array_equal(d17, d17g)))
f17, f34, f68 = fillval(d17)[0], fillval(d34)[0], fillval(d68)[0]
ok = (d17[1] > 0) & (d34[1] > 0) & (d17[0] != f17) & (d34[0] != f34)
ok &= (d17[0] > 0.5) & (d17[0] < 62.5)
diff = d17[0] - 2 * d34[0]
c = d17[1]
# the peak contrast is capped at 50 and otherwise a ratio near 1: fixed bounds, not terciles
q = [1.2, 10.0, 49.99]
print('cells measured in both (s17, s34), not at a slab end: %d' % ok.sum())
for name, m in (('all', ok), ('contrast < 1.2', ok & (c < q[0])), ('contrast 1.2 to 10', ok & (c >= q[0]) & (c < q[1])),
                ('contrast >= 10', ok & (c >= q[1])), ('contrast capped 50', ok & (c >= q[2]))):
    x = diff[m]
    mad = np.median(np.abs(x - np.median(x)))
    print('  %-20s n %6d  d17 - 2 d34: median %+.3f  MAD %.3f (sigma ~%.3f)  p5 %+.2f p95 %+.2f  |diff|<0.25: %.2f  |diff|<0.5: %.2f' % (
        name, m.sum(), np.median(x), mad, 1.4826 * mad, *np.percentile(x, [5, 95]), (np.abs(x) < 0.25).mean(),
        (np.abs(x) < 0.5).mean()))
# Phase agreement: the lane's classes from d17 against the same classes from 2 d34
dist17 = np.abs(d17[0] - 2 * np.round(d17[0] / 2))
dist34 = np.abs(2 * d34[0] - 2 * np.round(d34[0]))
m = ok & (c >= q[0])
on17, mid17 = m & (dist17 < 0.25), m & (dist17 >= 0.75)
print('classes (contrast >= 1.2): on by d17 %d, of them on by 2 d34 %.2f, midway by 2 d34 %.2f' % (
    on17.sum(), (dist34[on17] < 0.25).mean(), (dist34[on17] >= 0.75).mean()))
print('                                         midway by d17 %d, of them midway by 2 d34 %.2f, on by 2 d34 %.2f' % (
    mid17.sum(), (dist34[mid17] >= 0.75).mean(), (dist34[mid17] < 0.25).mean()))
# Fractional part histogram: a depth estimator that snaps to whole frames shows peaks at 0 and 0.5
fr = d17[0][ok] - np.floor(d17[0][ok])
h, _ = np.histogram(fr, bins=10, range=(0, 1))
print('d17 fractional part histogram (10 bins):', ' '.join(str(int(v)) for v in h))
fr = d34[0][ok] - np.floor(d34[0][ok])
h, _ = np.histogram(fr, bins=10, range=(0, 1))
print('d34 fractional part histogram (10 bins):', ' '.join(str(int(v)) for v in h))
ok68 = (d17[1] > 0) & (d68[1] > 0) & (d17[0] != f17) & (d68[0] != f68) & (d17[0] > 0.5) & (d17[0] < 62.5) & (c >= q[1])
x = d17[0][ok68] - 4 * d68[0][ok68]
print('d17 - 4 d68 (contrast >= 10, n %d): median %+.3f  sigma ~%.3f' % (
    ok68.sum(), np.median(x), 1.4826 * np.median(np.abs(x - np.median(x)))))
# Depth gradient (steepness): planes per cell, from d17 where both neighbours are measured
g = np.full(d17[0].shape, np.nan)
D = np.where((d17[1] > 0) & (d17[0] != f17), d17[0], np.nan)
gy, gx = np.gradient(D)
g = np.hypot(gx, gy)
v = g[np.isfinite(g) & ok]
print('depth gradient (step-17 planes per 16 px cell) over measured cells: p50 %.2f p90 %.2f p99 %.2f max %.2f' % (
    *np.percentile(v, [50, 90, 99]), v.max()))
np.save(sys.argv[2] if len(sys.argv) > 2 else 'grad.npy', g)

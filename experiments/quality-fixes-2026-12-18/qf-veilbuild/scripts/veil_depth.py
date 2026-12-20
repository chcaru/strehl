"""qf-veilbuild: read the engine's veil-seam plan (STREHL_VEIL_SEAM_DUMP) across the close-up's eye.

    python -I veil_depth.py <dump prefix> [row0 row1 edge_x]

The plan's grid is plane level 2: 8 master px a cell (cell (cx, cy) covers master x 8 cx .. 8 cx + 7). Prints the
weighted depth (raw and 5 x 5 median), the act weight and the near depth per cell column from 256 px left of the
edge to 128 px right, over rows 4100..4250 (master; edge x 751 as the review's vsdepth.py); then the eye's interior
(96..512 px left of the edge, the 48 +/- 3 gate), the band (8..48 px left), and the pronotum (96..512 px right of
the edge: the control, which must not read the eye's depth).
"""
import sys

import numpy as np

pre = sys.argv[1]
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
w, h = int(info['width']), int(info['height'])


def grid(name):
    return np.fromfile('%s-%s.f32' % (pre, name), dtype='<f4').reshape(h, w)


depth, ds, act, zn = grid('depth'), grid('ds'), grid('act'), grid('znear')
r0, r1, ex = (int(v) for v in sys.argv[2:5]) if len(sys.argv) > 4 else (4100, 4250, 751)
C = 8
rs = slice(r0 // C, (r1 + C - 1) // C)
print('plan %s: %d x %d cells; rows %d..%d (cells %d..%d), edge x %d (cell %.1f)' % (pre, w, h, r0, r1, rs.start,
                                                                                    rs.stop, ex, ex / C))
print('whole frame: dated %.3f, acted cells %d (%.4f), near depth of acted cells p10/p50/p90 %s' % (
    float(np.isfinite(depth).mean()), int((act > 0).sum()), float((act > 0).mean()),
    np.round(np.nanpercentile(zn, [10, 50, 90]), 1) if np.isfinite(zn).any() else 'none'))


def stats(a):
    f = a[np.isfinite(a)]
    if f.size == 0:
        return 'none'
    return 'median %5.1f p10 %5.1f p90 %5.1f (dated %.2f)' % (np.median(f), np.percentile(f, 10),
                                                            np.percentile(f, 90), f.size / a.size)


for cx in range((ex - 256) // C, (ex + 128) // C + 1):
    print('  x %5d..%5d (%+5d px): depth %s | ds %s | act %.2f | znear %s' % (
        cx * C, cx * C + C - 1, cx * C + C // 2 - ex, stats(depth[rs, cx]), stats(ds[rs, cx]),
        float(np.mean(act[rs, cx])), stats(zn[rs, cx])))
for name, lo, hi in (('eye interior 96..512 px (gate 48 +/- 3)', -512, -96), ('band 8..48 px', -48, -8),
                     ('pronotum 96..512 px right (control)', 96, 512)):
    cs = slice((ex + lo) // C, (ex + hi) // C)
    print('%s: depth %s; ds %s; act mean %.2f; znear %s' % (name, stats(depth[rs, cs]), stats(ds[rs, cs]),
                                                          float(np.mean(act[rs, cs])), stats(zn[rs, cs])))

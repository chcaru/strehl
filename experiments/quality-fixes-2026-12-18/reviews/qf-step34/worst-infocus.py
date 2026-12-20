"""Review of qf-step34: the worst 128 px tiles by coherent gain, among tiles whose detailed cells are in focus
(the step-17 depth map's peak contrast at its cap of 50 for most of them), so that out-of-focus glow is left out.

    python -I worst-infocus.py <tiles.npz> ...
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

RUNS = 'C:/strehl-scratch/impl/qf-step34/runs'
d17 = tifffile.imread(RUNS + '/s17-def/result.depth.tif').astype(np.float64)
contrast, depth = d17[1], d17[0]
z = np.load('C:/strehl-scratch/impl/qf-review-step34/cells/s17-giv.npz')
subj = (z['L'] > 4 * np.percentile(z['L'], 10)) & ~ndi.binary_dilation(z['PK'] > 0.8, iterations=1)
for path in sys.argv[1:]:
    t = np.load(path)
    Pr, Pa, Cx = t['cpref'], t['cparm'], t['ccross']
    have = np.isfinite(Pr[1])
    m1 = np.where(have, (Pa[1] + Pr[1]) / 2, np.nan)
    det = subj & have & (contrast > 0) & (m1 > np.nanpercentile(m1[subj & have], 70))
    rows = []
    for ty in range((det.shape[0] - 2) // 8):
        for tx in range((det.shape[1] - 2) // 8):
            sl = (slice(2 + 8 * ty, 10 + 8 * ty), slice(2 + 8 * tx, 10 + 8 * tx))
            m = det[sl]
            if m.sum() < 16 or (contrast[sl][m] >= 49.9).mean() < 0.75:
                continue
            g1 = Cx[1][sl][m].sum() / Pr[1][sl][m].sum()
            g0 = Cx[0][sl][m].sum() / Pr[0][sl][m].sum()
            p1 = Pa[1][sl][m].sum() / Pr[1][sl][m].sum()
            p0 = Pa[0][sl][m].sum() / Pr[0][sl][m].sum()
            rows.append((g1, g0, p1, p0, 32 + 128 * tx, 32 + 128 * ty, int(m.sum()), np.median(depth[sl][m])))
    rows = np.array(rows)
    print('%s: in-focus tiles %d; g B1 p5 %.3f p50 %.3f; g B0 p5 %.3f p50 %.3f; p B1 p5 %.3f p50 %.3f' % (
        path.split('/')[-1], len(rows), *np.percentile(rows[:, 0], [5, 50]), *np.percentile(rows[:, 1], [5, 50]),
        *np.percentile(rows[:, 2], [5, 50])))
    print('  in-focus tiles with B1 power ratio under 0.92: %d; under 0.90: %d; under 0.88: %d (of %d)' % (
        (rows[:, 2] < 0.92).sum(), (rows[:, 2] < 0.90).sum(), (rows[:, 2] < 0.88).sum(), len(rows)))
    for r in rows[np.argsort(rows[:, 2])[:4]]:
        print('  lowest power B1: (x %d, y %d) pB1 %.3f pB0 %.3f gB1 %.3f gB0 %.3f n %d depth %.1f' % (
            r[4], r[5], r[2], r[3], r[0], r[1], r[6], r[7]))
    for r in rows[np.argsort(rows[:, 0])[:4]]:
        print('  lowest g B1: (x %d, y %d) gB1 %.3f gB0 %.3f pB1 %.3f n %d depth %.1f' % (
            r[4], r[5], r[0], r[1], r[2], r[6], r[7]))

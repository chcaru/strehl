"""Review of qf-step34: one tile's coherent gain and power ratio in every arm (detailed glint-free cells, the
same selection as worst-infocus.py), with the tile's depth distribution: is a tile's loss tied to its depth
lying midway for that arm (local banding) or common to both step-34 arms?

    python -I tilecompare.py <x> <y> <label>=<tiles.npz> ...
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

RUNS = 'C:/strehl-scratch/impl/qf-step34/runs'
d17 = tifffile.imread(RUNS + '/s17-def/result.depth.tif').astype(np.float64)
z = np.load('C:/strehl-scratch/impl/qf-review-step34/cells/s17-giv.npz')
subj = (z['L'] > 4 * np.percentile(z['L'], 10)) & ~ndi.binary_dilation(z['PK'] > 0.8, iterations=1)
x, y = int(sys.argv[1]), int(sys.argv[2])
ty, tx = (y - 32) // 128, (x - 32) // 128
sl = (slice(2 + 8 * ty, 10 + 8 * ty), slice(2 + 8 * tx, 10 + 8 * tx))
dd = d17[0][sl][d17[1][sl] > 0]
print('tile (%d, %d): step-17 depth of its cells p10 %.1f p50 %.1f p90 %.1f' % (x, y, *np.percentile(dd, [10, 50, 90])))
for a in sys.argv[3:]:
    lab, p = a.split('=', 1)
    t = np.load(p)
    Pr, Pa, Cx = t['cpref'], t['cparm'], t['ccross']
    have = np.isfinite(Pr[1])
    m1 = np.where(have, (Pa[1] + Pr[1]) / 2, np.nan)
    det = (subj & have & (d17[1] > 0) & (m1 > np.nanpercentile(m1[subj & have], 70)))[sl]
    r = ['B%d p %.3f g %.3f' % (i, Pa[i][sl][det].sum() / Pr[i][sl][det].sum(), Cx[i][sl][det].sum() / Pr[i][sl][det].sum())
         for i in (0, 1)]
    print('  %-14s n %2d  %s' % (lab, det.sum(), '  '.join(r)))

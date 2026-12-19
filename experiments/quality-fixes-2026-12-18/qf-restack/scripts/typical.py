"""qf-restack: choose one place of typical fine detail per picture BEFORE any fresh file exists (rule 57's
"chosen before you look"). The rule, fixed here: on the published HDR export, 256 px tiles; keep the subject's
tiles (median relative luminance at or over the 90th percentile of all tiles' medians) with under 0.5 % of
pixels over reference white (no glints or speculars, so the pair shows detail, not highlights); rank them by the
fine-band energy mean |Y - gauss(Y, 1.5)|; take the tile at the 75th percentile of that ranking (detailed, not the
single most extreme tile). Prints its origin. Two earlier versions were changed before any fresh file existed:
one asked for a median over 0.05 of reference white (no tile on the dark green scarab), one ranked the fine band
over the level (it chose near-black tiles).

    python -I typical.py <pub.npy> [...]
"""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv import pq_to_rel  # noqa: E402

Y2020 = np.array([0.2627, 0.6780, 0.0593], np.float32)
T = 256
for p in sys.argv[1:]:
    a = np.load(p, mmap_mode='r')
    H, W = a.shape[:2]
    rows, meds = [], []
    for ty in range(0, H - T + 1, T):
        strip = pq_to_rel(np.asarray(a[ty:ty + T])) @ Y2020
        for tx in range(0, W - T + 1, T):
            y = strip[:, tx:tx + T]
            med = float(np.median(y))
            meds.append(med)
            if (y > 1.0).mean() >= 0.005 or med <= 0:
                continue
            f = float(np.abs(y - ndi.gaussian_filter(y, 1.5)).mean())
            rows.append((f, tx, ty, med))
    q = float(np.percentile(meds, 90))
    rows = sorted(r for r in rows if r[3] >= q)
    f, tx, ty, med = rows[int(0.75 * (len(rows) - 1))]
    print('%s candidates %d; chosen tile (%d,%d) 256 px, fine band %.5f, median level %.3f' % (
        pathlib.Path(p).name, len(rows), tx, ty, f, med), flush=True)

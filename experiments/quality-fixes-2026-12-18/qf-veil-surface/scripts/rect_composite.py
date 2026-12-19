"""Lane qf-veil-surface, round 2: the criterion's composite on a level-0 rectangle of the same dump, for the
review's deep_profile.py and the hair windows (measure_arm.py), which read level-0 rebuilds.

    python -I rect_composite.py <dump prefix> <rect region> <criterion npz (whole frame)> <out npz>

Levels 0 and 1 of the composite equal today's, so its level-0 change is the EXPAND of the level-1 change (the
criterion npz's diff1, the floor included). Today's level-0 rebuild comes from the rectangle's own coefficients.
Saves today, arm, alpha0 (the whole-frame alpha enlarged 2x, bilinear) and cut0.
"""
import pathlib
import sys

import numpy as np
from scipy.ndimage import zoom

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
sys.path.insert(0, str(HERE))
import dumplib as DL  # noqa: E402
import lowmem  # noqa: E402

prefix, region, zp, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
d = DL.Dump(prefix, region)
z = np.load(zp)
c1w = z['cut1']
diff1, alpha = z['diff1'].astype(np.float64), z['alpha'].astype(np.float64)
today = DL.collapse(d, lowmem.fuse_levels(d))
c0, c1 = d.meta[0]['cut'], d.meta[1]['cut']
# the rectangle's level-1 cut taken from the whole-frame level-1 arrays
ys, xs = c1[1] - c1w[1], c1[0] - c1w[0]
H1, W1 = c1[3] - c1[1], c1[2] - c1[0]
dl1 = diff1[ys:ys + H1, xs:xs + W1]
al1 = alpha[ys:ys + H1, xs:xs + W1]
d0 = DL.expand_cut(dl1, c1, d.meta[1]['level'], c0)
arm = today + np.nan_to_num(d0)
a0 = zoom(al1, 2, order=1)
oy, ox = c0[1] - 2 * c1[1], c0[0] - 2 * c1[0]
a0 = a0[oy:oy + today.shape[0], ox:ox + today.shape[1]]
np.savez_compressed(outp, today=today.astype(np.float32), arm=arm.astype(np.float32), alpha0=a0.astype(np.float32),
                    cut0=np.array(c0))
print('rect', c0, 'alpha>0.5 share', round(float((a0 > 0.5).mean()), 4), 'max |change| rel',
      round(float(np.nanmax(np.abs(d0) / np.maximum(np.abs(today), 1e-9))), 3))

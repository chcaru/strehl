"""The green light of each block's sharp plane (the hunt's map, holes filled from the nearest textured block), for judge.py and leads.py.

    python sharplight.py <rect>
"""
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt

import blocks as B
import fold as F

r = int(sys.argv[1])
R = B.Rect(r)
ix = distance_transform_edt(~B.use_[R.s], return_distances=False, return_indices=True)
k = np.repeat(np.repeat(B.k_[R.s][tuple(ix)].astype(np.int64), 16, 0), 16, 1)
out = None
pas = F.last()[0]
for j in range(len(F.notes(pas))):
    g = F.raw('p%d-f%03d' % (pas, j), r, 13)[F.SLOTS['g']].mean(0).numpy()
    out = g.copy() if out is None else np.where(k == j, g, out)
np.save('C:/strehl-scratch/impl/qf-haze/arms/sharplight-r%d.npy' % r, out)

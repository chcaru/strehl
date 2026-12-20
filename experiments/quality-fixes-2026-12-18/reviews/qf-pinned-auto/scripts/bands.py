"""Unlifted-plane pixels of a partial-lift run, near (<= 10 planes) and far from the lifted planes."""
import sys

import numpy as np

R = np.load(sys.argv[1])
lo, hi = (int(v) for v in sys.argv[2].split('-'))
plane, t = R[:, 0].astype(int), R[:, 1]
un = (plane < lo) | (plane > hi)
dist = np.where(plane < lo, lo - plane, plane - hi)
for name, sel in (('lifted', ~un), ('unlifted <= 10 planes', un & (dist <= 10)), ('unlifted > 10 planes', un & (dist > 10))):
    tt = t[sel]
    print('%-24s n %7d  off %5.1f %%  mixed %5.1f %%  lift %5.1f %%' % (
        name, len(tt), 100 * (tt < 0.1).mean(), 100 * ((tt >= 0.1) & (tt <= 0.9)).mean(), 100 * (tt > 0.9).mean()))

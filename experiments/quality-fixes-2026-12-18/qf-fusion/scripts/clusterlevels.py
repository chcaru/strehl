"""qf-fusion: which pyramid levels make the dragonfly cluster's colour, from a finish dump.

    python -I clusterlevels.py <dump dir> <call> <x y (master px, a 16 px block)>

Per level, the selected merge's contribution minus the plain mean of the frames' coefficients (both collapsed
alone, the lift undone), per channel, white balanced 1.9 : 1 : 1.6, over the block: its spread, and the spread of
its colour part (R - G, B - G). Also the block's hue spread (sd of log2 R/G and B/G) in the selected
reconstruction and in the frames' mean.
"""
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from finishdump import load, mosaic  # noqa: E402

W = 15871.0
WB = np.array([1.9, 1.0, 1.6])
d, call, bx, by = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
m, a = load(d, call)
x0, y0 = m['roi'][0] * 2, m['roi'][1] * 2
sel = (slice(by - y0, by - y0 + 16), slice(bx - x0, bx - x0 + 16))
C = {k: np.stack([mosaic(a[k], c) for c in 'rgb'], -1) for k in ('contrib', 'mean_contrib')}
pre = np.stack([mosaic(a['pre'], c) for c in 'rgb'], -1)[sel] / W * WB
mean = C['mean_contrib'].sum(0)[sel] / W * WB


def hue(x):
    g = np.maximum(x[..., 1], 1e-3)
    return np.stack([np.log2(np.maximum(x[..., 0], 1e-3) / g), np.log2(np.maximum(x[..., 2], 1e-3) / g)], -1)


hp, hm = hue(pre), hue(mean)
print('%s call %d block (%d, %d): selected G/white median %.2f, hue sd %.2f %.2f; frames mean G %.2f, hue sd %.2f '
      '%.2f' % (d, call, bx, by, np.median(pre[..., 1]), hp[..., 0].std(), hp[..., 1].std(), np.median(mean[..., 1]),
                hm[..., 0].std(), hm[..., 1].std()))
dd = (C['contrib'] - C['mean_contrib'])[:, sel[0], sel[1], :] / W * WB
for k in range(dd.shape[0]):
    x = dd[k]
    print('  L%d selected minus mean, sd R %.3f G %.3f B %.3f; sd (R-G) %.3f (B-G) %.3f' % (
        k, x[..., 0].std(), x[..., 1].std(), x[..., 2].std(), (x[..., 0] - x[..., 1]).std(),
        (x[..., 2] - x[..., 1]).std()))

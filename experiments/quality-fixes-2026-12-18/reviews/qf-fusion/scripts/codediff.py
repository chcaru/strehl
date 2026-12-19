"""qf-review-fusion: where two exports of one picture differ (PQ codes), whole frame.

    python -I codediff.py <A> <B> [T]

Per T px tile (256 by default): the mean code of A, the mean signed difference B - A in green, the share of
pixels differing by 4 codes or more. Printed: totals, the share of tiles with a mean shift over 2 codes, and the
tiles most changed; and the mean signed change over the dim part of the picture (A's green code 64..400) against
the bright part (over 600).
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-fusion/ref')
from atlas import load_avif  # noqa: E402

a = load_avif(sys.argv[1]).astype(np.float32)
b = load_avif(sys.argv[2]).astype(np.float32)
T = int(sys.argv[3]) if len(sys.argv) > 3 else 256
d = b - a
dm = np.abs(d).max(-1)
print('px differing by >=4 codes: %d (%.2f %%), >=12: %d; mean signed green %+.3f' % (
    (dm >= 4).sum(), 100 * (dm >= 4).mean(), (dm >= 12).sum(), d[..., 1].mean()))
g = a[..., 1]
for lo, hi in ((64, 400), (400, 600), (600, 1024)):
    m = (g >= lo) & (g < hi)
    if m.any():
        print('  A green %d..%d: %d px, mean signed green %+.3f, share >=4 %.3f' % (
            lo, hi, m.sum(), d[..., 1][m].mean(), (dm[m] >= 4).mean()))
H, W = g.shape
th, tw = H // T, W // T
sh = d[:th * T, :tw * T, 1].reshape(th, T, tw, T).mean(axis=(1, 3))
share = (dm[:th * T, :tw * T] >= 4).reshape(th, T, tw, T).mean(axis=(1, 3))
print('tiles with |mean green shift| > 2 codes: %d of %d' % ((np.abs(sh) > 2).sum(), sh.size))
o = np.argsort(share.ravel())[::-1][:10]
print('most changed tiles: %s' % ' '.join('(%d,%d)%.2f/%+.1f' % ((i % tw) * T, (i // tw) * T, share.ravel()[i],
                                                                sh.ravel()[i]) for i in o))

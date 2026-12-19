"""qf-review-fusion: compare whole-frame speckle maps (wfspeckle.py map) of arms of one capture.

    python -I cmpmaps.py <ref.npz> <arm.npz> [<arm.npz> ...]

Per arm against the reference: the frame's totals (any colour; green), and the 64 px tiles where the count
changes by 40 or more px (about 1 % of a tile): how many go down, how many up, the ten largest each way.
"""
import sys

import numpy as np

ref = np.load(sys.argv[1])
T = int(ref['tile'])
for p in sys.argv[2:]:
    a = np.load(p)
    for key in ('any', 'green'):
        r, b = ref[key].astype(int), a[key].astype(int)
        d = b - r
        down, up = np.argwhere(d <= -40), np.argwhere(d >= 40)
        tw = r.shape[1]
        o = np.argsort(d.ravel())
        print('%s vs %s [%s]: total %d -> %d (%+.1f %%); tiles down by >=40: %d, up by >=40: %d' % (
            p, sys.argv[1], key, r.sum(), b.sum(), 100.0 * (b.sum() - r.sum()) / max(r.sum(), 1), len(down),
            len(up)))
        print('   most down: %s' % ' '.join('(%d,%d)%+d[%d]' % ((i % tw) * T, (i // tw) * T, d.ravel()[i],
                                                                r.ravel()[i]) for i in o[:10]))
        print('   most up:   %s' % ' '.join('(%d,%d)%+d[%d]' % ((i % tw) * T, (i // tw) * T, d.ravel()[i],
                                                                r.ravel()[i]) for i in o[::-1][:10]))

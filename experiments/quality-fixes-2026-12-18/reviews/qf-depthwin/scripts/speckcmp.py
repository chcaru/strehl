"""qf-review-depthwin: line 1c, two wfspeckle.py maps compared tile by tile.

    python -I speckcmp.py <today.npz> <arm.npz>
"""
import sys

import numpy as np

x, y = np.load(sys.argv[1])['any'], np.load(sys.argv[2])['any']
d = y.astype(int) - x.astype(int)
o = np.argsort(d, axis=None)[::-1][:8]
w = d.shape[1]
print('%s -> %s: total any %d -> %d; tiles up by 40 or more %d, down by 40 or more %d; top rises %s' % (
    sys.argv[1], sys.argv[2], x.sum(), y.sum(), (d >= 40).sum(), (d <= -40).sum(),
    ' '.join('(%d,%d)%+d' % (i % w * 64, i // w * 64, d.ravel()[i]) for i in o)))

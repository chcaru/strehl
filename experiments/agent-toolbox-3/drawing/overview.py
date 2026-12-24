"""Orientation: every master at 1/8, each at its own white. python overview.py"""
import numpy as np
from common import MASTERS, W, save, show, small, master
for n, p in MASTERS.items():
    if not p.exists():
        print('missing', n); continue
    s = small(n)
    w = float(np.percentile(s.max(2), 99.3))
    print(n, master(n).shape, master(n).dtype, 'white %.5g' % w, 'median %.4g' % np.median(s))
    save(W / 'look' / ('over-%s.jpg' % n), show(s, w))

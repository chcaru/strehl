"""Print photosite profiles along x (averaged over a few rows of one parity each) for arms.
  python zipper-rows.py x0 x1 y0 y1 <tag> [...]     green, rows y0..y1 averaged separately by row parity"""
import sys

import numpy as np

import period2 as p2

x0, x1, y0, y1 = [int(v) for v in sys.argv[1:5]]
for tag in sys.argv[5:]:
    a = p2.load(tag, (x0, y0, x1, y1))
    print(tag, 'x', x0, '..', x1, ' (first column parity %d)' % (x0 % 2))
    for c, n in ((0, 'R'), (1, 'G'), (2, 'B')):
        for par in (0, 1):
            rows = a[(par - y0) % 2::2, :, c]
            v = rows.mean(0)
            print('  %s y%%2=%d: ' % (n, par) + ' '.join('%6.4f' % t for t in v))
    g = a[..., 1].mean(0)
    d = np.diff(g)
    print('  G steps : ' + ' '.join('%+6.4f' % t for t in d))

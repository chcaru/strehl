"""Question 4: how many plain neighbours does each mapped site have, map by map?   python plain.py MAP.txt ...   (a site with fewer than four is left as it reads)"""
import sys

import numpy as np

import common

RB = [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
GR = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]
for f in sys.argv[1:]:
    x, y, lo, hi, _ = common.sites(f)
    s = set(zip(x.tolist(), y.tolist()))
    n = np.array([8 - sum((a + dx, b + dy) in s for dy, dx in (GR if (a + b) % 2 else RB)) for a, b in zip(x.tolist(), y.tolist())])
    print('%-70s sites %5d, fewest plain neighbours %d, with fewer than four %d' % (f[-70:], len(x), n.min(), (n < 4).sum()))

"""Where a partial-lift master keeps off's value: clusters of changed pixels with t < 0.1, by 64-px tile.

  python -I residual.py <partial-pixels.npy>
"""
import sys
from collections import Counter

import numpy as np

R = np.load(sys.argv[1])
plane, t, y, x = R[:, 0], R[:, 1], R[:, 2].astype(int), R[:, 3].astype(int)
sel = t < 0.1
tiles = Counter(zip((y[sel] // 64) * 64, (x[sel] // 64) * 64))
print('pixels keeping off (t<0.1):', int(sel.sum()))
for (ty, tx), n in tiles.most_common(12):
    m = sel & (y // 64 * 64 == ty) & (x // 64 * 64 == tx)
    print('tile x %d y %d: %d px, planes %d..%d, centre x %d y %d' % (
        tx, ty, n, plane[m].min(), plane[m].max(), x[m].mean(), y[m].mean()))

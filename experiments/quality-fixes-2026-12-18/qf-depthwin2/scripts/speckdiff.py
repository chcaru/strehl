"""qf-depthwin2: line 1c, `wfspeckle.py map` tiles of an arm against today's.

    python -I speckdiff.py <today map.npz> <arm map.npz>

Tiles (64 px) whose any-colour speckle count rose by 40 px or more, listed (the line: none).
"""
import sys

import numpy as np

a, b = np.load(sys.argv[1]), np.load(sys.argv[2])
d = b['any'].astype(int) - a['any'].astype(int)
T = int(a['tile'])
up = np.argwhere(d >= 40)
print('tiles up by 40 px or more: %d; largest rise %d; total today %d arm %d' % (
    len(up), int(d.max()), int(a['any'].sum()), int(b['any'].sum())))
for y, x in up[np.argsort(-d[up[:, 0], up[:, 1]])][:15]:
    print('  (%d, %d): +%d (today %d)' % (x * T, y * T, d[y, x], a['any'][y, x]))

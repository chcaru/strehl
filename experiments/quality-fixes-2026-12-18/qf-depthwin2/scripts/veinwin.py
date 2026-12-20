"""qf-depthwin2: a v1 window's intervals over a block of cells around a place (master px), every level.

    python -I veinwin.py <window dir> x y [radius_cells]

Prints, per level, a grid of lo..hi per cell (open = all frames) over cells (x//16 +- r, y//16 +- r).
"""
import json
import pathlib
import sys

import numpy as np

d = pathlib.Path(sys.argv[1])
x, y = int(sys.argv[2]), int(sys.argv[3])
r = int(sys.argv[4]) if len(sys.argv) > 4 else 2
doc = json.loads((d / 'window.json').read_text())
cw, ch = doc['cells']
arrays = 4 if doc['schema'].endswith('v2') else 2
raw = np.fromfile(d / doc['data'], '<f4').reshape(doc['levels'], arrays, ch, cw)
cx, cy = x // 16, y // 16
print('window %s, place (%d, %d), cell (%d, %d), frames %d' % (d, x, y, cx, cy, len(doc['frames'])))
for k in range(doc['levels']):
    print('level %d' % k)
    for j in range(cy - r, cy + r + 1):
        row = []
        for i in range(cx - r, cx + r + 1):
            lo, hi = raw[k, 0, j, i], raw[k, 1, j, i]
            row.append('  open ' if lo < -1e8 or (lo <= 0 and hi >= len(doc['frames']) - 1)
                       else '%3.0f..%-3.0f' % (lo, hi))
        print('  y%4d ' % j + ' '.join(row))

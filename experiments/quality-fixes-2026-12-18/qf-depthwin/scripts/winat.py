"""qf-depthwin: a window's intervals per level at places given in master px.

    python -I winat.py <window dir> name=x,y [...]
"""
import json
import pathlib
import sys

import numpy as np

d = pathlib.Path(sys.argv[1])
doc = json.loads((d / 'window.json').read_text())
cw, ch = doc['cells']
n = cw * ch
raw = np.fromfile(d / doc['data'], '<f4').reshape(doc['levels'], 2, ch, cw)
for spec in sys.argv[2:]:
    name, xy = spec.split('=')
    x, y = (int(v) for v in xy.split(','))
    cx, cy = min(x // 16, cw - 1), min(y // 16, ch - 1)
    parts = []
    for k in range(doc['levels']):
        lo, hi = raw[k, 0, cy, cx], raw[k, 1, cy, cx]
        parts.append('L%d %s' % (k, 'open' if lo < -1e8 else '%.0f..%.0f' % (lo, hi)))
    print('%-10s (%d,%d) cell (%d,%d): %s' % (name, x, y, cx, cy, ' | '.join(parts)))

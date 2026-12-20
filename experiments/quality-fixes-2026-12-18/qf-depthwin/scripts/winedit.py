"""qf-depthwin: a diagnostic copy of a window with a rectangle opened at chosen levels.

    python -I winedit.py <window dir> <out dir> <x,y,w,h master px> <levels, e.g. 0,1 or all>
"""
import json
import pathlib
import shutil
import sys

import numpy as np

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
x, y, w, h = (int(v) for v in sys.argv[3].split(','))
doc = json.loads((src / 'window.json').read_text())
cw, ch = doc['cells']
raw = np.fromfile(src / doc['data'], '<f4').reshape(doc['levels'], 2, ch, cw).copy()
levels = range(doc['levels']) if sys.argv[4] == 'all' else [int(v) for v in sys.argv[4].split(',')]
sl = (slice(y // 16, -(-(y + h) // 16)), slice(x // 16, -(-(x + w) // 16)))
for k in levels:
    raw[k, 0][sl] = -1.0e9
    raw[k, 1][sl] = 1.0e9
dst.mkdir(parents=True, exist_ok=True)
raw.astype('<f4').tofile(dst / doc['data'])
doc['edited'] = {'from': str(src), 'opened': [x, y, w, h], 'levels': list(levels)}
(dst / 'window.json').write_text(json.dumps(doc, indent=1))
print('opened cells', sl, 'at levels', list(levels))

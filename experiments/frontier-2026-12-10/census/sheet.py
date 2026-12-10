"""Census lane: a sheet of native crops of one picture, one display transform (orientation of the search, the
single crops are the evidence).

  python sheet.py <tag> <src> <stretch> <size> x,y [x,y ...] [name=...]
src: dev | result | master | keyoff. Up to three crops per row, 4 px white gaps, native pixels (no resampling).
"""
import sys, pathlib
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import look
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, src, stretch, size = pos[0], pos[1], float(pos[2]), int(pos[3])
pts = [tuple(int(v) for v in p.split(',')) for p in pos[4:]]
a = look.cache8(tag, src)
tiles = []
for x, y in pts:
    t = np.asarray(a[y:y + size, x:x + size]).astype(np.float32)
    tiles.append(np.clip(t * stretch, 0, 255).astype(np.uint8))
rows = []
for i in range(0, len(tiles), 3):
    row = []
    for t in tiles[i:i + 3]:
        row += [t, np.full((size, 4, 3), 255, np.uint8)]
    r = np.concatenate(row[:-1], axis=1)
    if r.shape[1] < 3 * size + 8:
        r = np.concatenate([r, np.full((size, 3 * size + 8 - r.shape[1], 3), 255, np.uint8)], axis=1)
    rows += [r, np.full((4, r.shape[1], 3), 255, np.uint8)]
img = np.concatenate(rows[:-1], axis=0)
f = pathlib.Path('C:/strehl-scratch/frontier/shared/census') / (kv.get('name') or '%s-%s-sheet-stretch%g-s%d-%s.png' % (tag, src, stretch, size, '_'.join('%d-%d' % p for p in pts)))
Image.fromarray(img).save(f)
print(f)

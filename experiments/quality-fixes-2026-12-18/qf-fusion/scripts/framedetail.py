"""qf-fusion: each frame's level and fine detail at the dragonfly cluster's block, from the per-frame dump.

    python -I framedetail.py <dump dir> <x y (master px, a 16 px block)>

Quad-resolution colour means of the four site planes per colour (camera-native / white); fine detail as the rms
of each plane minus its 3 x 3 box mean over the 8 x 8 quads of the block. The main pass's frames, sorted by green
fine detail.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

W = 15871.0
d = pathlib.Path(sys.argv[1])
bx, by = int(sys.argv[2]), int(sys.argv[3])
L = sorted((json.loads(l) for l in open(d / 'frames.jsonl')), key=lambda l: l['seq'])
main = L[-151:]
assert len({l['index'] for l in main}) == 151
rows = []
for l in main:
    a = np.load(d / l['file'])
    col = {c: np.stack([a[s] for s in sl]).mean(0) / W for c, sl in
           (('r', (0, 6, 8, 10)), ('g', (4, 1, 2, 11)), ('b', (5, 7, 9, 3)))}
    cy, cx = (by - 2 * 1310) // 2, (bx - 2 * 2840) // 2
    blk = (slice(cy, cy + 8), slice(cx, cx + 8))
    e = [float(np.sqrt(((col[c] - ndi.uniform_filter(col[c], 3))[blk] ** 2).mean())) for c in 'rgb']
    rows.append((l['index'], pathlib.Path(l['path']).name, float(col['g'][blk].mean()), float(col['g'][blk].max()),
                 *e))
rows.sort(key=lambda t: -t[5])
print('index file  green mean / max (white) | fine detail rms R G B (white), block (%d, %d)' % (bx, by))
for t in rows[:20]:
    print('  i%3d %s  %.2f / %.2f | %.3f %.3f %.3f' % t)

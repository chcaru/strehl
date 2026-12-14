"""Lane f4-proto: rank 400 px tiles of a render where a near layer may cross detail behind it.

  python nominate.py <tag> [n=16] [sep=4]

Reads the render's depth map (result.depth.tif: page 0 the focus plane per 16 px cell, 0-based frame index;
page 1 its contrast) and the photograph. Per tile: the share of lit cells whose focus differs by `sep` planes
or more from a cell two cells away in any of four directions, both lit (a depth step, the specification's
candidate test from one-peak cells; it cannot see a second peak inside one cell), times the tile's fine
detail. Writes out/<tag>/nominated.json: the top n tiles with their depth range (planes, 1-based).
This only orders the looking; the eye and the two-layer analysis decide.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

ROOT = pathlib.Path('C:/strehl-scratch/impl/f4-proto')
tag = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 16
sep = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
od = ROOT / 'out' / tag
d = tifffile.imread(str(od / 'result.depth.tif'))
z, c = d[0], d[1]
r = tifffile.memmap(str(od / 'result.tiff'), mode='r')
H, W = r.shape[:2]
cell = W // z.shape[1]
small = np.asarray(r[cell // 2::cell, cell // 2::cell, 1], np.float32)[:z.shape[0], :z.shape[1]] / 65535
lit = (small > 0.06) & np.isfinite(z)
step = np.zeros_like(lit)
for dy, dx in ((0, 2), (2, 0), (2, 2), (2, -2)):
    a = z
    b = np.roll(np.roll(z, -dy, 0), -dx, 1)
    lb = np.roll(np.roll(lit, -dy, 0), -dx, 1)
    s = lit & lb & (np.abs(a - b) >= sep)
    step |= s | np.roll(np.roll(s, dy, 0), dx, 1)
T = 400 // cell
rows = []
for ty in range(0, z.shape[0] - T + 1, T // 2):
    for tx in range(0, z.shape[1] - T + 1, T // 2):
        L = lit[ty:ty + T, tx:tx + T]
        if L.mean() < 0.5:
            continue
        S = step[ty:ty + T, tx:tx + T] & L
        tile = np.asarray(r[ty * cell:ty * cell + 400:2, tx * cell:tx * cell + 400:2, 1], np.float32) / 65535
        fine = float(np.abs(tile - ndi.gaussian_filter(tile, 1.5)).mean())
        zz = z[ty:ty + T, tx:tx + T][L]
        rows.append({'x': int(tx * cell), 'y': int(ty * cell), 'size': 400, 'step_share': float(S.mean() / L.mean()),
                     'fine': fine, 'score': float(S.mean() / L.mean() * fine),
                     'plane_lo': int(np.floor(np.percentile(zz, 2))) + 1, 'plane_hi': int(np.ceil(np.percentile(zz, 98))) + 1})
rows.sort(key=lambda t: -t['score'])
# keep tiles that do not overlap a better one by more than half
keep = []
for t in rows:
    if all(abs(t['x'] - k['x']) >= 200 or abs(t['y'] - k['y']) >= 200 for k in keep):
        keep.append(t)
    if len(keep) >= n:
        break
for i, t in enumerate(keep):
    t['name'] = 'n%02d-x%d-y%d' % (i, t['x'], t['y'])
    print(t['name'], 'step %.3f fine %.4f planes %d..%d' % (t['step_share'], t['fine'], t['plane_lo'], t['plane_hi']))
(od / 'nominated.json').write_text(json.dumps(keep, indent=1) + '\n')
print('lit cells', int(lit.sum()), 'step cells', int((step & lit).sum()), 'tiles ranked', len(rows))

"""Lane frame-blur: fb_measure's per-frame values against the reviewer's frames2.jsonl.gz for the same frames, and the
plant path at length 0 against the real path (both must be equal).

  python check_reuse.py <codec exe> <frames2.jsonl.gz> <stack folder> <frame name> [...]
"""
import gzip
import json
import pathlib
import sys

import numpy as np

import fb_measure as fm

codec, ref = sys.argv[1], sys.argv[2]
folder = pathlib.Path(sys.argv[3])
names = sys.argv[4:]
rows = {}
with gzip.open(ref, 'rt') as f:
    for l in f:
        r = json.loads(l)
        if r['stack'] == folder.name and r['frame'] in names:
            rows[r['frame']] = r
fm.TMP.mkdir(parents=True, exist_ok=True)
for n in names:
    _, mine = fm.work((codec, folder / n, 0))
    r = rows[n]
    for k in ('s_mid', 's_hi', 'dir', 'fine'):
        a, b = np.array(mine[k]), np.array(r[k])
        print(n, k, 'shape', a.shape, 'max rel diff %.2e' % float(np.max(np.abs(a - b) / np.maximum(np.abs(b), 1e-30))))
    _, pl = fm.plant_one((codec, folder / n, [0.0], 'box', 1))
    for k in ('sec', 'secf', 'fine', 'clip'):
        a, b = np.array(pl[0][k]), np.array(mine[k])
        print(n, 'plant L=0', k, 'equal' if np.array_equal(a, b) else 'DIFFERENT')

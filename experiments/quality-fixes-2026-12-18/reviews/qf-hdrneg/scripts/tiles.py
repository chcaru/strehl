"""Reviewer qf-review-hdrneg: 320 px tiles where odd is farthest from / nearest
to refY compared with pass (sum over negative pixels over 0.5 nit of
dE ITP(odd, refY) - dE ITP(pass, refY)). usage: tiles.py <name> [floats per record]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
from analyse import D, de, itp  # noqa: E402
import json  # noqa: E402

name = sys.argv[1]
nf = int(sys.argv[2]) if len(sys.argv) > 2 else 21
idx = np.fromfile(D + name + '.idx', dtype=np.uint32)
rec = np.fromfile(D + name + '.rec', dtype=np.float32).reshape(-1, nf).astype(np.float64)
meta = json.load(open(D + name + '.json'))
W, H = meta['width'], meta['height']
neg = (idx & 0x80000000) != 0
i = (idx & 0x7FFFFFFF).astype(np.int64)
lp, lo, ly = rec[:, 6:9], rec[:, 9:12], rec[:, 12:15]
m = neg & ((ly @ np.array([0.2627, 0.6780, 0.0593])) > 0.5)
d = de(itp(lo[m]), itp(ly[m])) - de(itp(lp[m]), itp(ly[m]))
T = 320
tx, ty = (i[m] % W) // T, (i[m] // W) // T
key = ty * (W // T + 1) + tx
score = np.bincount(key, weights=d)
count = np.bincount(key)
order = np.argsort(score)
for lab, sel in (('odd nearer (most)', order[:4]), ('odd farther (most)', order[::-1][:4])):
    for k in sel:
        if count[k] == 0:
            continue
        x, y = (k % (W // T + 1)) * T, (k // (W // T + 1)) * T
        print(f'{name} {lab}: tile x{x} y{y} s{T}: sum {score[k]:.0f}, n {count[k]}, mean {score[k] / count[k]:+.2f}')

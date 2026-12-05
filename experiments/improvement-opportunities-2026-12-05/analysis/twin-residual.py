"""What is left after the similarity in the twin fits: an affine remainder (stretch, shear) and a quadratic one.

  python twin-residual.py <twins.json> <pass label>

Residuals are per 512 px tile (y, x, dy, dx) after the similarity. Reports, per focus position: the rms before
and after adding the anisotropic affine terms and after adding quadratic terms, the stretch (y scale minus
x scale, ppm) and shear (urad). Placebo: the same fit with the tile positions shuffled.
"""
import json
import sys

import numpy as np

t = json.load(open(sys.argv[1]))
p = next(q for q in t['passes'] if q['label'] == sys.argv[2])
H, W = 6336, 9504
rng = np.random.default_rng(3)
print('pass', p['label'], 'minutes', round((p['began_unix'] - t['reference_began_unix']) / 60, 1))
print('%6s %5s %7s %7s %7s %8s %8s | placebo affine quad' % ('pos', 'tiles', 'sim', 'affine', 'quad', 'stretch', 'shear'))
allres = []
for pos, f in zip(t['positions'], p['fits']):
    r = np.array(f['residuals'], float)
    y, x = (r[:, 0] + 256 - H / 2) / 1000, (r[:, 1] + 256 - W / 2) / 1000        # thousands of px
    d = r[:, 2:4]
    def fit(y, x, quad):
        cols = [np.ones_like(y), y, x] + ([y * y, x * y, x * x] if quad else [])
        A = np.stack(cols, 1)
        cy, *_ = np.linalg.lstsq(A, d[:, 0], rcond=None)
        cx, *_ = np.linalg.lstsq(A, d[:, 1], rcond=None)
        res = np.stack([d[:, 0] - A @ cy, d[:, 1] - A @ cx], 1)
        return cy, cx, float(np.sqrt((res ** 2).mean()))
    cy, cx, ra = fit(y, x, False)
    _, _, rq = fit(y, x, True)
    perm = rng.permutation(len(y))
    _, _, pa = fit(y[perm], x[perm], False)
    _, _, pq = fit(y[perm], x[perm], True)
    stretch = (cy[1] - cx[2]) * 1000      # px per 1000 px -> ppm*1000 ; (dy/dy - dx/dx)
    shear = (cy[2] + cx[1]) * 1000
    print('%6d %5d %7.3f %7.3f %7.3f %8.0f %8.0f | %7.3f %7.3f' % (pos, len(y), float(np.sqrt((d ** 2).mean())), ra, rq, stretch, shear, pa, pq))

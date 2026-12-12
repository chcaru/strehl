"""Crop places chosen by rule from today's master alone, before any arm is looked at.

    python -I places_rule.py <master A>

On a 400 px grid of A's green (one cell = one crop): subject cells have a mean above 5 % of the cells'
99.9th percentile mean; fine detail is a 3 x 3 high-pass's rms over the cell's mean.
- bright texture: among subject cells in the top quarter of means, the most fine detail;
- dark, noise-limited: among subject cells in the bottom quarter of means, the cell at the median of fine
  detail (texture, but dim);
- edge: the cell whose 100 px sub-blocks hold both ground (mean under 2 % of the 99.9th percentile) and
  bright subject (over 30 %), with the largest difference between them, other than the two cells above.
Prints "y,x" for each with its figures.
"""
import sys

import numpy as np
import tifffile

a = tifffile.imread(sys.argv[1])
if a.ndim == 3 and a.shape[0] in (3, 4) and a.shape[-1] not in (3, 4):
    a = np.moveaxis(a, 0, -1)
g = a[..., 1].astype(np.float64)
hp = g - 0.25 * (np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1))
S = 400
cells = []
for y in range(S, g.shape[0] - 2 * S, S):
    for x in range(S, g.shape[1] - 2 * S, S):
        c = g[y:y + S, x:x + S]
        sub = c.reshape(4, 100, 4, 100).mean(axis=(1, 3))
        cells.append(dict(y=y, x=x, mean=float(c.mean()), detail=float(hp[y:y + S, x:x + S].std() / max(c.mean(), 1e-12)),
                          lo=float(sub.min()), hi=float(sub.max())))
top = np.percentile([c['mean'] for c in cells], 99.9)
subj = [c for c in cells if c['mean'] > 0.05 * top]
q1, q3 = np.percentile([c['mean'] for c in subj], [25, 75])
bright = max((c for c in subj if c['mean'] >= q3), key=lambda c: c['detail'])
dark = sorted((c for c in subj if c['mean'] <= q1), key=lambda c: c['detail'])
dark = dark[len(dark) // 2]
edges = [c for c in cells if c['lo'] < 0.02 * top and c['hi'] > 0.30 * top and c is not bright and c is not dark]
edge = max(edges, key=lambda c: c['hi'] - c['lo']) if edges else None
for name, c in (('bright', bright), ('dark', dark), ('edge', edge)):
    if c is None:
        print(name, 'none')
    else:
        print('%s %d,%d mean %.4g (of top %.4g) detail %.4g' % (name, c['y'], c['x'], c['mean'], top, c['detail']))

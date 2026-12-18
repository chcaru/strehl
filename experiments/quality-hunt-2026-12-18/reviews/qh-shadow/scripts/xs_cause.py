"""Review of qh-shadow: where the six-group arms lose against their own groups, and why.

    python -I xs_cause.py <xs-tiles.npz> <out.json>

From xs_tiles.py (every master registered onto g8 by a smoothed local shift field). Because the cross-spectrum is
linear, the mean over groups k of cross(g_k, R) is the cross of a LOCALLY registered average of those groups with R.
So, against independent references R = g7 + g8 (sums over tiles, glint-free tiles at 0.5 and at 0.25, textured by
the anchor's 0.06-0.15 band):
  E(X) = sum cross(X, R) / sum cross(g3, R)               (the engine's arm X)
  L(S) = sum mean_{k in S} cross(g_k, R) / sum cross(g3, R) (this review's local average of the same groups)
and E/L per tile binned by the distance from the frame centre, and by the spread of the six groups' own local shifts
(the non-rigid drift the engine's one similarity per group cannot follow). Also the same for the late six with
glints CLIPPED rather than excluded is not possible from stored spectra; the lane's figure is quoted instead.
"""
import json
import sys

import numpy as np

z = np.load(sys.argv[1])
labels = list(z['labels'])
P = {tuple(p): i for i, p in enumerate(z['pairs'])}
cr, mx, mean, yx, sh = z['cr'], z['mx'], z['mean'], z['yx'], z['sh']
L = {k: i for i, k in enumerate(labels)}
bands = [tuple(float(v) for v in b) for b in z['bands']]


def c(a, b):
    i, j = L[a], L[b]
    return cr[:, P[(min(i, j), max(i, j))], :]


R = ['g7', 'g8']


def cR(a):
    return sum(c(a, r) for r in R)


tex = c('g8', 'g8')[:, 0]
base = mean[:, L['g8']] > 0.02
cy, cx = yx[:, 0] + 64 - 3168, yx[:, 1] + 64 - 4752
rad = np.hypot(cy, cx)
res = {'bands': bands}
for G in (0.5, 0.25, None):
    m = base & ((mx.max(1) < G) if G else True)
    m &= tex >= np.median(tex[m])
    key = 'glint-free %s' % G if G else 'with glints'
    d3 = cR('g3')[m].sum(0)
    row = {'tiles': int(m.sum())}
    for name, arm, grp in (('1-6', 'A6', range(1, 7)), ('11-16', 'B6', range(11, 17)), ('3-4', 'A2', (3, 4)),
                           ('13-14', 'B2', (13, 14))):
        loc = np.mean([cR('g%d' % g) for g in grp], 0)
        row['engine %s' % name] = np.round(cR(arm)[m].sum(0) / d3, 3).tolist()
        row['local mean %s' % name] = np.round(loc[m].sum(0) / d3, 3).tolist()
        row['engine / local %s' % name] = np.round(cR(arm)[m].sum(0) / loc[m].sum(0), 3).tolist()
        if arm in ('A6', 'B6'):
            row['engine mean-fold / local %s' % name] = np.round(cR(arm + 'm')[m].sum(0) / loc[m].sum(0), 3).tolist()
            # by radius and by the groups' local shift spread
            ratio_num = cR(arm)[:, 3:5].sum(1)
            ratio_den = loc[:, 3:5].sum(1)
            spread = np.sqrt(np.var(np.stack([sh[:, L['g%d' % g], :] for g in grp]), axis=0).sum(1))
            for lab, q in (('radius px', rad), ('groups shift spread px', spread)):
                qs = np.percentile(q[m], [0, 33, 67, 100])
                bins = []
                for lo, hi in zip(qs[:-1], qs[1:]):
                    b = m & (q >= lo) & (q <= hi)
                    bins.append([round(float(lo), 2), round(float(hi), 2), int(b.sum()),
                                 round(float(ratio_num[b].sum() / ratio_den[b].sum()), 3)])
                row['engine/local 0.30-0.40 by %s, %s' % (lab, name)] = bins
    res[key] = row
    print('==', key, row['tiles'])
    for k, v in row.items():
        if k != 'tiles':
            print('  %-44s %s' % (k, v))
json.dump(res, open(sys.argv[2], 'w'), indent=1)

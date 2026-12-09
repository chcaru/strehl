"""Structure of the in-focus solve's tile residuals against the chosen map (placement lane).

  python resid-structure.py <report dir> <render log.txt>

Per kept tile row r = d - pred (plane px). Prints:
  * rms of r (x, y) by span;
  * spatial coherence: correlation of r between 4-neighbour tiles of the same pair (a smooth field
    correlates; per-tile estimator noise does not);
  * closure: at the same tile, r(i, i+2) against r(i, i+1) + r(i+1, i+2) (real displacements add;
    independent noise does not): regression slope and correlation;
  * frame persistence: correlation of r(i, i+1) with r(i+1, i+2) at the same tile (a per-frame
    misplacement u_{i+1} enters both with opposite sign: negative; a drift in focus: positive);
  * the per-pair mean (rigid part: a similarity error of the pair) against the per-tile remainder.
"""
import csv
import re
import sys
from collections import defaultdict

import numpy as np

rep, logp = sys.argv[1:3]
log = open(logp, errors='replace').read()
use_ladder = 'in-focus map chosen' not in log
tr = list(csv.DictReader(open(f'{rep}/infocus-tracks.csv')))
pre = 'ladder_' if use_ladder else ''
A = np.array([complex(1 + float(r[pre + 'g']), float(r[pre + 'rot'])) for r in tr])
B = np.array([complex(float(r[pre + 'tx']), float(r[pre + 'ty'])) for r in tr])
R = {}
for r in csv.DictReader(open(f'{rep}/infocus-tiles.csv')):
    if r['kept'] != '1':
        continue
    i, j = int(r['i']), int(r['j'])
    p = complex(float(r['px']), float(r['py']))
    d = complex(float(r['dx']), float(r['dy']))
    x = (p - B[i]) / A[i]
    R[(i, j, int(r['tx']), int(r['ty']))] = d - (A[j] * x + B[j] - p)


def corr(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return [float(np.corrcoef(a.real, b.real)[0, 1]), float(np.corrcoef(a.imag, b.imag)[0, 1])]


by_span = defaultdict(list)
for (i, j, tx, ty), v in R.items():
    by_span[j - i].append(v)
print('map', 'ladder' if use_ladder else 'in-focus', 'rows', len(R))
for s in sorted(by_span):
    v = np.array(by_span[s])
    print(f'span {s:2d}: n {len(v):6d} rms x {np.sqrt(np.mean(v.real**2)):.3f} y {np.sqrt(np.mean(v.imag**2)):.3f}  '
          f'median |r| {np.median(np.abs(v)):.3f}')
for s in (1, 2, 4):
    a, b = [], []
    for (i, j, tx, ty), v in R.items():
        if j - i != s:
            continue
        for dx, dy in ((1, 0), (0, 1)):
            w = R.get((i, j, tx + dx, ty + dy))
            if w is not None:
                a.append(v); b.append(w)
    print(f'span {s} neighbour-tile correlation (x, y): {corr(a, b)} over {len(a)} pairs')
    # pair-mean removed
    pm = defaultdict(list)
    for (i, j, tx, ty), v in R.items():
        if j - i == s:
            pm[(i, j)].append(v)
    mean = {k: np.mean(v) for k, v in pm.items() if len(v) >= 4}
    rig = np.array(list(mean.values()))
    loc = np.array([v - mean[(i, j)] for (i, j, tx, ty), v in R.items() if j - i == s and (i, j) in mean])
    print(f'   pair-mean part rms x {np.sqrt(np.mean(rig.real**2)):.3f} y {np.sqrt(np.mean(rig.imag**2)):.3f}; '
          f'remainder rms x {np.sqrt(np.mean(loc.real**2)):.3f} y {np.sqrt(np.mean(loc.imag**2)):.3f}')
    a, b = [], []
    for (i, j, tx, ty), v in R.items():
        if j - i == s and (i, j) in mean:
            for dx, dy in ((1, 0), (0, 1)):
                w = R.get((i, j, tx + dx, ty + dy))
                if w is not None:
                    a.append(v - mean[(i, j)]); b.append(w - mean[(i, j)])
    print(f'   remainder neighbour-tile correlation: {corr(a, b)}')
# closure and persistence
c1, c2, p1, p2 = [], [], [], []
for (i, j, tx, ty), v in R.items():
    if j - i != 2:
        continue
    a = R.get((i, i + 1, tx, ty))
    b = R.get((i + 1, j, tx, ty))  # tile index of frame i+1 differs slightly; ignored (drift << tile)
    if a is not None and b is not None:
        c1.append(v); c2.append(a + b)
for (i, j, tx, ty), v in R.items():
    if j - i != 1:
        continue
    w = R.get((j, j + 1, tx, ty))
    if w is not None:
        p1.append(v); p2.append(w)
c1, c2 = np.array(c1), np.array(c2)
for comp, f in (('x', np.real), ('y', np.imag)):
    sl = np.polyfit(f(c2), f(c1), 1)[0]
    print(f'closure {comp}: r(i,i+2) on r(i,i+1)+r(i+1,i+2): slope {sl:.2f}, corr {np.corrcoef(f(c1), f(c2))[0,1]:.2f}, n {len(c1)}')
print('persistence r(i,i+1) vs r(i+1,i+2) (x, y):', corr(p1, p2), 'n', len(p1))

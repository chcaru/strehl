"""Review of qh-shadow: the repeat-set contradiction (six groups against two through today's engine), re-read per
tile from xs_tiles.py's cross-spectra (green; restoration off in every master; registration by a smoothed local
shift field on 0.02-0.15 cycles/px, never a reported band).

    python -I xs_read.py <xs-tiles.npz> <out.json>

Masters: g8 (anchor), g7, A2 = groups 3-4, B2 = 13-14, A6 = 1-6, B6 = 11-16 (the other reviewer's four arms, default
fold, rebuilt byte-identical), A6m / B6m (the same six, mean fold), and every group alone (g1..g16; g9 and g10 are
the two one-shot fall-backs).
Tile sets: 'with glints' = every tile with the anchor's mean over 0.02; 'glint-free G' = no master of the reading
over G linear green anywhere in the tile or its 24 px margin. Within each, the textured half by the ANCHOR's
0.06-0.15 band power (independent of every arm and of the reported bands).
Readings per band (medians of per-tile ratios, and ratios of sums):
1. Q = cross(A6, B6) / cross(A2, B2), the other reviewer's quantity;
2. the transfer of an arm X relative to an arm Y against independent references R = g7 + g8 (between the two sets):
   T(X)/T(Y) = cross(X, R) / cross(Y, R), for A6/A2, B6/B2, A6m/A2, B6m/B2;
3. each single group against group 3 (R = g7 + g8, both excluded when they are the arm), and the mean over 1-6 and
   over 11-16 of those, to compare with the six-group arms (does averaging lose more than its groups carry?);
4. the residual 'coherence' term Q / [T(A6)/T(A2) x T(B6)/T(B2)]: what is left of Q after the arms' own transfer;
5. the fall-backs: g9 and g10 against their four-shot neighbours g8 and g11 (R = every group except 8-11).
Control: the 0.45-0.50 band (past the optical cutoff, noise only) must read noise around 0 / unstable for every cross.
"""
import json
import sys

import numpy as np

z = np.load(sys.argv[1])
labels = list(z['labels'])
pairs = [tuple(p) for p in z['pairs']]
P = {p: i for i, p in enumerate(pairs)}
bands = [tuple(float(v) for v in b) for b in z['bands']]
cr, mx, mean, yx = z['cr'], z['mx'], z['mean'], z['yx']
L = {k: i for i, k in enumerate(labels)}


def c(a, b):
    i, j = L[a], L[b]
    return cr[:, P[(min(i, j), max(i, j))], :]


def cs(a, refs):
    return sum(c(a, r) for r in refs)


def summarise(num, den, m):
    r = num[m] / den[m]
    return {'n': int(m.sum()), 'median': np.round(np.median(r, 0), 3).tolist(),
            'sum': np.round(num[m].sum(0) / den[m].sum(0), 3).tolist()}


tex = c('g8', 'g8')[:, 0]
base = mean[:, L['g8']] > 0.02
sets = {}
for name, G in (('with glints', None), ('glint-free 0.5', 0.5), ('glint-free 0.25', 0.25)):
    m = base.copy()
    if G is not None:
        m &= mx.max(1) < G
    thr = np.median(tex[m])
    sets[name] = m & (tex >= thr)
res = {'bands': bands, 'tiles': {k: int(v.sum()) for k, v in sets.items()}}
R = ['g7', 'g8']
for name, m in sets.items():
    row = {}
    row['Q six/two (reviewer)'] = summarise(c('A6', 'B6'), c('A2', 'B2'), m)
    for x, y in (('A6', 'A2'), ('B6', 'B2'), ('A6m', 'A2'), ('B6m', 'B2')):
        row['T %s/%s' % (x, y)] = summarise(cs(x, R), cs(y, R), m)
    ta = cs('A6', R)[m] / cs('A2', R)[m]
    tb = cs('B6', R)[m] / cs('B2', R)[m]
    q = c('A6', 'B6')[m] / c('A2', 'B2')[m]
    row['residual Q / (TA x TB)'] = np.round(np.median(q / (ta * tb), 0), 3).tolist()
    singles = {}
    for g in [1, 2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16, 9, 10]:
        singles['g%d' % g] = summarise(cs('g%d' % g, R), cs('g3', R), m)['median']
    row['single groups vs g3 (median)'] = singles
    row['mean of singles 1-6 vs g3'] = np.round(np.mean([singles['g%d' % g] for g in range(1, 7)], 0), 3).tolist()
    row['mean of singles 11-16 vs g3'] = np.round(np.mean([singles['g%d' % g] for g in range(11, 17)], 0), 3).tolist()
    row['A6 vs g3'] = summarise(cs('A6', R), cs('g3', R), m)['median']
    row['B6 vs g3'] = summarise(cs('B6', R), cs('g3', R), m)['median']
    row['A2 vs g3'] = summarise(cs('A2', R), cs('g3', R), m)['median']
    row['B2 vs g3'] = summarise(cs('B2', R), cs('g3', R), m)['median']
    RF = ['g%d' % g for g in (1, 2, 3, 4, 5, 6, 12, 13, 14, 15, 16, 7)]
    RF = [r for r in RF if r not in ('g8', 'g9', 'g10', 'g11')]
    row['fall-back g9 / g8'] = summarise(cs('g9', RF), cs('g8', RF), m)
    row['fall-back g10 / g11'] = summarise(cs('g10', RF), cs('g11', RF), m)
    row['noise: g9 auto - cross / g8 auto - cross (0.30-0.50)'] = None
    res[name] = row
    print('==', name, res['tiles'][name], flush=True)
    for k, v in row.items():
        if isinstance(v, dict) and 'median' in v:
            print('  %-28s median %s  sum %s' % (k, v['median'], v['sum']))
        elif isinstance(v, list):
            print('  %-28s %s' % (k, v))
    print('  singles vs g3:', {k: v[3:5] for k, v in row['single groups vs g3 (median)'].items()})
json.dump(res, open(sys.argv[2], 'w'), indent=1)

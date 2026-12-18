"""Review of qh-shadow: the repeat-set contradiction re-read with the sensor's pixel-tied pattern kept out.

    python -I xs_read2.py <xs-tiles.npz> <stack-tiles.npz> <product depth.tif> <out.json>

A first reading (xs_read.py, xs_cause.py) chose glint-free tiles by the anchor's texture and read crosses with
references shot one to two minutes away. It reported large losses, but its worst tiles are smooth, defocused,
bright areas (seen: crops/rep-engine-vs-local-*): there the cross between single groups at nearly the same sensor
position is carried by the pixel-tied pattern (photo-response non-uniformity grows with level), which the engine's
registration of groups that drifted 0.5-2 px averages away. That is a loss of pattern, not of detail.
This reading keeps the pattern out two ways:
- references from the OTHER end of the 8.8-minute series (the scene drifted 1.2-2.2 px, so a pattern tied to the
  sensor no longer lines up once the scene is registered): for the early arms (groups 1-6, 3-4) R = groups 11-16 alone,
  for the late arms (11-16, 13-14) R = groups 1-6 alone; the other reviewer's own Q = cross(A6, B6) / cross(A2, B2)
  already crosses early with late;
- tiles chosen by what is in focus, not by texture: the product stack's depth map (cu-def's result.depth.tif) puts
  the tile within DEPTH planes of plane 41 (the repeat set's focus), read at the tile's centre moved by the product
  render's local shift onto the anchor (stack-tiles.npz, same tile grid); and, separately, every tile textured by the
  anchor (as before), for comparison.
Readings (sums over tiles; medians in brackets in the JSON): Q; T(A6)/T(A2), T(B6)/T(B2); the engine's six against
the local average of the same six groups (E/L, linear in the crosses); the mean fold the same; glints excluded at
0.5, or not screened.
"""
import json
import os
import sys

import numpy as np
import tifffile

z = np.load(sys.argv[1])
zs = np.load(sys.argv[2])
labels = list(z['labels'])
P = {tuple(p): i for i, p in enumerate(z['pairs'])}
cr, mx, mean, yx = z['cr'], z['mx'], z['mean'], z['yx']
L = {k: i for i, k in enumerate(labels)}
with tifffile.TiffFile(sys.argv[3]) as t:
    focus = t.pages[0].asarray().astype(np.float64)
DEPTH = float(os.environ.get('DEPTH', '4'))

# product shift per tile from stack-tiles (same anchor, same grid)
key = {tuple(v): i for i, v in enumerate(zs['yx'])}
pf = list(zs['labels']).index('pf')
fi = np.full(len(yx), np.nan)
for i, v in enumerate(yx):
    j = key.get(tuple(v))
    if j is None:
        continue
    dy, dx = zs['sh'][j, pf]
    cy = int((v[0] + 64 - dy) // 16)
    cx = int((v[1] + 64 - dx) // 16)
    if 0 <= cy < focus.shape[0] and 0 <= cx < focus.shape[1]:
        fi[i] = focus[cy, cx]


def c(a, b):
    i, j = L[a], L[b]
    return cr[:, P[(min(i, j), max(i, j))], :]


def cS(a, refs):
    return sum(c(a, r) for r in refs)


EARLY = ['g%d' % g for g in range(1, 7)]
LATE = ['g%d' % g for g in range(11, 17)]
tex = c('g8', 'g8')[:, 0]
base = mean[:, L['g8']] > 0.02
res = {'bands': [tuple(float(v) for v in b) for b in z['bands']], 'depth_tolerance_planes': DEPTH}
for sel_name, sel in (('in focus by depth', np.abs(fi - 40) <= DEPTH), ('textured by anchor', None)):
    for gl_name, G in (('glints excluded at 0.5', 0.5), ('glints in', None)):
        m = base.copy()
        if G:
            m &= mx.max(1) < G
        if sel is None:
            m &= tex >= np.median(tex[m])
        else:
            m &= sel
        row = {'tiles': int(m.sum())}

        def ratio(num, den):
            return {'sum': np.round(num[m].sum(0) / den[m].sum(0), 3).tolist(),
                    'median': np.round(np.median(num[m] / den[m], 0), 3).tolist()}

        row['Q = cross(A6,B6)/cross(A2,B2)'] = ratio(c('A6', 'B6'), c('A2', 'B2'))
        row['T(A6)/T(A2), R late'] = ratio(cS('A6', LATE), cS('A2', LATE))
        row['T(B6)/T(B2), R early'] = ratio(cS('B6', EARLY), cS('B2', EARLY))
        locA = np.mean([cS(g, LATE) for g in EARLY], 0)
        locB = np.mean([cS(g, EARLY) for g in LATE], 0)
        row['engine 1-6 / local 1-6, R late'] = ratio(cS('A6', LATE), locA)
        row['engine 11-16 / local 11-16, R early'] = ratio(cS('B6', EARLY), locB)
        row['mean fold 1-6 / local 1-6'] = ratio(cS('A6m', LATE), locA)
        row['mean fold 11-16 / local 11-16'] = ratio(cS('B6m', EARLY), locB)
        locA2 = np.mean([cS(g, LATE) for g in ('g3', 'g4')], 0)
        locB2 = np.mean([cS(g, EARLY) for g in ('g13', 'g14')], 0)
        row['engine 3-4 / local 3-4'] = ratio(cS('A2', LATE), locA2)
        row['engine 13-14 / local 13-14'] = ratio(cS('B2', EARLY), locB2)
        row['local 1-6 / local 3-4'] = ratio(locA, locA2)
        row['local 11-16 / local 13-14'] = ratio(locB, locB2)
        row['fall-back g9 / g8 (R both ends)'] = ratio(cS('g9', EARLY + LATE), cS('g8', EARLY + LATE))
        row['fall-back g10 / g11 (R both ends, 11 excluded)'] = ratio(cS('g10', EARLY + LATE[1:]),
                                                                      cS('g11', EARLY + LATE[1:]))
        name = '%s, %s' % (sel_name, gl_name)
        res[name] = row
        print('==', name, row['tiles'], flush=True)
        for k, v in row.items():
            if k != 'tiles':
                print('  %-46s sum %s' % (k, v['sum'][1:6]))
json.dump(res, open(sys.argv[4], 'w'), indent=1)

"""Review of qh-shadow: the whole stack against its best single group, at the depth of the repeat set's plane.

    python -I stack_read.py <stack-tiles.npz> <product depth.tif> <out.json>

From xs_tiles.py (anchor g8; references R = g7 + g8, repeat-set groups shot about 40 minutes after the product
stack, independent RAWs). Arms (restoration off, the lane's kept masters): pf (the product's 64 base groups), pp41
(plane 41's group alone, the plane the repeat set was shot at), pp40 and pp42 (its neighbours alone), pq3m (planes
40-42, mean fold). Tiles: in focus at plane 41 by the product's depth map (focus index 40 +- DEPTH_TOL, default 1, read at the tile's
centre moved by pf's local shift), textured by the anchor's 0.06-0.15 band (top half), and glint-free at 0.5 / 0.25 or
not screened. E(X) = sum cross(X, R) / sum cross(pp41, R); the local mean of pp40..pp42 is the mean of their crosses.
The references' time distance (40 minutes) lowers every arm alike; only ratios between product arms are read.
"""
import json
import sys

import numpy as np
import tifffile

z = np.load(sys.argv[1])
labels = list(z['labels'])
P = {tuple(p): i for i, p in enumerate(z['pairs'])}
cr, mx, mean, yx, sh = z['cr'], z['mx'], z['mean'], z['yx'], z['sh']
L = {k: i for i, k in enumerate(labels)}
with tifffile.TiffFile(sys.argv[2]) as t:
    focus = t.pages[0].asarray().astype(np.float64)
    con = t.pages[1].asarray().astype(np.float64)


def c(a, b):
    i, j = L[a], L[b]
    return cr[:, P[(min(i, j), max(i, j))], :]


def cR(a):
    return c(a, 'g7') + c(a, 'g8')


py = (yx[:, 0] + 64 - sh[:, L['pf'], 0]).astype(int) // 16
px = (yx[:, 1] + 64 - sh[:, L['pf'], 1]).astype(int) // 16
py = np.clip(py, 0, focus.shape[0] - 1)
px = np.clip(px, 0, focus.shape[1] - 1)
fi = focus[py, px]
tex = c('g8', 'g8')[:, 0]
res = {'bands': [tuple(float(v) for v in b) for b in z['bands']]}
for name, G in (('glint-free 0.5', 0.5), ('glint-free 0.25', 0.25), ('with glints', None)):
    m = (mean[:, L['g8']] > 0.02) & (np.abs(fi - 40) <= float(__import__('os').environ.get('DEPTH_TOL', '1.0')))
    if G:
        m &= mx.max(1) < G
    m &= tex >= np.median(tex[m])
    d = cR('pp41')[m].sum(0)
    loc = (cR('pp40') + cR('pp41') + cR('pp42')) / 3
    row = {'tiles': int(m.sum())}
    for a in ('pf', 'pp40', 'pp42', 'pq3m'):
        row['%s / pp41' % a] = np.round(cR(a)[m].sum(0) / d, 3).tolist()
        row['%s / pp41 (median)' % a] = np.round(np.median(cR(a)[m] / cR('pp41')[m], 0), 3).tolist()
    row['local mean 40-42 / pp41'] = np.round(loc[m].sum(0) / d, 3).tolist()
    row['pq3m / local mean 40-42'] = np.round(cR('pq3m')[m].sum(0) / loc[m].sum(0), 3).tolist()
    row['pf / local mean 40-42'] = np.round(cR('pf')[m].sum(0) / loc[m].sum(0), 3).tolist()
    res[name] = row
    print('==', name, row['tiles'])
    for k, v in row.items():
        if k != 'tiles':
            print('  %-28s %s' % (k, v))
json.dump(res, open(sys.argv[3], 'w'), indent=1)

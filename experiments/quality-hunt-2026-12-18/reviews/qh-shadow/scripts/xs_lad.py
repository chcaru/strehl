"""Review of qh-shadow: the other reviewer's six-against-two quantity with the six-group arms aligned by the ordinary
map (STREHL_ALIGN_TILES=ladder, renders s0106-lad and s1116-lad) instead of today's in-focus map.

    python -I xs_lad.py <xs-lad.npz> <stack-tiles.npz> <product depth.tif>

Q = sum cross(A6, B6) / sum cross(A2, B2) over the tile sets of xs_read2.py (in focus at plane 41 +- 4 planes by the
product's depth map, glints in; and textured by the anchor, glint-free at 0.5), for the in-focus-map arms (today)
and the ordinary-map arms. The two-group arms are today's in both.
"""
import sys

import numpy as np
import tifffile

z = np.load(sys.argv[1])
zs = np.load(sys.argv[2])
lab = list(z['labels'])
P = {tuple(p): i for i, p in enumerate(z['pairs'])}
cr, mx, mean, yx = z['cr'], z['mx'], z['mean'], z['yx']
L = {k: i for i, k in enumerate(lab)}
with tifffile.TiffFile(sys.argv[3]) as t:
    focus = t.pages[0].asarray().astype(float)
key = {tuple(v): i for i, v in enumerate(zs['yx'])}
pf = list(zs['labels']).index('pf')
fi = np.full(len(yx), np.nan)
for i, v in enumerate(yx):
    j = key.get(tuple(v))
    if j is None:
        continue
    dy, dx = zs['sh'][j, pf]
    cy, cx = int((v[0] + 64 - dy) // 16), int((v[1] + 64 - dx) // 16)
    if 0 <= cy < focus.shape[0] and 0 <= cx < focus.shape[1]:
        fi[i] = focus[cy, cx]


def c(a, b):
    i, j = L[a], L[b]
    return cr[:, P[(min(i, j), max(i, j))], :]


tex = c('g8', 'g8')[:, 0]
base = mean[:, L['g8']] > 0.02
print('bands', [tuple(float(v) for v in b) for b in z['bands']][1:6])
for name, m in (('in focus by depth (+-4), glints in', base & (np.abs(fi - 40) <= 4)),
                ('textured by anchor, glint-free 0.5', base & (mx.max(1) < 0.5))):
    if 'anchor' in name:
        m = m & (tex >= np.median(tex[m]))
    q = c('A6', 'B6')[m].sum(0) / c('A2', 'B2')[m].sum(0)
    ql = c('A6lad', 'B6lad')[m].sum(0) / c('A2', 'B2')[m].sum(0)
    print(name, 'tiles', int(m.sum()))
    print('  Q, six-group arms on the in-focus map (today)', np.round(q[1:6], 3).tolist())
    print('  Q, six-group arms on the ordinary map        ', np.round(ql[1:6], 3).tolist())

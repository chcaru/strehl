"""The 24 bars that a sharp plane holds: which go when the blue of the filled rows is written new, plainly and led by green and red? And with the list slid by six rows, which must take none away but by chance."""
from base import *
import json, base, cure_core
C = json.load(open('G:/strehl-work/qf-greenbars/out/movement.json'))['bars']; F0 = base.FILLED.copy(); o = {}
for sh in (0, 6):
    for b in C:
        if not b['has']: continue
        n = NUM.index(b['plane']); p = np.maximum(plane(n), 0); row = sensor(b['plane'], True)[0]; r = np.rint(row).astype(int); k = kind(row, sh); i = np.nonzero(k == 0)[0]; i = i[(i > 3) & (i < WI - 4)]; s = np.where((r[i] + sh) % 2 == 1, -1, 1); x, y = b['x'] - X0, b['y'] - Y0
        for nm, bt in (('plainly', None), ('led', (.76, .08))):
            c = p.copy(); c[..., 2] = cure_core.new(p, i, s, bt); v = np.maximum(c @ M, 1); q = v[..., 1] / np.maximum(v[..., 2], 20); f = max(q[y, x - 1], q[y, x + 1]) if b['way'] == 'upright' else max(q[y - 1, x], q[y + 1, x]); a = o.setdefault((sh, nm, 'on a filled row' if kind(row[x:x + 1])[0] == 0 else 'not'), [0, 0]); a[1] += 1; a[0] += not (q[y, x] / max(f, .02) >= 1.1 and q[y, x] > 1)
for k_, v in o.items(): print('list slid', k_[0], k_[1], ', bars', k_[2], ': gone', v[0], 'of', v[1])

"""The lane's repairs with real light by BOTH neighbouring planes, held against passes 2 and 3 where the reviewer read them.

    python -B twentythree.py <the lane's truth-all.npz> <light.npz>"""
import sys
import numpy as np
T = np.load(sys.argv[1]); r = np.load(sys.argv[2])['rows'].astype(float)
v, new, med, tw, b, a = (T[k].astype(float) for k in ('v', 'new', 'med', 'twin', 'before', 'after'))
var = lambda q: .404 * np.maximum(q, 0) + 1.334 ** 2
sg = np.sqrt(var(med))
L = lambda w: (w - med > 4 * sg) & (w - med > 10)
both = (new != v) & L(b) & L(a)
w = np.where(np.isnan(tw), (b + a) / 2, tw)
def lost(w):
    s = np.sqrt(var(new) + var(w)); return (w - new > 4 * s) & (w - new > .1 * np.maximum(w, 0)) & (w - new > 10)
R = {tuple(q[:4].astype(int)): q for q in r if q[4] == 0}
sub = both & (np.isnan(tw) | L(tw))
for nm, m in (('both planes', both), ('and the twin where there is one', sub)):
    print(nm, 'cases', m.sum(), 'sites', len(set(np.argwhere(m)[:, 0])), 'lit', (m & (med >= 30)).sum(), 'dark', (m & (med < 30)).sum(),
          'lost against the smaller plane', (m & lost(np.minimum(b, a))).sum(), 'against the lane\'s witness', (m & lost(w)).sum())
print('plane shot x y | raw repaired ring | twin before after | passes 2 and 3: light over the ring, ring, distance')
for s, g, m in np.argwhere(both):
    k = R.get((g, m, int(T['x'][s]), int(T['y'][s])))
    x = 'not read' if k is None else 'p2/p3 over ring %.0f %.0f, rings %.0f %.0f, dist %.2f %.2f' % (k[11]-k[12], k[15]-k[16], k[12], k[16], k[13], k[17])
    print('%3d %d %5d %5d | %4.0f %4.0f %4.0f | %4.0f %4.0f %4.0f | %s %s%s' % (g, m+1, T['x'][s], T['y'][s], v[s,g,m], new[s,g,m], med[s,g,m], tw[s,g,m], b[s,g,m], a[s,g,m], x, 'LOST(min plane) ' if lost(np.minimum(b,a))[s,g,m] else '', 'LOST(witness)' if lost(w)[s,g,m] else ''))
print('mine: real light by both passes')
lo = np.minimum(r[:,11]-r[:,12], r[:,15]-r[:,16]); K = r[:,7]-r[:,8]
lev = np.maximum.reduce([r[:,11], r[:,15], r[:,7], r[:,8]]); TT = np.maximum.reduce([np.full(len(r),10.), 4*np.sqrt(var(lev)), .1*lev])
for q in r[(r[:,4]==0) & (r[:,13]<.75) & (r[:,17]<.75) & (lo>=TT)]:
    print('%3d %d %5d %5d | raw %4.0f repaired %4.0f ring %4.0f | p2 %4.0f p3 %4.0f over ring' % (q[0], q[1]+1, q[2], q[3], q[6], q[7], q[8], q[11]-q[12], q[15]-q[16]))

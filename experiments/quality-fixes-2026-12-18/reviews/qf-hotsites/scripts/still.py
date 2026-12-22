"""Question 3, from finder.py's lists: false sites when the picture hardly moves, and what the map misses.

    python -B still.py <finder npz>

Truth for a place: its mean excess in 32 dark frames at 8 s (`dark8-excess.npy`), or being in the map of a whole pass (sites that came on
after the dark frames were taken).
a. One group given eight times: nothing moved. b. The light held in place: the candidates of eight neighbouring planes carried back
by the alignment (to the nearest place of the same colour), so that glints stay and hot sites move. c. Eight neighbouring planes as
they are: a shallow stack. d. Misses by strength."""
import sys

import numpy as np

import rv

z = np.load(sys.argv[1])
dark = np.load(rv.S / 'work' / 'dark8-excess.npy')
P = rv.placements(rv.S / 'maps' / 'p1.warpmap.txt')
key = lambda xy: xy[:, 1].astype(np.int64) * rv.W + xy[:, 0]                       # noqa: E731
known = np.unique(np.concatenate([key(z[p + '_xy']) for p in ('p1', 'p2', 'p3')]))


def verdict(name, xy, o):
    e = dark[xy[:, 1], xy[:, 0]]
    k = np.isin(key(xy), known)
    f = ~k & (e < 3)
    print('%s: %d sites; hot by the dark frames or a whole pass %d; NEITHER %d%s' % (
        name, len(xy), (~f).sum(), f.sum(), '' if not f.any() else ', their levels ' + str(np.sort((o[f, 0] + o[f, 1]) / 2)[::-1][:12].round(0))))
    return f


one = np.tile([1.0, 0, 0, 0], (8, 1))
for k in (0, 30, 52, 76, 106):
    n = 'c_p1_%d' % k
    if n + '_xy' not in z:
        continue
    l = (z[n + '_xy'], z[n + '_es'])
    xy, o, still = rv.recurring([l] * 8, one)
    print('a. plane %d eight times (%d candidates): %d mapped, %d left as still' % (k, len(l[0]), len(xy), still))
for a in (20, 50, 80):
    held, real = [], []
    for k in range(a, a + 8):
        xy, es = z['c_p1_%d_xy' % k], z['c_p1_%d_es' % k]
        real.append((xy, es))
        X, Y = rv.to_ref(P[k], xy[:, 0], xy[:, 1])
        X, Y = rv.from_ref(P[a + 4], X, Y)
        u = 2 * np.rint((X - xy[:, 0]) / 2).astype(int) + xy[:, 0]
        v = 2 * np.rint((Y - xy[:, 1]) / 2).astype(int) + xy[:, 1]
        ok = (u > 2) & (u < rv.W - 3) & (v > 2) & (v < rv.H - 3)
        q = np.c_[u, v][ok].astype(np.uint32)
        _, i = np.unique(key(q), return_index=True)
        held.append((q[i], es[ok][i]))
    # places of the known hot sites are taken out first: what recurs here is light
    for label, scale in (('without the movement test and without the isolation test', None), ('the program', 0.0)):
        xy, o, still = rv.recurring(held, one, 1000.0 if scale is None else 0.0) if scale is not None else (None, None, None)
        if scale is None:
            c = np.concatenate([key(h[0]) for h in held])
            u, n = np.unique(c, return_counts=True)
            print('b. planes %d-%d, light held in place: places lit in 5 or more of 8: %d' % (a, a + 7, (n >= 5).sum()))
        else:
            hot = np.isin(key(xy), known) | (dark[xy[:, 1], xy[:, 0]] >= 3) if len(xy) else np.zeros(0, bool)
            print('   the program with no movement maps %d of them (%d on places that are hot sites anyway), leaves %d' % (len(xy), hot.sum(), still), (o[:, :2].mean(1)[~hot].round(0) if len(xy) else ''))
    xy, o, still = rv.recurring(real, P[a:a + 8])
    f = verdict('c. planes %d-%d as they are' % (a, a + 7), xy, o)
    print('   left as still %d' % still)
    if f.any():
        q = np.array([rv.to_ref(p, xy[f, 0], xy[f, 1]) for p in P[a:a + 8]])
        print('   travel of the false ones', np.hypot(np.ptp(q[:, 0], axis=0), np.ptp(q[:, 1], axis=0)).round(1)[:20], xy[f][:20].tolist())
for p in ('p1', 'p2', 'p3'):
    verdict('whole ' + p, z[p + '_xy'], z[p + '_o'])
m1, m2, m3 = (key(z[p + '_xy']) for p in ('p1', 'p2', 'p3'))
print('p1 & p2 %d, p1 & p3 %d, p2 & p3 %d, all %d' % (np.isin(m1, m2).sum(), np.isin(m1, m3).sum(), np.isin(m2, m3).sum(), (np.isin(m1, m2) & np.isin(m1, m3)).sum()))
print('d. dark excess at 8 s (DN) | sites | in p1 map | in any map')
D = dark.copy()
D[:3] = D[-3:] = 0
D[:, :3] = D[:, -3:] = 0
f = D.ravel()
for lo, hi in ((5, 8), (8, 11), (11, 15), (15, 20), (20, 30), (30, 60), (60, 1e5)):
    i = np.flatnonzero((f >= lo) & (f < hi))
    print('   %5g to %-6g %7d %6d %6d' % (lo, hi, len(i), np.isin(i, m1).sum(), np.isin(i, known).sum()))
print('   control: places with a dark excess of -5 or less (noise alone would be symmetric): %d' % (f <= -5).sum())

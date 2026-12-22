"""qf-hotsites: how many sites the finder reports when nothing is fixed on the sensor.

    python null.py <rule npz> <warp map> <seed> <draws>

The lists of rule.py, group by group, are the engine's candidates (stands out in all four shots). A null keeps each group's
list, its noise, its glints and their density, and breaks only the fixed place: every group's list is moved by an even
number of px of its own (colour kept). `near`: moves of 6 to 40 px, so skin stays over skin and ground over ground. `far`: moves
of up to a quarter of the frame, wrapped. The rule on top: at least five of the eight groups, and the picture moved by 3 px over
the place. A stricter count is printed too. Control: no move gives the engine's own count."""
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import hs
import paths

z = np.load(sys.argv[1])
R, G = z['rows'], z['groups']
P = paths.placements(sys.argv[2])
rng, draws = np.random.default_rng(int(sys.argv[3])), int(sys.argv[4])
g = np.searchsorted(G, R[:, 0].astype(int))
x, y = R[:, 1].astype(np.int64), R[:, 2].astype(np.int64)
keys = sorted(P)
print('candidates by group:', np.bincount(g, minlength=len(G)).tolist())


def count(dx, dy):
    u, v = (x + dx[g]) % hs.W, (y + dy[g]) % hs.H
    k, i, c = np.unique(v * hs.W + u, return_inverse=True, return_counts=True)
    out = []
    for need in range(2, 9):
        q = np.nonzero(c >= need)[0]
        if len(q) and need >= 4:
            sx, sy = k[q] % hs.W, k[q] // hs.W
            X, Y = paths.forward(sx, sy, {keys[j]: P[keys[j]] for j in G}, 1.0)
            seen = np.zeros((len(G), len(k)), bool)
            seen[g, i] = True
            s = seen[:, q]
            X, Y = np.where(s, X, np.nan), np.where(s, Y, np.nan)
            q = q[np.hypot(np.nanmax(X, 0) - np.nanmin(X, 0), np.nanmax(Y, 0) - np.nanmin(Y, 0)) >= 3]
        out.append(len(q))
    return out


z0 = np.zeros(len(G), np.int64)
print('needed                2     3     4     5     6     7     8 of 8 groups')
print('no move        ', *('%5d' % c for c in count(z0, z0)))
for name, lo, hw, hh in (('near', 6, 40, 40), ('far', 40, hs.W // 4, hs.H // 4)):
    T = []
    for _ in range(draws):
        d = [2 * rng.integers(lo // 2, m // 2 + 1, len(G)) * rng.choice([-1, 1], len(G)) for m in (hw, hh)]
        T.append(count(*d))
    T = np.array(T)
    print('%-5s mean      ' % name, *('%5.1f' % c for c in T.mean(0)))
    print('%-5s most      ' % name, *('%5d' % c for c in T.max(0)))

"""Step 1's test of the first idea: does a filled plane that wins a middle size (3 or 4) by the rule show its own fine detail over its TRUE noise at the two finest sizes, at glints and at the veils? Overlap kills it. Then how many planes' weights stand at the ceiling at the glints.
    python -B apart.py"""
from sim import *
top = lambda ev, k: (P[k] * np.log(np.maximum((ev - GATE) / GATE / REF, 1e-30)) >= 80).sum()
for s in ('scarab', 'dragonfly', 'beetle'):
    z = np.load(OUT / ('trace-%s.npz' % s))
    Q, V, kind = list(z['planes']), z['v'], z['kind']
    for kd in ('glint', 'veil', 'purple', 'line'):
        x = []
        for i in np.flatnonzero(kind == kd):
            for k in (3, 4):
                w = z['won'][1][i][k]
                if w >= 0 and V[Q.index(w), i, k, 2] > V[Q.index(w), i, k, 1]:
                    x.append(V[Q.index(w), i, 1, 6])
        if x:
            print(s, kd, '%d filled winners; fine evidence over the true noise, least 5 %% 50 %% 95 %% most:' % len(x), np.percentile(x, [0, 5, 50, 95, 100]).round(1).tolist())
    n = np.flatnonzero(kind == 'glint')
    if len(n):
        for k in (1, 2, 3, 4, 5):
            c = [np.array([top(V[:, i, k, t], k) for i in n]) for t in (6, 5)]
            print('   size %d: glints with two planes or more at the ceiling: today %d, rule %d of %d; planes there %d and %d in the middle, the most evidence %.3g' % (k, (c[0] > 1).sum(), (c[1] > 1).sum(), len(n), np.median(c[0]), np.median(c[1]), V[:, n, k, 5].max()))

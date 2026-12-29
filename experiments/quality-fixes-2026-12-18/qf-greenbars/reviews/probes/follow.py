"""What does the blue of a row follow at small lights? No truth is needed: every plane, blue against the blue two rows to each side (never filled), and which green and red goes with what is left.
A plain row must follow the green and red of its own place. By kind of row."""
from base import *
names = ('green here', 'green 1 along', 'green 1 across', 'green 2 along', 'red here', 'red 1 along', 'red 1 across', 'blue 2 along'); S = {}; Q = {}
for i in range(0, len(NUM), 2):
    p = np.maximum(plane(i), 1); row, col = sensor(NUM[i], True); near = (abs(row - np.rint(row)) < .2)[None, :] & (abs(col - np.rint(col)) < .2)[:, None]; k = kind(row); R, G, B = p[..., 0], p[..., 1], p[..., 2]; l = lambda a, ax, d: (np.roll(a, d, ax) + np.roll(a, -d, ax)) / 2
    BV, GV, RV = l(B, 1, 2), l(G, 1, 2), l(R, 1, 2); c = near & (np.minimum(np.roll(B, 2, 1), np.roll(B, -2, 1)) > 500) & (G > 150) & (np.maximum(B, BV) < 14000); c[:8] = c[-8:] = False; c[:, :8] = c[:, -8:] = False
    lg = lambda a, b, o=40: np.log((a + o) / (b + o)); y = lg(B, BV); X = [lg(G, GV), lg(l(G, 0, 1), GV), lg(l(G, 1, 1), GV), lg(l(G, 0, 2), GV), lg(R, RV), lg(l(R, 0, 1), RV), lg(l(R, 1, 1), RV), lg(l(B, 0, 2), BV)]; bump = lg(G, (l(G, 0, 1) + l(G, 1, 1)) / 2)
    for e in range(3):
        m = c & (k == e)[None, :]; x = np.stack([v[m] for v in X], 1).astype(np.float64); t = y[m].astype(np.float64); wt = 1 / (1 + (t / .5) ** 2 + (x[:, 0] / .5) ** 2)                 # the wildest px count less
        a = S.setdefault((e, i % 4), [np.zeros((8, 8)), np.zeros(8), 0]); a[0] += (x * wt[:, None]).T @ x; a[1] += (x * wt[:, None]).T @ t; a[2] += len(t)
        b = bump[m]; r = t - .0
        for q, (lo, hi) in enumerate(((-9, -.5), (-.5, -.25), (-.25, -.1), (-.1, .1), (.1, .25), (.25, .5), (.5, 9))): v = r[(b > lo) & (b <= hi)]; Q.setdefault((e, q), []).append(v)
for e, nm in enumerate(('filled', 'same rest', 'others')):
    f = [np.linalg.solve(*[S[e, h][g] for g in (0, 1)]) for h in (0, 2)]; a = np.linalg.solve(S[e, 0][0] + S[e, 2][0], S[e, 0][1] + S[e, 2][1]); print(f'{nm:10} {S[e, 0][2] + S[e, 2][2]:8} px:', ', '.join(f'{n} {v:+.2f}({abs(x - y) / 2:.2f})' for n, v, x, y in zip(names, a, *f)))
print('green of this px over the four beside it, in e-folds: blue here over the blue two rows off, middle (px)')
for q, nm in enumerate(('under -.5', '-.5 to -.25', '-.25 to -.1', 'level', '.1 to .25', '.25 to .5', 'over .5')): v = [np.concatenate(Q[e, q]) for e in range(3)]; print(f'{nm:12}', *['%.3f (%d)' % (np.exp(np.median(x)), len(x)) for x in v])
np.save(OUT / 'follow.npy', np.array([np.linalg.solve(S[e, 0][0] + S[e, 2][0], S[e, 0][1] + S[e, 2][1]) for e in range(3)]))

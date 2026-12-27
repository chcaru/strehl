"""One pass over a kept window: for each cell the two neighbouring planes that share most in the 2 to 4 px band; their squares and those of
the planes beside. python -B pairs.py <window>"""
from grid import *
name = sys.argv[1]
w, g = wide(name), Grid(name)
bend, n = J._steady(w), len(w.numbers)
band = lambda v: blur(v, 1.6) - blur(v, 3.2)
share, own, clip = np.full((n - 1, g.n), 0, np.float32), np.zeros((n, g.n), np.float32), np.zeros((n, g.n), np.float32)
prev = None
box = lambda v: cv2.blur(v, (CELL, CELL))[g.y, g.x]
for k in range(n):
    v = J._green(w, k)
    clip[k] = box((v > 15000).astype(np.float32))                              # filled from a shorter exposure
    b = band(bend(v))
    own[k] = box(b * b)
    if prev is not None:
        share[k - 1] = box(b * prev)
    prev = b
pair = share.argmax(0)
want = {'before': pair - 1, 'a': pair, 'b': pair + 1, 'behind': pair + 2}
out = {q: np.zeros((g.n, 64, 64), np.float32) for q in want}
for k in range(n):
    here = {q: np.flatnonzero(np.clip(v, 0, n - 1) == k) for q, v in want.items()}
    if any(len(v) for v in here.values()):
        v = bend(J._green(w, k))
        for q, c in here.items():
            if len(c):
                out[q][c] = g.cut(v, c)
i = np.arange(g.n)
best = share.max(0)
alike = best / np.sqrt(np.maximum(own[pair, i] * own[pair + 1, i], 1e-9))
at = lambda d: np.where((pair + d >= 0) & (pair + d < n - 1), share[np.clip(pair + d, 0, n - 2), i], 0) / np.maximum(best, 1e-9)
np.savez(R / 'out' / f'pairs-{name}.npz', pair=pair, best=best, alike=alike, rim=np.maximum(at(-10), at(10)), clip=clip, X=g.X, Y=g.Y, **{'p_' + q: v for q, v in out.items()})
white = np.random.default_rng(1).standard_normal((800, 800)).astype(np.float32)
print(name, 'cells', g.n, 'planes', n, 'real', int(((best > 9 * band(white).var()) & (alike > .9)).sum()), 'and no rim', int(((best > 9 * band(white).var()) & (alike > .9) & (np.maximum(at(-10), at(10)) < .25)).sum()))

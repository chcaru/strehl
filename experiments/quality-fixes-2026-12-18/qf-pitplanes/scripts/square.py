"""The review's own measure at the six (strength by spread / likeness, a square of 48 px, moved up to a pixel, glints and all), in the new window. Against the eye's plane as there, and against my judge."""
from common import *
import folds, rule
from bench.measure import _fine as fine
def grain(a, q):
    f, g = (fine(np.ascontiguousarray(v[..., 1], np.float32)) for v in (a, q)); f, best = f[8:-8, 8:-8], (-9, 0)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            z = g[8 + i:g.shape[0] - 8 + i, 8 + j:g.shape[1] - 8 + j]; best = max(best, (np.corrcoef(f.ravel(), z.ravel())[0, 1], f.std() / z.std()))
    return '%.2f/%.2f' % best[::-1]
n = 'six'; w = folds.inner(n); O = D / n; C = {a: np.load(O / f'{a}.npy', mmap_mode='r') for a in ('chosen', 'cure')}
print('place, chosen, cure, mine, held out, placebo: against the eye\'s plane; then cure and held out against the judge')
for (x, y), e in rule.SIX.items():
    p = next(q for q in folds.pits(n) if (q['x'], q['y']) == (x, y)); c = lambda a: folds.cut(w, a, p, 32); s = np.s_[32:96, 32:96]; L = {a: c(C[a]) for a in C} | {a: np.load(O / f'{x}-{y}-{a}.npy')[s] for a in ('mine', 'held', 'placebo')}
    q, j = c(w.planes[e]), c(w.planes[p['judge']]); print(f'{x},{y}', *[f'{a} {grain(L[a], q)}' for a in L], '|', grain(L['cure'], j), grain(L['held'], j))

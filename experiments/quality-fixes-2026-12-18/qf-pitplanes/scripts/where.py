"""Where in the review's square does the cure lose? Its 48 px square cut into floor px (my hard mask), glints (over 4 times the floor's light in the judge's shot) and the rest, the rims."""
from common import *
import folds, rule
fine = lambda a: blur(a, .8) - blur(a, 3)
n = 'six'; w = folds.inner(n); O = D / n; cure = np.load(O / 'cure.npy', mmap_mode='r')
for (x, y) in rule.SIX:
    p = next(q for q in folds.pits(n) if (q['x'], q['y']) == (x, y)); s = np.s_[40:88, 40:88]; G = lambda a: np.ascontiguousarray(a[..., 1], 'f4')
    r = G(folds.cut(w, w.planes[p['judge']], p)); c, m = G(folds.cut(w, cure, p)), G(np.load(O / f'{x}-{y}-held.npy')); h = np.load(D / f'mask-{n}-{x}-{y}.npz')['hard']
    gl = r >= 4 * p['dark']; parts = {'floor': h[s], 'rim': (~h & ~gl)[s], 'glint': gl[s]}; F = {k: fine(v)[s] for k, v in (('shot', r), ('cure', c), ('mine', m))}; whole = (F['shot'] ** 2).sum(); out = []
    for k, q in parts.items():
        if q.sum() < 30: out.append(f'{k} -'); continue
        a = {v: F[v][q] - F[v][q].mean() for v in F}; g = a['shot']; f = lambda v: '%.2f/%.2f' % ((a[v] * g).sum() / np.sqrt((a[v]**2).sum() * (g*g).sum()), (a[v] * g).sum() / (g*g).sum())
        out.append(f"{k} {q.sum()} px, {100 * (F['shot'][q]**2).sum() / whole:.0f} % of the shot's drawing: cure {f('cure')} held {f('mine')}")
    print(f'{x},{y}', ' | '.join(out))

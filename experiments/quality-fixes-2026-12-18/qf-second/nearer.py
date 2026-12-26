"""Every cell of the animal, by numbers: is an arm nearer its sharpest shot than `unset` is, or farther?   python -B nearer.py harsh|crossed
Steadied green after a blur of 1.2 px, against the mean of the two shots that share most drawing there; the root mean square over a cell of 40 px, in noises.
Told by numbers only; the worst places go to look.py. It holds the shots' noise for both arms alike. Must fail: `unset` blurred by 1.5 px more."""
from shots import *
c = sys.argv[1]; M = np.linalg.inv(np.load(OUT / f'matrix-{c}.npy').astype('f8')).astype('f4'); an = animal(c); arms = [a for a in have(c) if a != 'unset']; R = {a: [] for a in arms + ['blurred']}
for q, (x0, y0, w) in enumerate(windows(c)):
    z = np.load(OUT / f'shots-{c}-{q}.npz'); E, O = z['E'], z['O']; K = E.argmax(0); ok = (np.take_along_axis(E, K[None], 0)[0] > 3 * float(z['left']) ** 2) & (np.take_along_axis(O, K[None], 0)[0] > .5); h = lambda g: cells(gb(g, 1.2), x0, y0)[0]
    A = h(an[y0:y0 + w.shape[0], x0:x0 + w.shape[1]].astype('f4')); ok &= A.min(-1) > .99; S = np.zeros((*K.shape, 1600), 'f4')
    i0, j0 = int(z['i0']), int(z['j0']); cy = CENTRES[q][1]; yy = (np.arange(K.shape[0]) + i0) * 40 + 20; xx = (np.arange(K.shape[1]) + j0) * 40 + 20; ok &= (np.abs(yy - cy) < 1350)[:, None] & ((np.abs(yy - cy) * 2 <= 2700))[:, None]
    for k in range(len(w.numbers)):
        f = (K == k) | (K == k - 1)
        if (f & ok).any(): S[f] += h(steady(green(w, k)))[f] / 2
    e = lambda g: np.sqrt(((h(g) - S) ** 2).mean(-1)); G = lambda a: steady(np.ascontiguousarray((part(c, a, y0, y0 + w.shape[0], x0, x0 + w.shape[1]) @ M)[..., 1])); u = G('unset'); eu = e(u)
    for a in R:
        d = e(gb(u, 1.5) if a == 'blurred' else G(a)) - eu
        R[a] += [(float(d[i, j]), int(xx[j]), int(yy[i])) for i, j in zip(*np.nonzero(ok))]
    print(c, q, int(ok.sum()), 'cells, unset stands off by', round(float(np.median(eu[ok])), 3), 'noises at the middle', flush=True)
F = {}
for a, v in R.items():
    d = np.array([p[0] for p in v]); print(a, len(d), 'cells: ' + '; '.join(f'by over {t}: nearer {(d < -t).sum()}, farther {(d > t).sum()}' for t in (.25, .5, 1, 2)), '| mean %.4f' % d.mean()); o = []; n = []
    for g, L in ((1, o), (-1, n)):
        for p in sorted(v, reverse=g > 0):
            if g * p[0] > .25 and all(max(abs(p[1] - r[1]), abs(p[2] - r[2])) > 80 for r in L): L.append(p)
            if len(L) == 16: break
    F[a] = dict(farthest=o, nearest=n); print('   farthest:', '; '.join(f'{x},{y} +{e_:.2f}' for e_, x, y in o[:10])); print('   nearest:', '; '.join(f'{x},{y} {e_:.2f}' for e_, x, y in n[:10]))
(OUT / f'nearer-{c}.json').write_text(json.dumps(F))

"""Do the two finest scales take planes out of focus where grain is lost, and is it spread light that wins there?    python -B winners.py      (after judge.py; light) Engine's own choice, no replay.
Cells: lost (kept under 0.7) and fine (0.85 to 1.15). Per half-size px: the plane taken at scales 0 and 1 against the cell's pair: share over 4 planes off, and of those over 4 off, the light there (3 px mean)
over plane A's. Placebo for the light: the plane as far off on the OTHER side of the pair. Spread light of something bright: the px's light in the taken plane is over twice its own."""
import numpy as np
from scipy.ndimage import uniform_filter
import own
for name in ('cy/w0', 'be/w0'):
    j = np.load(own.OUT + 'out/judge-%s.npz' % name.replace('/', '-'))
    W = own.Win(name)
    kept = j['engine today|fine'][0]
    ok = (j['r'] >= .5) & (j['light'] > 5) & (j['pair'] > 1) & (j['pair'] < W.n - 3)
    ok[0], ok[-1], ok[:, 0], ok[:, -1] = [False] * 4
    h = lambda m: np.pad(np.kron(m, np.ones((24, 24), m.dtype)), ((0, 768), (0, 768)))[:W.h // 2, :W.w // 2]      # noqa: E731
    A = h(j['pair'].astype(int))
    sets = {'lost': h(ok & (kept < .7)), 'fine': h(ok & (kept > .85) & (kept < 1.15))}
    t = [np.kron(W.took(k), np.ones((2 ** k,) * 2))[:W.h // 2, :W.w // 2].astype(int) for k in (0, 1)]
    L = [np.zeros(A.shape), np.zeros(A.shape)]
    O, own_ = [np.zeros(A.shape), np.zeros(A.shape)], np.zeros(A.shape)
    for q in range(W.n):
        p = W.plane(q)
        g = uniform_filter((p[4] + p[1] + p[2] + p[11]) / 4, 5)
        own_[A == q] = g[A == q]
        for k in (0, 1):
            L[k][t[k] == q] = g[t[k] == q]
            m = (2 * A + 1 - t[k]).clip(0, W.n - 1) == q
            O[k][m] = g[m]
    for n, s in sets.items():
        for k in (0, 1):
            v = s & (t[k] >= 0)
            off = v & (np.abs(t[k] - A - .5) > 4.5)
            r, o = L[k][off] / own_[off], O[k][off] / own_[off]
            print('%s %s, scale %d: %d px, over 4 planes off %.2f, median %d planes off | light in the taken plane over the right one: median %.2f, over twice %.2f | other side: median %.2f, over twice %.2f' % (
                name, n, k, v.sum(), off.sum() / v.sum(), np.median(np.abs(t[k] - A)[off]), np.median(r), (r > 2).mean(), np.median(o), (o > 2).mean()))

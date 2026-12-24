"""Where do the made edges lie?    python -B steps.py      (after judge.py; light) From the engine's own files, no replay.
A made edge: a px where the fold's light changes by over 2 % a px (Gaussian 0.8 px gradient over the light) and plane A's, B's and the least9's change by under a third of that. For each candidate cause, how
often does it change within 3 px of a made edge, against all judged px, and against made edges when the cause's map is moved by 24 px (placebo). Causes: the plane taken at scale k (engine); the plane that
holds the least value; the border of the px the last clamp set. Then the edges' place against the pyramid's grid: x and y mod 32 px, greatest share of one of 8 bins (0.125 = no grid)."""
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_gradient_magnitude, gaussian_filter
import own
for name in ('be/w0', 'cy/w0', 'cy/w1'):
    try:
        j = np.load(own.OUT + 'out/judge-%s.npz' % name.replace('/', '-'))
    except OSError:
        continue
    l = np.load(own.OUT + 'out/least-%s.npz' % name.replace('/', '-'))
    W = own.Win(name)
    F = l['F'][1]
    g = lambda v: gaussian_gradient_magnitude(v.astype(np.float64), .8) / np.maximum(gaussian_filter(v.astype(np.float64), .8), 3)      # noqa: E731
    H, V = [48 * s for s in j['pair'].shape]
    ok = np.zeros(F.shape, bool)
    cells = (j['r'] >= .5) & (j['light'] > 5)
    ok[:H, :V] = np.kron(cells, np.ones((48, 48), bool))
    ok[:64], ok[-64:], ok[:, :64], ok[:, -64:] = [False] * 4
    # not where the cell reference itself changes plane
    p = np.zeros(F.shape)
    p[:H, :V] = np.kron(j['pair'], np.ones((48, 48)))
    ok &= ~binary_dilation(gaussian_gradient_magnitude(p, .5) > 0, iterations=2)
    a = np.maximum.reduce([g(j['A']), g(j['B']), g(j['near'])])
    f = g(F)
    edge = ok & (f > .02) & (a < f / 3)
    ch = lambda m: (np.abs(np.diff(m.astype(float), axis=0, append=m[-1:])) > 4) | (np.abs(np.diff(m.astype(float), axis=1, append=m[:, -1:])) > 4)      # noqa: E731
    cause = {}
    for k in range(6):
        t = W.took(k)
        cause['scale %d' % k] = ch(np.kron(t, np.ones((2 ** (k + 1),) * 2))[:F.shape[0], :F.shape[1]])
    cause['scale 0 or 1'] = cause['scale 0'] | cause['scale 1']
    cl = F == l['lo'][1]
    cause['least plane'] = ch(l['who'][1])
    cause['clamp border'] = binary_dilation(cl) & binary_dilation(~cl)
    print('%s: %d made edge px of %d; at the least value %.2f of them, of all %.2f' % (name, edge.sum(), ok.sum(), cl[edge].mean(), cl[ok].mean()))
    for n, c in cause.items():
        d = binary_dilation(c, iterations=3)
        m = np.roll(d, 24, 1)
        # only the edges the clamp did not write
        print('    %-13s within 3 px of: made edges %.2f, all px %.2f, edges with the map moved %.2f | edges not written by the clamp %.2f, all such px %.2f' % (n, d[edge].mean(), d[ok].mean(), m[edge].mean(), d[edge & ~cl].mean(), d[ok & ~cl].mean()))
    y, x = np.nonzero(edge)
    print('    grid: greatest share of one of 8 bins of 4 px, across %.3f, down %.3f' % (max(np.bincount((x % 32) // 4, minlength=8)) / len(x), max(np.bincount((y % 32) // 4, minlength=8)) / len(y)))

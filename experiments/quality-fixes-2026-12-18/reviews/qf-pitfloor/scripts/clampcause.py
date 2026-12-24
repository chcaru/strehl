"""Which stage takes the grain: the scales' choice, or the last clamp?    python -B clampcause.py      (after judge.py; light)
The lane's own replay arms (stage/<tag>-first.npz, -edges.npz), scored in DN: the fold's band (0.8 less 3 px, NOT divided by the local light, which is zero or less without the clamp) against the pair's
shared band. 1 = the grain of a single plane is in the picture, whatever the light under it. Cells of 48 px with kept under 0.7 today, where the replay stands for the engine; calm px only (3 px mean of
plane A under twice the cell's median, 4 px off anything brighter), so that no glint carries a figure. holds: share of the cells with grain over 0.7 at r over 0.8.
Placebo: 'elsewhere' = clamp off, moved by one cell. 'light only': a probe and not a remedy: the clamp's correction smoothed by a Gaussian of 4 px before it is added, so that it lifts the light only."""
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter
import own
D = {}
for tag, name, kind in (('cyA', 'cy/w0', 'first'), ('cyB', 'cy/w1', 'edges'), ('beP', 'be/w0', 'edges'), ('beF', 'beF', 'first')):
    j = np.load(own.OUT + 'out/judge-%s.npz' % name.replace('/', '-'))
    S = np.load('G:/strehl-work/qf-pitfloor/stage/%s-%s.npz' % (tag, kind))
    S = {k: (S[k][1, 256:2816, 2048:] if tag == 'beF' else S[k][1]).astype(np.float64) for k in ('device', 'today', 'clamp off', 'rule cf')}
    lo = np.load(own.OUT + 'out/least-%s.npz' % name.replace('/', '-'))['lo'][1]
    S['light only'] = S['clamp off'] + gaussian_filter(S['today'] - S['clamp off'], 4)
    S['elsewhere'] = np.roll(S['clamp off'], 48, 1)
    a, b = own.dog(j['A'], rel=False), own.dog(j['B'], rel=False)
    R, K = j['pair'].shape
    cut = lambda v: v[:R * 48, :K * 48].reshape(R, 48, K, 48)      # noqa: E731
    l3 = gaussian_filter(j['A'].astype(np.float64), 3)
    med = np.median(cut(l3), (1, 3))
    m = ~binary_dilation(l3[:R * 48, :K * 48] > 2 * np.kron(med, np.ones((48, 48))), iterations=4)
    m = np.pad(m, ((0, a.shape[0] - R * 48), (0, a.shape[1] - K * 48))).astype(np.float64)
    n = np.maximum(cut(m).sum((1, 3)), 1)
    c = lambda v: cut(v * m).sum((1, 3)) / n      # noqa: E731
    cov = lambda p, q: c(p * q) - c(p) * c(q)      # noqa: E731
    base = cov(a, b)
    ok = (j['r'] >= .5) & (j['light'] > 5) & (j['pair'] > 1) & (n > 500) & (base / np.sqrt(cov(a, a) * cov(b, b)) > .5)
    ok[:2], ok[-2:], ok[:, :2], ok[:, -2:] = [False] * 4
    same = cut((np.abs(S['today'] - S['device']) > .05 * np.maximum(S['device'], 5)).astype(float)).mean((1, 3)) < .05
    lost = ok & same & (j['engine today|fine'][0] < .7)
    print('%s: %d lost cells | grain in DN: median (25, 75 %%) | r | light over A | holds | px under the least of all planes by over 10 %%' % (tag, lost.sum()))
    for k, v in S.items():
        d = own.dog(v, rel=False)
        s = (cov(d, a) + cov(d, b)) / 2
        g, r = s / base, s / np.sqrt(np.maximum(cov(d, d), 1e-12) * base)
        h = (g > .7) & (r > .8)
        L = (c(v) / c(j['A'].astype(np.float64)))[lost]
        print('   %-11s %5.2f (%5.2f %5.2f) | %5.2f | %5.2f | %.2f | %.3f' % (k, np.median(g[lost]), *np.percentile(g[lost], (25, 75)), np.median(r[lost]), np.median(L), h[lost].mean(), (lo - v > .1 * np.maximum(lo, 5))[80:-80, 80:-80].mean()))
        D.setdefault(k, []).append((h[lost].sum(), lost.sum()))
print('all: ' + ', '.join('%s holds at %d of %d' % (k, sum(q[0] for q in v), sum(q[1] for q in v)) for k, v in D.items()))

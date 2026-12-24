"""What does kept read where there is no fine grain at all? Copies of the plane blurred by 2, 3 and 4 px, and pure noise on the 6 px mean.    python -B zero.py      (after judge.py; light)
And the ground (light under 25 DN, engine files only): today against the haze rule."""
import numpy as np
from scipy.ndimage import gaussian_filter
import own
for n in ('cy-w0', 'be-w0'):
    j = np.load(own.OUT + 'out/judge-%s.npz' % n)
    A, B = j['A'].astype(np.float64), j['B'].astype(np.float64)
    R, K = j['pair'].shape
    c = lambda v: v[:R * 48, :K * 48].reshape(R, 48, K, 48).mean((1, 3))      # noqa: E731
    cov = lambda p, q: c(p * q) - c(p) * c(q)      # noqa: E731
    a, b = own.dog(A), own.dog(B)
    s = cov(a, b)
    ok = (j['r'] >= .5) & (j['light'] > 5) & (j['pair'] > 1)
    ok[0], ok[-1], ok[:, 0], ok[:, -1] = [False] * 4
    rng = np.random.default_rng(4)
    for k, v in {'blur 2': gaussian_filter(B, 2), 'blur 3': gaussian_filter(B, 3), 'blur 4': gaussian_filter(B, 4), 'noise 20 % on the 6 px mean': gaussian_filter(B, 6) * (1 + .2 * gaussian_filter(rng.standard_normal(A.shape), .7) / .39)}.items():
        x = own.dog(v)
        q = cov(x, a) / s
        print(n, '%-28s kept median %.2f, 5 to 95 %% %.2f %.2f, alike %.2f' % (k, np.median(q[ok]), *np.percentile(q[ok], (5, 95)), np.median((q * np.sqrt(s / cov(x, x)))[ok])))
a, r = (np.load(own.OUT + 'out/least-%s-w0.npz' % n)['F'][1] for n in ('cy', 'cyR'))
g = np.zeros(a.shape, bool)
g[80:-80, 80:-80] = gaussian_filter(a, 2)[80:-80, 80:-80] < 25
print('ground, engine, Cyphogastra: %d px; today median %.1f, 99 %% %.1f; haze rule %.1f, %.1f' % (g.sum(), *np.percentile(a[g], (50, 99)), *np.percentile(r[g], (50, 99))))

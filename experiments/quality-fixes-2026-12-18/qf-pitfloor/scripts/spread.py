"""How a small glint spreads in the captured planes: the made stack's one free shape.    python -B spread.py <tag>    light, on the card's host only
The 12 brightest small glints of the window that stand alone. For each, planes d away from its own sharp plane: radius that holds half the light over the ground (level-0 px),
and the steepness of the disc's edge: greatest slope of the ring profile times the radius, over the mean light inside. An even disc blurred little reads high, a bell under 1."""
import sys

import numpy as np
from scipy.ndimage import maximum_filter

import fold

S = fold.opened(sys.argv[1])
G = np.stack([S.raw(j)[[4, 1, 2, 11]].mean(0) for j in range(S.n)])
top, at = G.max(0), G.argmax(0)
pk = (top == maximum_filter(top, 61)) & (at > 25) & (at < S.n - 25)
pk[:40], pk[-40:], pk[:, :40], pk[:, -40:] = 0, 0, 0, 0
P = sorted(((top[y, x], y, x, at[y, x]) for y, x in zip(*np.nonzero(pk))), reverse=True)[:12]
yy, xx = np.mgrid[-24:25, -24:25]
rr = np.hypot(yy, xx).astype(int)
print(sys.argv[1], 'glints', [(round(float(a)), y, x, int(j)) for a, y, x, j in P])
print('planes away: half-light radius px, edge steepness (medians over the glints)')
for d in (0, 4, 8, 12, 16, 20, 24):
    R, E = [], []
    for _, y, x, j in P:
        for q in (j - d, j + d):
            c = G[q, y - 24:y + 25, x - 24:x + 25]
            pr = np.array([c[rr == r].mean() for r in range(24)])
            pr = pr - np.median(pr[18:])
            f = np.cumsum(pr * (2 * np.arange(24) + 1))
            if f[17] <= 0:
                continue
            h = np.interp(.5 * f[17], f[:18], np.arange(18))
            R.append(h)
            E.append(-np.diff(pr[:18]).min() * max(h, 1) / max(pr[:max(int(h), 1)].mean(), 1e-3))
    print('  %3d: %.1f  %.2f' % (d, np.median(R), np.median(E)))

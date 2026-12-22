"""qf-hotsites: the least share of a glint's peak that this lens must put on the ring of same-colour neighbours.

    python share.py

A point of light through a diffraction-limited lens with the cutoffs the restoration measured on beetle pass 1 (R 0.360,
G 0.404, B 0.465 cycles per sensor px, render log), averaged over a photosite (100 % fill). Every position of the point on a
site and round it is tried; only those that stand out in all four shots of a group count (site over the second highest of
its ring in each). Printed: the ring's spread (second highest less second lowest) over the site's excess above the second
lowest, means over the four shots, least value over the positions. Defocus or a larger glint can only raise it."""
import numpy as np
from scipy.special import j1

SHOTS = [(0, 0), (1, 0), (1, -1), (0, -1)]
RB = [(-2, -2), (0, -2), (2, -2), (-2, 0), (2, 0), (-2, 2), (0, 2), (2, 2)]
GREEN = [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)]
sub = (np.arange(8) + .5) / 8 - .5
SX, SY = np.meshgrid(sub, sub)


def psf(x, y, fc):
    v = np.pi * fc * np.hypot(x[..., None, None] + SX, y[..., None, None] + SY) + 1e-9
    return ((2 * j1(v) / v) ** 2).mean((-1, -2))


g = np.arange(-1.5, 1.51, .05)
X, Y = np.meshgrid(g, g)
for name, fc in (('R', .360), ('G', .404), ('B', .465), ('G, cutoff 20 % higher', .485), ('B, cutoff 20 % higher', .558)):
    ok, sp, ex = np.ones(X.shape, bool), 0, 0
    for dx, dy in SHOTS:
        c = psf(X + dx, Y + dy, fc)
        r = np.sort(np.stack([psf(X + dx + a, Y + dy + b, fc) for a, b in (GREEN if name[0] == 'G' else RB)]), 0)
        ok &= c > r[6]
        sp, ex = sp + r[6] - r[1], ex + c - r[1]
    s = np.where(ok, sp / ex, np.inf)
    print('%-24s positions that stand out in all four shots %4d of %d, share: least %.2f, median %.2f' % (
        name, ok.sum(), ok.size, s.min(), np.median(s[ok])))

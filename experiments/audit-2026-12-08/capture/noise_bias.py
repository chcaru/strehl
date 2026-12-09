"""The pair estimator's noise bias: diagonal-neighbour photosites of one member share read noise.

  python noise_bias.py <measure folder> [<measure folder> ...]

In the assembled pair, green_a at a site and green_b one diagonal step away often come from the same
member (a G1 photosite and its G2 diagonal neighbour). If their read noise is correlated (coefficient
rho), the cross-spectrum carries rho * (read variance) * J0(2 pi f sqrt 2) (ring average of a lag of one
diagonal step) that no blur removes. Model per tile and ring, with the injected noise model
(var = g m + r^2, g = 0.404 DN/e, r = 1.334 DN):

    cross / auto = rho * r^2 / (g m + r^2) * J0(2 pi f sqrt 2)          (+ any real signal)

rho is fitted on tiles of the darkest tenth of every group (level under 60 DN) in rings 0.30-0.50,
where the ground's faint veil carries nothing. Control: a placebo with green_b one tile away reads
cross/auto within +-0.02 (probe_ground.py), so the term is not an artefact of the transform.
Then the bias of each band is predicted for any tile level, as a fraction of that tile's noise power.
"""
import pathlib
import sys

import numpy as np
from scipy import special

import bands
import common

g, r2 = common.GAIN_DN_PER_E, common.READ_DN ** 2
f = bands.PROFILE_EDGES[:-1] + 0.01
J = special.j0(2 * np.pi * f * np.sqrt(2))
hi = f >= 0.30
for folder in sys.argv[1:]:
    xs, ys = [], []
    for p in sorted(pathlib.Path(folder).glob('[0-9][0-9][0-9][0-9].npz')):
        d = np.load(p)
        lv = d['pair_level']
        dark = (lv < np.percentile(lv, 10)) & (lv < 60) & (lv > 0.5)
        if not dark.any():
            continue
        ca = d['pair_prof_cross'][dark] / d['pair_prof_auto'][dark]          # n, rings
        w = r2 / (g * lv[dark] + r2)
        xs.append((w[:, None] * J[None, :])[:, hi].ravel())
        ys.append(ca[:, hi].ravel())
    x, y = np.concatenate(xs), np.concatenate(ys)
    rho = float((x * y).sum() / (x * x).sum())
    # bootstrap by blocks of rings
    rng = np.random.default_rng(1)
    bs = []
    for _ in range(200):
        s = rng.integers(0, len(x), len(x))
        bs.append((x[s] * y[s]).sum() / (x[s] * x[s]).sum())
    print(folder, 'dark tile-rings', len(x), 'rho', round(rho, 3), '+-', round(float(np.std(bs)), 3))
    s = bands._setup(256, 1.0)
    for m in (3, 30, 100, 300, 1000, 3000):
        w = r2 / (g * m + r2)
        out = []
        for b, (lo, hi_) in enumerate(bands.BANDS):
            sel = (f >= lo) & (f < hi_)
            out.append(round(float(rho * w * J[sel].mean()), 4))
        print('  level %5d DN: predicted cross bias / noise power, B1 B2 B3:' % m, out)

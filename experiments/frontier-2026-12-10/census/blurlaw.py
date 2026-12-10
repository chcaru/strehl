"""Census lane, part 2: the blur law from a step or a line at one depth, on across-edge profiles (edge.py).

  python blurlaw.py <name> lo=150 hi=245 [ref=auto] [rmax=45]

Over the window lo..hi of signed distance, every plane's profile is fitted as the sharpest plane's profile
convolved with the line-spread of a kernel of radius r: the geometric disc (l(t) = 2 sqrt(r^2 - t^2) / (pi r^2)),
a Gaussian of the same second moment (sigma = r/2), and an annulus-weighted disc is not tried. Gain and offset are
free per plane (printed; they should stay near 1 and 0). Prints r per plane for both kernels with the rms
residual in units of the step height, then the line r = c |k - k0| fitted to the disc radii (both sides
separately and together) and the mean residual ratio Gaussian / disc.

How it can be fooled: the reference plane has its own blur (the in-focus point spread and any residual
defocus), so r is the radius *added* to it, biased low near focus; planes within two of the reference are left
out of the line fit. A step whose two sides sit at different depths is not a blur-law probe.
"""
import pathlib
import sys

import numpy as np

SCR = pathlib.Path('C:/strehl-scratch/frontier/census')


def lsf_disc(r):
    if r < 0.05:
        return np.array([1.0])
    n = int(np.ceil(r)) + 1
    t = np.arange(-n, n + 1, dtype=float)
    # integrate the semi-ellipse over each 1 px bin (sub-sampled) so small radii stay normalised
    sub = (np.arange(16) + 0.5) / 16 - 0.5
    v = np.sqrt(np.clip(r * r - (t[:, None] + sub[None, :]) ** 2, 0, None)).mean(axis=1)
    return v / v.sum()


def lsf_gauss(r):
    s = r / 2
    if s < 0.05:
        return np.array([1.0])
    n = int(np.ceil(4 * s)) + 1
    t = np.arange(-n, n + 1, dtype=float)
    v = np.exp(-0.5 * (t / s) ** 2)
    return v / v.sum()


def fit(ref, obs, sel, lsf, rgrid):
    best = None
    for r in rgrid:
        k = lsf(r)
        m = np.convolve(np.pad(ref, len(k) // 2, mode='edge'), k, mode='valid')[sel]
        A = np.stack([m, np.ones_like(m)], axis=1)
        coef, *_ = np.linalg.lstsq(A, obs[sel], rcond=None)
        e = np.sqrt(((A @ coef - obs[sel]) ** 2).mean())
        if best is None or e < best[0]:
            best = (e, r, coef[0], coef[1])
    return best


if __name__ == '__main__':
    pos = [s for s in sys.argv[1:] if '=' not in s]
    kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
    z = np.load(SCR / 'stacks' / (pos[0] + '-profiles.npz'))
    d, planes, prof = z['d'], z['planes'].tolist(), z['prof']
    lo, hi = int(kv.get('lo', 150)), int(kv.get('hi', 245))
    sel = (d >= lo) & (d <= hi)
    steep = [np.abs(np.diff(p[sel])).max() for p in prof]
    ref_i = planes.index(int(kv['ref'])) if kv.get('ref', 'auto') != 'auto' else int(np.argmax(steep))
    ref = prof[ref_i]
    height = np.ptp(ref[sel])
    rgrid = np.arange(0, float(kv.get('rmax', 45)) + 0.01, 0.25)
    print('reference plane', planes[ref_i], 'window', lo, hi, 'height of the feature %.4g' % height)
    rows = []
    for i, k in enumerate(planes):
        e1, r1, a1, b1 = fit(ref, prof[i], sel, lsf_disc, rgrid)
        e2, r2, a2, b2 = fit(ref, prof[i], sel, lsf_gauss, rgrid)
        rows.append((k, r1, e1 / height, a1, b1 / height, r2, e2 / height))
        print('plane %3d  disc r %5.2f resid %.4f gain %.3f offset %+.3f | gaussian r %5.2f resid %.4f' % rows[-1])
    rows = np.array(rows)
    k0 = planes[ref_i]
    far = np.abs(rows[:, 0] - k0) > 2
    for name, s in (('below', far & (rows[:, 0] < k0)), ('above', far & (rows[:, 0] > k0)), ('both', far)):
        if s.sum() >= 3:
            A = np.stack([np.abs(rows[s, 0] - k0), np.ones(s.sum())], axis=1)
            c, *_ = np.linalg.lstsq(A, rows[s, 1], rcond=None)
            print('%-5s r = %.3f px per plane x |k - %d| %+.2f px ; rms scatter %.2f px' % (name, c[0], k0, c[1], np.sqrt(((A @ c - rows[s, 1]) ** 2).mean())))
    big = far & (rows[:, 1] > 4)
    print('planes with r > 4 px: mean residual disc %.4f gaussian %.4f (ratio %.2f)' % (rows[big, 2].mean(), rows[big, 6].mean(), rows[big, 6].mean() / rows[big, 2].mean()))

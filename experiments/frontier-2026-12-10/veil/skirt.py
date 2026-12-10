"""Veil lane: the skirt kernel from glints.py's rings.

  python skirt.py <glints.npz> [<glints.npz> ...] [--m2 1.6] [--iso 0.25] [--colour 1] [--json out.json] [--planted]

Model per ring k and glint i (ring statistic: median, robust to neighbouring glints):

    ring_i(k) - ring_i(reference) = a(k) + K(k) * E_i

E_i the glint's core energy (DN summed over r <= 3 px), the reference the outermost ring (80-112
px). K(k) is the lens's skirt per px per unit core energy (it follows the glint's energy); a(k) is
what surrounds a glint whatever its energy (the lit bead, the body's texture). Fitted by iterated
reweighted least squares (Huber) over glints that are in focus (core second moment under --m2
px^2), isolated (neighbours within 40 px hold under --iso of its energy) and whose reference ring
is on lit body. Printed beside it: the diffraction skirt of a perfect circular aperture,
PSF(r) = lambda N / (pi^3 r^3) per px for unit energy, at N_eff given by --neff, as a fraction of
the core energy (the core holds 1 - 0.374 * lambdaN / 3 of the total at r <= 3 px for that lens).
"""
import argparse
import json

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('npz', nargs='+')
ap.add_argument('--m2', type=float, default=1.6)
ap.add_argument('--iso', type=float, default=0.25)
ap.add_argument('--colour', type=int, default=1)
ap.add_argument('--neff', type=float, default=13.1)
ap.add_argument('--json')
ap.add_argument('--planted', action='store_true')
ap.add_argument('--emin', type=float, default=0.0)
ap.add_argument('--stat', default='meds')
a = ap.parse_args()

_zs = [np.load(f) for f in a.npz]
edges = _zs[0]['edges']
z = {k: np.concatenate([q[k] for q in _zs]) for k in ('e', 'm2', 'meds', 'means', 'planted', 'n40', 'n112', 'bg', 'peak')}
c = a.colour
e = z['planted'] if a.planted else z['e'][:, c]
m2 = z['m2']
ring = z[a.stat][:, c, :]
ref = ring[:, -1]
sel = (m2 < a.m2) & (e > a.emin) & np.isfinite(ref)
if not a.planted:
    sel &= (z['n40'] < a.iso * np.maximum(z['e'][:, 1], 1e-6))
print('glints %d, selected %d; E (colour %d) percentiles 5/50/95: %s; m2 median %.2f; ref ring median %.1f DN'
      % (len(e), sel.sum(), c, np.round(np.percentile(e[sel], [5, 50, 95]), 0), np.median(m2[sel]), np.median(ref[sel])))
lam = {0: 0.60, 1: 0.53, 2: 0.46}[c]
lamN = lam * a.neff / 3.76
rows = []
print('ring px        n   a (DN)    K (per px per E)   K*area (share of E)   diffraction share   a/ref')
for k in range(len(edges) - 2):
    y = (ring[:, k] - ref)[sel]
    x = e[sel]
    ok = np.isfinite(y)
    y, x = y[ok], x[ok]
    w = np.ones_like(y)
    for _ in range(12):
        A = np.stack([np.ones_like(x), x], 1) * w[:, None]
        coef, *_ = np.linalg.lstsq(A, y * w, rcond=None)
        res = y - (coef[0] + coef[1] * x)
        s = 1.4826 * np.median(np.abs(res)) + 1e-9
        w = np.sqrt(np.minimum(1.0, 1.345 * s / np.maximum(np.abs(res), 1e-12)))
    # bootstrap interval of K
    rng = np.random.default_rng(3)
    ks = []
    for _ in range(100):
        ii = rng.integers(0, len(x), len(x))
        A = np.stack([np.ones(len(ii)), x[ii]], 1) * w[ii, None]
        cf, *_ = np.linalg.lstsq(A, y[ii] * w[ii], rcond=None)
        ks.append(cf[1])
    lo, hi = np.percentile(ks, [5, 95])
    r0, r1 = edges[k], edges[k + 1]
    area = np.pi * (r1 ** 2 - r0 ** 2)
    rm = 0.5 * (r0 + r1)
    # diffraction: energy between r0 and r1 = 0.374 * lamN_px... 2 pi * lamN / pi^3 * (1/r0 - 1/r1)
    diff = 2 * lamN / np.pi ** 2 * (1 / max(r0, 1.0) - 1 / r1) if r0 >= 2.5 else float('nan')
    print('%5.1f-%5.1f %5d  %8.2f   %+.3e [%+.2e,%+.2e]   %+.4f   %.4f   %+.3f'
          % (r0, r1, len(x), coef[0], coef[1], lo, hi, coef[1] * area, diff, coef[0] / np.median(ref[sel])))
    rows.append({'r0': float(r0), 'r1': float(r1), 'n': int(len(x)), 'a': float(coef[0]), 'K': float(coef[1]),
                 'K_lo': float(lo), 'K_hi': float(hi), 'share': float(coef[1] * area), 'diffraction_share': float(diff)})
if a.json:
    json.dump({'npz': a.npz, 'colour': c, 'm2': a.m2, 'iso': a.iso, 'selected': int(sel.sum()), 'rows': rows}, open(a.json, 'w'), indent=1)

"""Lane qh-shadow, tests 3 and 4: fit the through-focus curves of focus_tf.py.

    python focus_fit.py <tf.npz> <out.json> [step_units]

Per 64-lattice-px tile (128 sensor px), lattice (R, G1, G2, B) and band (B1, B2): a Gaussian in plane index plus a
floor, E(k) = A exp(-4 ln2 (k - z0)^2 / W^2) + C (W the power FWHM in planes), fitted by least squares on the
planes within 2.5 W of the peak. A tile counts when green's B2 peak (G1 and G2 summed) stands at least MINR (default 8) times
over its own 10th percentile through focus and lies at least 3 planes inside the run, and every fit converged with 1 < W < 40. Reported: the
offsets z0(R) - z0(G1), z0(B) - z0(G1) and the null z0(G2) - z0(G1), in planes and units, median and 16-84 %;
green's widths; red's offset in units of green's B2 width (the F3 reopen measure, fold.md: d / W_G,B2); red's
band power kept at green's focus, exp(-4 ln2 d^2 / W_R^2), median and 10th percentile; and, for the Gaussian law
itself, the fit's relative residual and a two-sided fit's left/right width ratio on green B1. Also by field radius.
"""
import json
import sys

import numpy as np
from scipy.optimize import curve_fit

d = np.load(sys.argv[1])
out = sys.argv[2]
step = float(sys.argv[3]) if len(sys.argv) > 3 else 17.0
MINR = float(sys.argv[4]) if len(sys.argv) > 4 else 8.0  # green B2 peak over its 10th percentile
E, L = d['E'].astype(np.float64), d['L'].astype(np.float64)
n, nc, nb, th, tw = E.shape
BANDS = [str(b) for b in d['bands']]
k = np.arange(n, dtype=float)
LN = 4 * np.log(2)


def g(x, A, z0, W, C):
    return A * np.exp(-LN * (x - z0) ** 2 / W ** 2) + C


def g2(x, A, z0, Wl, Wr, C):
    W = np.where(x < z0, Wl, Wr)
    return A * np.exp(-LN * (x - z0) ** 2 / W ** 2) + C


def fit(y):
    i = int(np.argmax(y))
    A0 = y[i] - np.median(y)
    if A0 <= 0:
        return None
    half = y > np.median(y) + A0 / 2
    W0 = max(2.0, float(half.sum()))
    try:
        p, _ = curve_fit(g, k, y, p0=[A0, i, W0, np.median(y)], maxfev=4000)
    except Exception:
        return None
    A, z0, W, C = p
    W = abs(W)
    if not (1 < W < 40 and A > 0 and 0 <= z0 <= n - 1):
        return None
    m = np.abs(k - z0) < 2.5 * W
    if m.sum() < 5:
        return None
    try:
        p, _ = curve_fit(g, k[m], y[m], p0=[A, z0, W, C], maxfev=4000)
    except Exception:
        return None
    A, z0, W, C = p
    W = abs(W)
    if not (1 < W < 40 and A > 0):
        return None
    res = y[m] - g(k[m], A, z0, W, C)
    return dict(A=A, z0=z0, W=W, C=C, rel=float(np.sqrt((res ** 2).mean()) / A))


rows = []
for ty in range(th):
    for tx in range(tw):
        gsum = E[:, 1, 1, ty, tx] + E[:, 2, 1, ty, tx]
        i = int(np.argmax(gsum))
        floor = np.percentile(gsum, 10)
        if not (3 <= i <= n - 4) or gsum[i] < MINR * max(floor, 1e-9) or gsum[i] <= 0:
            continue
        r = dict(ty=ty, tx=tx, level_g=float(L[:, 1, ty, tx].mean()))
        ok = True
        for ci, c in enumerate(('R', 'G1', 'G2', 'B')):
            for bi, b in enumerate(BANDS):
                f = fit(E[:, ci, bi, ty, tx])
                if f is None:
                    ok = False
                    break
                r[c + b] = f
            if not ok:
                break
        if not ok:
            continue
        y = E[:, 1, 0, ty, tx] + E[:, 2, 0, ty, tx]
        try:
            f = r['G1B1']
            p, _ = curve_fit(g2, k, y, p0=[2 * f['A'], f['z0'], f['W'], f['W'], 2 * f['C']], maxfev=4000)
            r['lr'] = float(abs(p[2]) / abs(p[3]))
        except Exception:
            r['lr'] = float('nan')
        rows.append(r)


def q(v, ps=(16, 50, 84)):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return [round(float(np.percentile(v, p)), 3) for p in ps] if len(v) else None


res = dict(tiles=len(rows), step_units=step, planes=int(n))
for b in BANDS:
    for c in ('R', 'B', 'G2'):
        dz = [r[c + b]['z0'] - r['G1' + b]['z0'] for r in rows]
        res['d_%s_%s_planes' % (c, b)] = q(dz)
        res['d_%s_%s_units' % (c, b)] = [round(v * step, 1) for v in q(dz)]
    res['W_G_%s_planes' % b] = q([r['G1' + b]['W'] for r in rows])
    res['W_R_%s_planes' % b] = q([r['R' + b]['W'] for r in rows])
    res['W_B_%s_planes' % b] = q([r['B' + b]['W'] for r in rows])
    res['fit_rel_residual_G1_%s' % b] = q([r['G1' + b]['rel'] for r in rows])
dR = np.array([r['RB2']['z0'] - r['G1B2']['z0'] for r in rows])
WG2 = np.array([r['G1B2']['W'] for r in rows])
res['red_offset_in_green_B2_widths'] = q(dR / WG2)
for b in BANDS:
    res['red_offset_in_green_%s_widths' % b] = q(np.array([r['R' + b]['z0'] - r['G1' + b]['z0'] for r in rows]) /
                                                  np.array([r['G1' + b]['W'] for r in rows]))
for b in BANDS:
    for c in ('R', 'B'):
        dz = np.array([r[c + b]['z0'] - r['G1' + b]['z0'] for r in rows])
        Wc = np.array([r[c + b]['W'] for r in rows])
        kept = np.exp(-LN * dz ** 2 / Wc ** 2)
        res['kept_%s_%s_p10_p50' % (c, b)] = q(kept, (10, 50))
res['green_B1_left_over_right_width'] = q([r['lr'] for r in rows])
# by field radius (tile centre, lattice px from the centre, normalised to the half-diagonal)
cy, cx = th / 2, tw / 2
rad = np.array([np.hypot(r['ty'] + 0.5 - cy, r['tx'] + 0.5 - cx) / np.hypot(cy, cx) for r in rows])
for lo, hi in ((0, 0.33), (0.33, 0.66), (0.66, 1.01)):
    m = (rad >= lo) & (rad < hi)
    if m.sum() >= 5:
        res['d_R_B2_planes_radius_%.2f_%.2f' % (lo, hi)] = [int(m.sum())] + q(dR[m])
print(json.dumps(res, indent=1))
with open(out, 'w') as f:
    json.dump(dict(summary=res, rows=rows), f)

"""Through-focus contrast by aperture, fitted over the whole sweep, from the spectra of aperture-sharpness.py.

  python aperture-sharpness-stack.py <powers.npz> <out.json> <wide-open label a> <wide-open label b> <label:f> ...

aperture-sharpness.py compares arms tile by tile at the peak of three adjacent focus positions. On
this subject that reads noise: the through-focus peak of the 0.06-0.15 cycles/px band is about 60
lens units wide and the positions are 5 units apart, so three adjacent points carry almost no
curvature, a tile's "best focus" moved by 14 to 20 units between two identical sweeps, and the
"width" it printed (13 units) was the noise's. This script fits each tile's whole 21-point curve.

Per tile and arm the cross power of the 0.06-0.15 cycles/px band against focus is fitted with
A exp(-(z - z0)^2 / (2 s^2)) on a grid (z0 in 1-unit steps from 30 units outside the sweep, s from 10
to 80 units, A linear). Tiles are used where BOTH wide-open sweeps give a fit that explains 60 % of
the curve's variance with the peak at least 10 units inside the sweep, a width off the grid's ends
and a cross/auto share over 0.1. The selection never looks at a stopped-down arm.

Then, per ring of spatial frequency, each arm's peak power is fitted with its own width at the arm's
own z0. Reported for every arm against the mean of the two wide-open sweeps: amplitude ratio per
ring (square root of the power ratio; the ratio of sums over tiles with a bootstrap error over tiles,
and the median of the per-tile ratios), the shift of best focus and the ratio of the widths. The
second wide-open sweep against the first is the control: amplitude 1.0, shift = the focus creep over
the minutes between them, width ratio 1.0. Beside each amplitude ratio: what diffraction alone would
give (N = 13.1 at f/5.6, 0.55 um).

What can fool it: for a stopped-down arm the peak is wider than the sweep, so its z0 and s are less
well fixed than its height; tiles whose stopped-down peak falls outside the sweep are left out of
that arm, which favours tiles focused mid-sweep in every arm alike. Glints inside the body texture
keep more of their light stopped down than the body does (aperture-flux.py); the mask removes the
bright ones only, so some of a contrast gain stopped down can be the scene's and not the lens's.
"""
import json
import os
import sys

import numpy as np

R2_MIN = float(os.environ.get('R2_MIN', '0.6'))            # a looser second tier: R2_MIN=0.3 SHARE_MIN=0.03
SHARE_MIN = float(os.environ.get('SHARE_MIN', '0.1'))

z = np.load(sys.argv[1])
out = sys.argv[2]
la, lb = sys.argv[3], sys.argv[4]
tests = [(a.split(':')[0], float(a.split(':')[1])) for a in sys.argv[5:]]
labels = [la, lb] + [a for a, _ in tests]
fnum = {la: 5.6, lb: 5.6, **dict(tests)}
EDGES = np.array([0.03, 0.06, 0.12, 0.20, 0.30, 0.40, 0.50])
N_WIDE, LAM, PITCH = 13.1, 0.55, 3.76
REF = (2, 3)
cross = {L: z['%s|cross' % L] for L in labels}          # F, ny, nx, nb
auto = {L: z['%s|auto' % L] for L in labels}
level = {L: z['%s|level' % L] for L in labels}
focus = {L: z['%s|focus' % L] for L in labels}
masked = z['masked_fraction']
F, ny, nx, nb = cross[la].shape
S_GRID = np.arange(10.0, 80.1, 2.0)


def fit(c, zz, z0_fixed=None):
    """c (N,F) -> A, z0, s, r2 per row. z0_fixed (N,) pins the centre (then s alone is searched)."""
    N = len(c)
    tot = ((c - c.mean(1, keepdims=True)) ** 2).sum(1)
    best = np.full(N, np.inf)
    A, Z, S = np.zeros(N), np.zeros(N), np.zeros(N)
    cc = (c ** 2).sum(1)
    if z0_fixed is None:
        z0s = np.arange(zz.min() - 30, zz.max() + 30.1, 1.0)
        for s in S_GRID:
            G = np.exp(-(zz[None, :] - z0s[:, None]) ** 2 / (2 * s * s))          # K, F
            gg = (G ** 2).sum(1)
            a = c @ G.T / gg[None, :]                                              # N, K
            res = cc[:, None] - a ** 2 * gg[None, :]
            res = np.where(a > 0, res, np.inf)
            k = np.argmin(res, 1)
            r = res[np.arange(N), k]
            better = r < best
            best[better], A[better], Z[better], S[better] = r[better], a[np.arange(N), k][better], z0s[k][better], s
    else:
        Z = z0_fixed.copy()
        for s in S_GRID:
            G = np.exp(-(zz[None, :] - z0_fixed[:, None]) ** 2 / (2 * s * s))     # N, F
            gg = (G ** 2).sum(1)
            a = (c * G).sum(1) / gg
            r = np.where(a > 0, cc - a ** 2 * gg, np.inf)
            better = r < best
            best[better], A[better], S[better] = r[better], a[better], s
    return A, Z, S, 1 - best / np.maximum(tot, 1e-30)


def mtf(f_px, n):
    s = np.clip(f_px / PITCH * LAM * n, 0, 1)
    return 2 / np.pi * (np.arccos(s) - s * np.sqrt(1 - s * s))


def med(v):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 6:
        return {'n': int(len(v))}
    m = float(np.median(v))
    return {'n': int(len(v)), 'median': round(m, 3), 'se': round(float(1.2533 * 1.4826 * np.median(np.abs(v - m)) / np.sqrt(len(v))), 3)}


lit = level[la].max(0)
body = ((lit > np.percentile(lit, 40)) & (masked < 0.25)).ravel()
fits, ringA = {}, {}
for L in labels:
    refp = (cross[L][..., REF[0]] + cross[L][..., REF[1]]).reshape(F, -1).T          # N, F
    A, Z, S, r2 = fit(refp, focus[L])
    k = np.argmin(np.abs(focus[L][None, :] - Z[:, None]), 1)
    refa = (auto[L][..., REF[0]] + auto[L][..., REF[1]]).reshape(F, -1).T
    share = A / np.maximum(refa[np.arange(len(A)), k], 1e-30)
    inside = (Z > focus[L].min() + 10) & (Z < focus[L].max() - 10)
    fits[L] = {'A': A, 'z0': Z, 's': S, 'r2': r2, 'share': share,
               'good': body & (r2 > R2_MIN) & inside & (S > S_GRID[0]) & (S < S_GRID[-1]) & (share > SHARE_MIN) & (A > 0)}
    ringA[L] = np.stack([fit(cross[L][..., r].reshape(F, -1).T, focus[L], z0_fixed=Z)[0] for r in range(nb)], 1)   # N, nb
    print(L, 'good tiles', int(fits[L]['good'].sum()), 'of body', int(body.sum()), flush=True)
sel = fits[la]['good'] & fits[lb]['good']
print('selected on both wide-open sweeps', int(sel.sum()))
centres = 0.5 * (EDGES[:-1] + EDGES[1:]) / 2
rng = np.random.default_rng(5)
ref_ring = 0.5 * (ringA[la] + ringA[lb])
ref_z0 = 0.5 * (fits[la]['z0'] + fits[lb]['z0'])
ref_s = 0.5 * (fits[la]['s'] + fits[lb]['s'])
res = {'r2_min': R2_MIN, 'share_min': SHARE_MIN, 'rings_cycles_per_px': [[round(float(a) / 2, 3), round(float(b) / 2, 3)] for a, b in zip(EDGES[:-1], EDGES[1:])],
       'body_tiles': int(body.sum()), 'selected_tiles': int(sel.sum()),
       'wide_open': {'fwhm_units': med(2.3548 * ref_s[sel]), 'cross_over_auto_at_peak': med(fits[la]['share'][sel]),
                     'fit_r2': med(fits[la]['r2'][sel])}, 'arms': {}}
for L in labels[1:]:
    against = ringA[la] if L == lb else ref_ring
    z_ref = fits[la]['z0'] if L == lb else ref_z0
    s_ref = fits[la]['s'] if L == lb else ref_s
    use = sel & fits[L]['good'] if L != lb else sel
    idx = np.nonzero(use)[0]
    sums = np.sqrt(ringA[L][idx].sum(0) / against[idx].sum(0))
    boots = []
    for _ in range(400):
        pick = idx[rng.integers(0, len(idx), len(idx))]
        boots.append(np.sqrt(ringA[L][pick].sum(0) / against[pick].sum(0)))
    per_tile = np.sqrt(np.maximum(ringA[L][idx], 1e-30) / np.maximum(against[idx], 1e-30))
    n_eff = N_WIDE * fnum[L] / 5.6
    res['arms'][L] = {
        'f_number': fnum[L], 'against': la if L == lb else 'mean of both wide-open sweeps', 'tiles': int(len(idx)),
        'level_ratio': med((level[L].max(0).ravel() / np.maximum(level[la].max(0).ravel(), 1e-3))[idx]),
        'amplitude_ratio_by_ring_sums': [round(float(v), 3) for v in sums],
        'amplitude_ratio_error': [round(float(v), 3) for v in np.std(boots, 0)],
        'amplitude_ratio_by_ring_median_of_tiles': [round(float(np.median(per_tile[:, r])), 3) for r in range(nb)],
        'diffraction_only_ratio_by_ring': [round(float(mtf(c, n_eff) / mtf(c, N_WIDE)), 3) for c in centres],
        'best_focus_shift_units': med((fits[L]['z0'] - z_ref)[idx]),
        'width_ratio': med((fits[L]['s'] / s_ref)[idx]),
        'fwhm_units': med(2.3548 * fits[L]['s'][idx])}
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))

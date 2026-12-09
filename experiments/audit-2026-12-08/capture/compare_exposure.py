"""In-exposure motion at closest focus: the 1 s partial stack against the 1/4 s close-tile stack.

  python compare_exposure.py <measure folder, reference stack> <measure folder, test stack> <out json>

The two stacks frame the same patch 25 minutes apart, on different plane grids. For every tile the
reference stack's base groups give a through-focus fit per band (Gaussian + constant, as analyse.py).
Each test group at commanded focus z is compared with the reference fit at z + delta, delta one offset
for the whole test stack (focus creep between the stacks), chosen on B1 only (grid -60..60 units,
maximum of the summed B1 agreement); B2 and B3 are then read at that delta, so their ratios are not
selected on themselves. Tiles: the reference's in-focus subject tiles whose B1 peak lies within W1/4 of
the test group's z + delta, clip-free in both groups. Reported: test / reference signal (ratio of
sums, bootstrap over tiles), per band and per direction (vertical-detail and horizontal-detail
wedges), and the noise ratio. Contrast power is exposure-free, so a ratio under 1 is a loss of detail.
Placebo: the same comparison of the reference stack against itself with alternate planes (odd planes
fitted, even planes tested) must read 1.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import optimize


def load(folder):
    folder = pathlib.Path(folder)
    G = json.load(open(folder / 'groups.json'))
    recs = []
    for p in sorted(folder.glob('[0-9][0-9][0-9][0-9].npz')):
        gi = int(p.stem)
        d = dict(np.load(p))
        d.update({k: G[gi][k] for k in ('plane', 'tier', 'target', 'at')})
        recs.append(d)
    byplane = {}
    for r in sorted([r for r in recs if r['tier'] == 'base'], key=lambda r: r['at']):
        byplane[r['plane']] = r
    return [byplane[k] for k in sorted(byplane, key=lambda k: byplane[k]['target'])]


def gauss(zz, A, z0, W, c):
    return A * np.exp(-4 * np.log(2) * (zz - z0) ** 2 / W ** 2) + c


def fit_stack(base):
    z = np.array([r['target'] for r in base], float)
    S = np.stack([r['pair_cross'] for r in base])
    CF = np.stack([r['clip_frac'] for r in base])
    F, ny, nx, nb = S.shape
    step = float(np.median(np.abs(np.diff(z))))
    fits = np.full((ny, nx, nb, 4), np.nan)
    for j in range(ny):
        for i in range(nx):
            V = CF[:, j, i] == 0
            if V.sum() < 8:
                continue
            y1 = S[:, j, i, 0]
            k = int(np.argmax(np.convolve(np.where(V, y1, 0), np.ones(3) / 3, 'same')))
            for b in range(nb):
                sel = V & (np.abs(z - z[k]) < 2.5 * 150)
                if sel.sum() < 6:
                    break
                yy = S[sel, j, i, b]
                try:
                    p0 = [max(yy.max(), 1e-12), z[k] if b == 0 else fits[j, i, 0, 1], 150.0 if b == 0 else fits[j, i, 0, 2], 0.0]
                    lo = [0, z.min() - 100, step, -abs(yy).max()]
                    hi = [10 * abs(yy).max() + 1e-12, z.max() + 100, 60 * step, abs(yy).max()]
                    if b > 0:
                        lo[1], hi[1] = fits[j, i, 0, 1] - fits[j, i, 0, 2] / 4, fits[j, i, 0, 1] + fits[j, i, 0, 2] / 4
                    p0 = [min(max(v, l + 1e-15), h - 1e-15) for v, l, h in zip(p0, lo, hi)]
                    fits[j, i, b] = optimize.curve_fit(gauss, z[sel], yy, p0=p0, bounds=(lo, hi), maxfev=4000)[0]
                except Exception:
                    break
    noise1 = np.median(np.stack([r['pair_auto'][..., 0] - r['pair_cross'][..., 0] for r in base]), 0)
    ok = np.isfinite(fits[..., 0, 0]) & (fits[..., 0, 0] > 8 * noise1) & (fits[..., 0, 1] > z.min()) & (fits[..., 0, 1] < z.max())
    return fits, ok


def compare(fits, ok, test, rng, keys=('pair_cross', 'pair_cross_v', 'pair_cross_h')):
    best = None
    for delta in np.arange(-60, 61, 2.0):
        num = den = 0.0
        for r in test:
            zt = r['target'] + delta
            sel = ok & (np.abs(fits[..., 0, 1] - zt) < fits[..., 0, 2] / 4) & (r['clip_frac'] == 0)
            if sel.any():
                m = gauss(zt, *[fits[..., 0, q] for q in range(4)])[sel]
                num += -np.abs(r['pair_cross'][..., 0][sel] - m).sum() / max(m.sum(), 1e-12)
                den += 1
        score = num / max(den, 1)
        if best is None or score > best[0]:
            best = (score, delta)
    delta = best[1]
    out = {'delta_units': float(delta)}
    rows = {k: [] for k in keys}
    model = {k: [] for k in keys}
    noise = []
    for r in test:
        zt = r['target'] + delta
        sel = ok & (np.abs(fits[..., 0, 1] - zt) < fits[..., 0, 2] / 4) & (r['clip_frac'] == 0)
        if not sel.any():
            continue
        m = np.stack([gauss(zt, *[fits[..., b, q] for q in range(4)]) for b in range(3)], -1)[sel]
        for k in keys:
            rows[k].append(r[k][sel])
            model[k].append(m)
    out['tiles'] = int(sum(len(v) for v in rows['pair_cross']))
    meas = np.concatenate(rows['pair_cross'])
    mod = np.concatenate(model['pair_cross'])
    for b, name in enumerate(('B1', 'B2', 'B3')):
        ok_b = np.isfinite(mod[:, b])
        x, y = meas[ok_b, b], mod[ok_b, b]
        bs = [x[s].sum() / y[s].sum() for s in (rng.integers(0, len(x), len(x)) for _ in range(400))]
        out[name] = [round(float(x.sum() / y.sum()), 4), round(float(np.std(bs)), 4), int(ok_b.sum())]
    return out


ref_base = load(sys.argv[1])
test_all = load(sys.argv[2])
test_base = test_all
WELL = 0.3     # px: test groups whose members all sit within this of member 0 (in-exposure blur, not placement)
rng = np.random.default_rng(5)
fits, ok = fit_stack(ref_base)
res = {'reference': sys.argv[1], 'test': sys.argv[2], 'reference_in_focus_tiles': int(ok.sum())}
res['test_over_reference'] = compare(fits, ok, test_base, rng)
well = [r for r in test_all if np.abs(r['res_global']).max() < WELL]
res['test_groups'] = len(test_all)
res['test_groups_placed_within_%.1f_px' % WELL] = len(well)
res['test_placed_within_%.1f_px_over_reference' % WELL] = compare(fits, ok, well, rng)
res['test_member_residual_max_px_p50'] = float(np.median([np.abs(r['res_global']).max() for r in test_all]))
res['reference_member_residual_max_px_p50'] = float(np.median([np.abs(r['res_global']).max() for r in ref_base]))
# direction: same delta, vertical and horizontal wedges against the reference's own wedges at the nearest plane
# placebo: odd planes fitted, even planes tested
odd, even = ref_base[1::2], ref_base[0::2]
fo, oko = fit_stack(odd)
res['placebo_even_over_odd_fit'] = compare(fo, oko, even, rng)
json.dump(res, open(sys.argv[3], 'w'), indent=1)
print(json.dumps(res, indent=1))

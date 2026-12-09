"""Loss budget of the capture stage for one measured stack (output of measure_stack.py).

  python analyse.py <measure folder> <label> <f-number EXIF> <out json> [--reference <out ref json>]

Per tile and band, from the base groups' pair signal S_b(z) (cross power, z = commanded focus):

* **Through-focus fit.** S_b(z) = A exp(-4 ln2 (z - z0)^2 / W^2) + c, least squares over the planes
  within 2.5 W of the smoothed maximum (B1 decides z0 and the window; B2, B3 are fitted with z0 free
  inside +-W1/4). A tile is "subject" when its B1 fit is valid (A > 8 x the B1 noise standard error of
  one group, W inside 1.5 to 40 steps, z0 inside the run by W1/2). The *selection never uses the band
  it reports*: B2/B3 are read at the plane chosen on B1. A per-band argmax over planes is not used.
* **Focus sampling** (DERIVED from the measured W_b and the step s): the power at the worst plane
  position (half a step from the peak) and averaged over a uniform offset, against the peak.
  MEASURED beside it: the group nearest z0 against the fitted A (noisy, unbiased per tile).
* **Member placement** (MEASURED residuals; DERIVED loss): for each of the four parity classes the
  two greens come from two members a, b; their residual difference d costs the cross power
  J0(2 pi f |d|) (ring-averaged), weighted by the tile's signal profile over the band.
* **Noise** (MEASURED): N_b = auto - cross of one group at the chosen plane, SNR = S/N, and the
  fraction a Wiener-type combination keeps, S / (S + N / n), with n = number of groups within W_b/2
  of z0 (the planes a merge could average at near-full signal).
* **Exposure/clipping** (MEASURED): tile mean and peak DN at the chosen plane; clipped fraction.
* **Highlight tiers** (MEASURED): base against a shorter group at the same plane, in-focus tiles,
  clip-free in both: ratio of summed signal per band and per direction, bootstrap over tiles; null =
  base against the mean of its two neighbouring base planes.
"""
import argparse
import json
import pathlib

import numpy as np
from scipy import optimize, special

import bands

ap = argparse.ArgumentParser()
ap.add_argument('folder')
ap.add_argument('label')
ap.add_argument('fnumber', type=float)
ap.add_argument('out')
ap.add_argument('--reference')
ap.add_argument('--n-eff-f56', type=float, default=13.1)
ap.add_argument('--stack-step', type=float, default=None, help='the stack step when only every Nth plane was measured')
a = ap.parse_args()
folder = pathlib.Path(a.folder)
G = json.load(open(folder / 'groups.json'))
rng = np.random.default_rng(7)

recs = []
for p in sorted(folder.glob('[0-9][0-9][0-9][0-9].npz')):
    gi = int(p.stem)
    d = dict(np.load(p))
    d['gi'] = gi
    d.update({k: G[gi][k] for k in ('group', 'plane', 'tier', 'target', 'shutter', 'at')})
    recs.append(d)
base = [r for r in recs if r['tier'] == 'base']
# one base group per plane: the last taken (a retake supersedes)
byplane = {}
for r in sorted(base, key=lambda r: r['at']):
    byplane[r['plane']] = r
base = [byplane[k] for k in sorted(byplane)]
z = np.array([r['target'] for r in base], float)
order = np.argsort(z)
base = [base[i] for i in order]
z = z[order]
step = float(np.median(np.abs(np.diff(z))))
S = np.stack([r['pair_cross'] for r in base])          # F, ny, nx, 3
AU = np.stack([r['pair_auto'] for r in base])
SV = np.stack([r['pair_cross_v'] for r in base])
SH = np.stack([r['pair_cross_h'] for r in base])
PC = np.stack([r['pair_prof_cross'] for r in base])
PA = np.stack([r['pair_prof_auto'] for r in base])
LV = np.stack([r['pair_level'] for r in base])
PK = np.stack([r['pair_peak'] for r in base])
CF = np.stack([r['clip_frac'] for r in base])
LC = np.stack([r['lat_cross'] for r in base])
F, ny, nx, nb = S.shape
N = AU - S
print(a.label, 'base planes', F, 'step', step, 'z', z.min(), z.max(), 'all groups', len(recs))


def gauss(zz, A, z0, W, c):
    return A * np.exp(-4 * np.log(2) * (zz - z0) ** 2 / W ** 2) + c


def fit_curve(y, z0_init, W_init, lo_z0=None, hi_z0=None, valid=None):
    sel = np.abs(z - z0_init) < 2.5 * W_init
    if valid is not None:
        sel &= valid
    if sel.sum() < 6:
        return None
    zz, yy = z[sel], y[sel]
    try:
        p0 = [max(yy.max() - np.median(yy), 1e-12), z0_init, W_init, 0.0]
        lo = [0, lo_z0 if lo_z0 is not None else z.min() - W_init, step * 1.0, -abs(yy).max()]
        hi = [10 * abs(yy).max() + 1e-12, hi_z0 if hi_z0 is not None else z.max() + W_init, 60 * step, abs(yy).max()]
        p0 = [min(max(v, l + 1e-15), h - 1e-15) for v, l, h in zip(p0, lo, hi)]
        p, cov = optimize.curve_fit(gauss, zz, yy, p0=p0, bounds=(lo, hi), maxfev=4000)
        return p
    except Exception:
        return None


def smooth(y, k=5):
    ker = np.ones(k) / k
    return np.convolve(np.pad(y, k // 2, mode='edge'), ker, mode='valid')


# ---- per-tile fits ------------------------------------------------------------------------------
fits = np.full((ny, nx, nb, 4), np.nan)
for j in range(ny):
    for i in range(nx):
        V = CF[:, j, i] == 0                        # planes where the tile has no clipped sample
        if V.sum() < 8:
            continue
        y1 = S[:, j, i, 0]
        sm = smooth(np.where(V, y1, np.nan_to_num(np.interp(z, z[V], y1[V]))))
        k = int(np.argmax(sm))
        half = sm[k] / 2
        above = np.where(sm > half)[0]
        W0 = max((above.max() - above.min() + 1) * step, 3 * step) if len(above) else 10 * step
        p = fit_curve(y1, z[k], W0, valid=V)
        if p is None:
            continue
        fits[j, i, 0] = p
        for b in (1, 2):
            pb = fit_curve(S[:, j, i, b], p[1], p[2], p[1] - p[2] / 4, p[1] + p[2] / 4, valid=V)
            if pb is not None:
                fits[j, i, b] = pb
noise_se1 = np.median(N[..., 0], 0) / np.sqrt(np.maximum(1, 1))   # one group's B1 noise power (the cross's sd is about this)
A1, Z0, W1 = fits[..., 0, 0], fits[..., 0, 1], fits[..., 0, 2]
subject = np.isfinite(A1) & (A1 > 8 * noise_se1) & (W1 > 1.5 * step) & (W1 < 40 * step) & \
    (Z0 > z.min() + W1 / 2) & (Z0 < z.max() - W1 / 2)
ns = int(subject.sum())
print('subject tiles', ns, 'of', ny * nx)
kbest = np.full((ny, nx), -1)
dist = np.abs(z[:, None, None] - Z0[None]) + np.where(CF > 0, 1e9, 0)
kbest[subject] = np.argmin(dist, 0)[subject]
subject &= np.take_along_axis(dist, np.maximum(kbest, 0)[None], 0)[0] < np.where(np.isfinite(W1), W1 / 4, 0)
kbest[~subject] = -1
ns = int(subject.sum())
print('subject tiles with an unclipped plane within W/4 of the peak', ns)
jj, ii = np.where(subject)
kb = kbest[jj, ii]


def q(v, p=(10, 25, 50, 75, 90)):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return None
    return {('p%d' % k): float('%.4g' % np.percentile(v, k)) for k in p} | {'n': int(len(v))}


res = {'label': a.label, 'folder': str(folder), 'fnumber': a.fnumber, 'step_units': step, 'base_planes': F,
       'z_range': [float(z.min()), float(z.max())], 'subject_tiles': ns, 'tiles': [ny, nx],
       'bands_cy_per_px': [list(b) for b in bands.BANDS]}

# ---- through-focus widths and the focus-sampling loss -------------------------------------------
Wb = [fits[..., b, 2][subject] for b in range(nb)]
okb = [subject & np.isfinite(fits[..., b, 0]) & (fits[..., b, 0] > 3 * np.median(N[..., b], 0)) for b in range(nb)]
res['through_focus_fwhm_units'] = {bands.BAND_NAMES[b]: q(fits[..., b, 2][okb[b]]) for b in range(nb)}
res['through_focus_fwhm_planes'] = {bands.BAND_NAMES[b]: q(fits[..., b, 2][okb[b]] / step) for b in range(nb)}
loss = {}
cstep = a.stack_step or step
res['stack_step_units'] = cstep
for b in range(nb):
    W = fits[..., b, 2][okb[b]]
    worst = np.exp(-4 * np.log(2) * (cstep / 2) ** 2 / W ** 2)
    u = np.linspace(-0.5, 0.5, 101)[None, :] * cstep
    mean = np.exp(-4 * np.log(2) * u ** 2 / W[:, None] ** 2).mean(1)
    meas = S[kbest[okb[b]], np.where(okb[b])[0], np.where(okb[b])[1], b] / fits[..., b, 0][okb[b]]
    loss[bands.BAND_NAMES[b]] = {'kept_worst_case_DERIVED': q(worst), 'kept_mean_DERIVED': q(mean),
                                 'nearest_group_over_fitted_peak_MEASURED': q(meas)}
res['focus_sampling'] = loss
# depth coverage: are any subject tiles between planes? (fraction of tiles whose B1 peak lies > W/2 from every plane)
gap = np.min(np.abs(z[:, None] - Z0[subject][None, :]), 0)
res['focus_gap'] = {'max_distance_peak_to_nearest_plane_units': float(gap.max()), 'step': step}

# ---- noise, exposure, clipping at the chosen plane ----------------------------------------------
Sb = S[kb, jj, ii]          # ns, nb
Nb = N[kb, jj, ii]
lvl = LV[kb, jj, ii]
pk = PK[kb, jj, ii]
clipmax = 16383 - 512
res['exposure'] = {'tile_mean_DN': q(lvl), 'tile_peak_DN': q(pk), 'stops_below_clip_of_tile_mean': q(np.log2(clipmax / np.maximum(lvl, 1))),
                   'stops_below_clip_of_tile_peak': q(np.log2(clipmax / np.maximum(pk, 1)))}
anyclip = (CF > 0).any(0)
lit = np.max(LV, 0) > np.percentile(np.max(LV, 0), 50)
res['clipping'] = {'tiles_with_a_clipped_sample_any_plane_fraction_of_lit_half': float((anyclip & lit).sum() / max(lit.sum(), 1)),
                   'clipped_sample_fraction_lit_half_median_over_planes': float(np.median(CF[:, lit].mean(1)))}
nwin = np.zeros((ns, nb))
for b in range(nb):
    Wt = np.where(np.isfinite(fits[jj, ii, b, 2]), fits[jj, ii, b, 2], W1[jj, ii])
    nwin[:, b] = (np.abs(z[:, None] - Z0[jj, ii][None, :]) <= Wt[None, :] / 2).sum(0)
snr = Sb / np.maximum(Nb, 1e-15)
res['noise'] = {}
for b in range(nb):
    s, n_ = Sb[:, b], Nb[:, b]
    res['noise'][bands.BAND_NAMES[b]] = {
        'signal_one_group': q(s), 'noise_one_group': q(n_), 'snr_one_group': q(snr[:, b]),
        'wiener_kept_one_group': q(np.clip(s, 0, None) / (np.clip(s, 0, None) + n_)),
        'groups_within_half_width': q(nwin[:, b]),
        'wiener_kept_n_groups_DERIVED': q(np.clip(s, 0, None) / (np.clip(s, 0, None) + n_ / np.maximum(nwin[:, b], 1)))}

# ---- direction: vertical-detail / horizontal-detail signal at the chosen plane -----------------------
res['direction_v_over_h'] = {bands.BAND_NAMES[b]: q(SV[kb, jj, ii, b] / np.maximum(SH[kb, jj, ii, b], 1e-15)) for b in range(nb)}
res['direction_v_over_h_ratio_of_sums'] = {bands.BAND_NAMES[b]: float(SV[kb, jj, ii, b].sum() / SH[kb, jj, ii, b].sum()) for b in range(nb)}

# ---- the fine profile at the chosen plane (median over subject tiles) -----------------------------
prof_c = PC[kb, jj, ii]
prof_a = PA[kb, jj, ii]
res['profile'] = {'ring_lo': bands.PROFILE_EDGES[:-1].tolist(),
                  'signal_median': [float('%.4g' % v) for v in np.median(prof_c, 0)],
                  'signal_sum_over_tiles': [float('%.4g' % v) for v in prof_c.sum(0)],
                  'auto_median': [float('%.4g' % v) for v in np.median(prof_a, 0)],
                  'signal_over_auto_of_sums': [float('%.4g' % v) for v in prof_c.sum(0) / prof_a.sum(0)]}

# ---- member placement ------------------------------------------------------------------------------
def placement(rs):
    out = {}
    for tier in sorted({r['tier'] for r in rs}):
        for sh in sorted({r['shutter'] for r in rs if r['tier'] == tier}):
            sel = [r for r in rs if r['tier'] == tier and r['shutter'] == sh]
            g = np.array([r['res_global'].mean(1) for r in sel])            # n, 3 members, 2 (y, x), vs member 0
            g = np.concatenate([np.zeros((len(sel), 1, 2)), g], 1)          # n, 4, 2
            dev = g - g.mean(1, keepdims=True)
            reg = np.array([r['res_regional'].mean(1) for r in sel])        # n, 3, ry, rx, 2
            reg_dev = reg - np.nanmean(reg, (2, 3), keepdims=True)          # field variation inside a member pair
            slips = int(sum((np.abs(r['res_global']) > 0.5).any() for r in sel))
            out['%s %s s' % (tier, sh)] = {
                'groups': len(sel),
                'member_about_group_mean_rms_px_y': float(np.sqrt(np.mean(dev[..., 0] ** 2))),
                'member_about_group_mean_rms_px_x': float(np.sqrt(np.mean(dev[..., 1] ** 2))),
                'worst_member_offset_px_p50_p90_max': [float('%.3g' % v) for v in np.percentile(np.abs(dev).max((1, 2)), [50, 90, 100])],
                'regional_field_rms_px_y_x': [float(np.sqrt(np.nanmean(reg_dev[..., 0] ** 2))), float(np.sqrt(np.nanmean(reg_dev[..., 1] ** 2)))],
                'green_lattices_disagree_rms_px': float(np.sqrt(np.mean((np.array([r['res_global'][:, 0] - r['res_global'][:, 1] for r in sel])) ** 2))),
                'integer_offsets_seen': sorted({str(r['offsets'].tolist()) for r in sel}),
                'groups_with_a_member_residual_over_half_px': slips}
    return out


res['placement'] = placement(recs)


# DERIVED placement loss per base group and band: pairs of members per parity class
def pairs_for(offsets):
    # site parity (py, px) of member 0's frame -> member whose photosite there is G1 / G2 (RGGB: G1 at (0,1), G2 at (1,0))
    out = []
    for py in (0, 1):
        for px in (0, 1):
            a_ = b_ = None
            for m, (sy, sx) in enumerate(offsets):
                qy, qx = (py - sy) % 2, (px - sx) % 2
                if (qy, qx) == (0, 1):
                    a_ = m
                if (qy, qx) == (1, 0):
                    b_ = m
            out.append((a_, b_))
    return out


def placement_loss(r, prof_w):
    g = np.concatenate([np.zeros((1, 2)), r['res_global'].mean(1)], 0)
    kept = []
    for b, (lo, hi) in enumerate(bands.BANDS):
        rings = [k for k in range(len(bands.PROFILE_EDGES) - 1) if bands.PROFILE_EDGES[k] >= lo - 1e-9 and bands.PROFILE_EDGES[k] + 0.02 <= hi + 1e-9]
        f = bands.PROFILE_EDGES[rings] + 0.01
        w = np.clip(prof_w[rings], 0, None) + 1e-30
        vals = []
        for a_, b_ in pairs_for(r['offsets'].tolist()):
            d = np.hypot(*(g[a_] - g[b_]))
            vals.append((w * special.j0(2 * np.pi * f * d)).sum() / w.sum())
        kept.append(np.mean(vals))
    return kept


pw = np.median(prof_c, 0)
pl = np.array([placement_loss(r, pw) for r in base])
res['placement_kept_DERIVED_base'] = {bands.BAND_NAMES[b]: q(pl[:, b]) for b in range(nb)}
# MEASURED placement loss: each base group's signal against the tile's through-focus fit (which averages
# over groups), binned by the group's worst member offset about the group mean.
worst = np.array([np.abs(np.concatenate([np.zeros((1, 2)), r['res_global'].mean(1)]) -
                         np.concatenate([np.zeros((1, 2)), r['res_global'].mean(1)]).mean(0)).max() for r in base])
res['placement_worst_member_offset_px_base'] = q(worst)
bins_px = [0, 0.1, 0.2, 0.35, 10]
pm = {}
for b in range(nb):
    num_b = {k: [0.0, 0.0, 0] for k in range(len(bins_px) - 1)}
    okt = subject & np.isfinite(fits[..., b, 0])
    for k in range(F):
        near = okt & (np.abs(z[k] - fits[..., b, 1]) < fits[..., b, 2] / 2) & (CF[k] == 0)
        if not near.any():
            continue
        model = gauss(z[k], fits[..., b, 0], fits[..., b, 1], fits[..., b, 2], fits[..., b, 3])[near]
        kb_ = int(np.digitize(worst[k], bins_px) - 1)
        num_b[kb_][0] += S[k, ..., b][near].sum()
        num_b[kb_][1] += model.sum()
        num_b[kb_][2] += 1
    pm[bands.BAND_NAMES[b]] = {'%.2f-%.2f px' % (bins_px[k], bins_px[k + 1]): ([float('%.4g' % (v[0] / v[1])), v[2]] if v[2] else None)
                               for k, v in num_b.items()}
res['placement_measured_signal_over_fit_by_worst_offset'] = pm


# MEASURED check: pair vs single-member lattice signal in B1 (0.06-0.15, below both Nyquists)
ratio_pl = S[kb, jj, ii, 0] / LC[kb, jj, ii, 0]
res['pair_over_lattice_B1_MEASURED'] = q(ratio_pl)
res['pair_over_lattice_B1_ratio_of_sums'] = float(S[kb, jj, ii, 0].sum() / LC[kb, jj, ii, 0].sum())

# ---- highlight tiers against base at the same plane ---------------------------------------------------
hl = [r for r in recs if r['tier'] != 'base']
res['tiers'] = {}
zi = {zz: k for k, zz in enumerate(z)}
for sh in sorted({r['shutter'] for r in hl}):
    num = {b: [] for b in range(nb)}
    den = {b: [] for b in range(nb)}
    numv, denv, numh, denh = [], [], [], []
    kexps = []
    nul_n = {b: [] for b in range(nb)}
    nul_d = {b: [] for b in range(nb)}
    for r in [r for r in hl if r['shutter'] == sh]:
        if r['target'] not in zi:
            continue
        k = zi[r['target']]
        inf = subject & (np.abs(Z0 - z[k]) < W1 / 4) & (r['clip_frac'] == 0) & (CF[k] == 0)
        if inf.sum() == 0:
            continue
        # contrast power divides by the tile mean squared; at a few DN a tenth of a DN of black-level
        # error moves it by percent, so compare absolute power (cross x mean^2) scaled by one exposure
        # ratio per group, read on bright tiles of both groups.
        bright = (LV[k] > max(20.0, np.percentile(LV[k], 90))) & (r['clip_frac'] == 0) & (CF[k] == 0)
        kexp = np.median(r['pair_level'][bright] / LV[k][bright]) if bright.sum() > 10 else np.nan
        kexps.append(kexp)
        if not np.isfinite(kexp):
            continue
        corr = (r['pair_level'] ** 2) / (kexp ** 2 * LV[k] ** 2)
        for b in range(nb):
            num[b].append((r['pair_cross'][..., b] * corr)[inf])
            den[b].append(S[k, ..., b][inf])
            if 0 < k < F - 1:
                nul_n[b].append(S[k, ..., b][inf])
                nul_d[b].append(0.5 * (S[k - 1, ..., b] + S[k + 1, ..., b])[inf])
        numv.append((r['pair_cross_v'] * corr[..., None])[inf]); denv.append(SV[k][inf]); numh.append((r['pair_cross_h'] * corr[..., None])[inf]); denh.append(SH[k][inf])
    if not num[0]:
        continue
    out = {'groups': len(num[0]), 'tiles': int(sum(len(v) for v in num[0])), 'exposure_ratio_median': float('%.4g' % np.nanmedian(kexps)),
           'short_tile_level_DN_median': float('%.4g' % np.median(np.concatenate([LV[zi[r['target']]][subject] for r in hl if r['shutter'] == sh and r['target'] in zi]) * np.nanmedian(kexps)))}

    def boot(nm, dn):
        nm, dn = np.concatenate(nm), np.concatenate(dn)
        r0 = nm.sum() / dn.sum()
        bs = []
        for _ in range(400):
            s_ = rng.integers(0, len(nm), len(nm))
            bs.append(nm[s_].sum() / dn[s_].sum())
        return [float('%.4g' % r0), float('%.3g' % np.std(bs))]
    out['short_over_base_signal'] = {bands.BAND_NAMES[b]: boot(num[b], den[b]) for b in range(nb)}
    out['null_base_over_neighbour_planes'] = {bands.BAND_NAMES[b]: boot(nul_n[b], nul_d[b]) for b in range(nb) if nul_n[b]}
    nv, dv, nh, dh = (np.concatenate(v) for v in (numv, denv, numh, denh))
    out['short_over_base_vertical_detail'] = [float('%.4g' % (nv[:, b].sum() / dv[:, b].sum())) for b in range(nb)]
    out['short_over_base_horizontal_detail'] = [float('%.4g' % (nh[:, b].sum() / dh[:, b].sum())) for b in range(nb)]
    res['tiers']['%g s' % sh] = out

# ---- kinds of spot: strata of subject tiles by tone, texture and depth slope ----------------------------
def tert(v):
    e = np.percentile(v, [100 / 3, 200 / 3])
    return np.digitize(v, e)


strata = {'tone': tert(lvl), 'texture_B1': tert(Sb[:, 0]), 'through_focus_width_B1': tert(W1[jj, ii])}
pl_tile = np.array([pl[kb[t]] for t in range(ns)])          # placement kept of the group used at each tile
res['spots'] = {}
for name, lab in strata.items():
    for k, kname in enumerate(('low', 'mid', 'high')):
        sel = lab == k
        ent = {'tiles': int(sel.sum()), 'level_DN_median': float('%.4g' % np.median(lvl[sel]))}
        for b in range(nb):
            s_, n_ = np.clip(Sb[sel, b], 0, None), Nb[sel, b]
            Wt = fits[jj[sel], ii[sel], b, 2]
            okw = np.isfinite(Wt) & (fits[jj[sel], ii[sel], b, 0] > 3 * n_)
            ent[bands.BAND_NAMES[b]] = {
                'signal_median': float('%.3g' % np.median(Sb[sel, b])), 'snr_one_group_median': float('%.3g' % np.median(Sb[sel, b] / n_)),
                'wiener_kept_one_group_median': float('%.3g' % np.median(s_ / (s_ + n_))),
                'wiener_kept_n_groups_median': float('%.3g' % np.median(s_ / (s_ + n_ / np.maximum(nwin[sel, b], 1)))),
                'focus_kept_worst_median': (float('%.3g' % np.median(np.exp(-4 * np.log(2) * (cstep / 2) ** 2 / Wt[okw] ** 2))) if okw.sum() >= 5 else None),
                'placement_kept_median': float('%.3g' % np.median(pl_tile[sel, b])),
                'v_over_h_ratio_of_sums': float('%.3g' % (SV[kb[sel], jj[sel], ii[sel], b].sum() / SH[kb[sel], jj[sel], ii[sel], b].sum()))}
        res['spots']['%s %s' % (name, kname)] = ent


# ---- optics: diffraction prediction at the working aperture, as a reference ------------------------------
lam, pitch = 0.55e-3, 3.76e-3


def mtf(f, n):
    s_ = np.clip(f / pitch * lam * n, 0, 1)
    return 2 / np.pi * (np.arccos(s_) - s_ * np.sqrt(1 - s_ * s_))


n_eff = a.n_eff_f56 * a.fnumber / 5.6
res['optics_reference'] = {'n_eff_assumed': n_eff, 'diffraction_cutoff_cy_per_px': float(pitch / (lam * n_eff)),
                           'diffraction_mtf2_band_centres': [float('%.3g' % mtf(0.5 * (lo + hi), n_eff) ** 2) for lo, hi in bands.BANDS],
                           'pixel_aperture_sinc2_band_centres': [float('%.3g' % np.sinc(0.5 * (lo + hi)) ** 2) for lo, hi in bands.BANDS]}
json.dump(res, open(a.out, 'w'), indent=1)
print(json.dumps(res, indent=1)[:6000])

if a.reference:
    ref = {'schema': 'audit-2026-12-08 capture reference v1', 'label': a.label, 'stack': str(G and folder),
           'unit': 'bands.py contrast power (variance of image/tile-mean per band), greens; tiles 256 px, index (j, i)',
           'bands_cy_per_px': [list(b) for b in bands.BANDS], 'step_units': step,
           'note': ('signal = cross power of the four-shot group nearest the tile\'s B1 through-focus peak (chosen on B1, so B2/B3 '
                    'are not selected on their own noise); peak_fit = fitted through-focus peak per band (NaN where the fit failed); '
                    'noise = auto - cross of that one group; n_groups = groups within half the band\'s through-focus width (what a '
                    'merge could average). Tiles with a clipped sample in any base group are absent.'),
           'tiles': []}
    for t, (j, i) in enumerate(zip(jj, ii)):
        ref['tiles'].append({'j': int(j), 'i': int(i), 'z0': float('%.1f' % Z0[j, i]), 'plane': int(base[kb[t]]['plane']),
                             'group': base[kb[t]]['group'], 'level_DN': float('%.1f' % lvl[t]),
                             'signal': [float('%.4g' % v) for v in Sb[t]], 'noise': [float('%.4g' % v) for v in Nb[t]],
                             'peak_fit': [float('%.4g' % v) if np.isfinite(v) else None for v in fits[j, i, :, 0]],
                             'fwhm_units': [float('%.3g' % v) if np.isfinite(v) else None for v in fits[j, i, :, 2]],
                             'n_groups': [int(v) for v in nwin[t]]})
    json.dump(ref, open(a.reference, 'w'), indent=0)

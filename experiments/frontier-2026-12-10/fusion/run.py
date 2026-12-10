"""Fusion lane runner: widths and estimator scores for one prepared stack.

  python run.py raw <name> <out.json> [--step N] [--split sites|planes] [--lag 10] [--cap 8] [--tiles 0,1,..]
  python run.py eng <name> <out.json> [--step N] [--lag 10] [--cap 8]          (split is 'planes')

raw: crops from rawstack.py (two green replicas per plane). eng: crops from batch.py (engine single-plane
renders; with the engine's own half-stack masters scored beside the prototypes at step 1).
--step N keeps every Nth plane (all N phases are run and pooled). Widths are always fitted on the full
plane density, by two-fold cross-fitting over tiles (a tile's estimators use the other fold's widths).
"""
import argparse
import json

import numpy as np

import core
import fz

ap = argparse.ArgumentParser()
ap.add_argument('route')
ap.add_argument('name')
ap.add_argument('out')
ap.add_argument('--step', type=int, default=1)
ap.add_argument('--split', default='')
ap.add_argument('--lag', type=int, default=10)
ap.add_argument('--cap', type=float, default=8.0)
ap.add_argument('--tiles', default='')
ap.add_argument('--max-tiles', type=int, default=0)
ap.add_argument('--no-register', action='store_true')
ap.add_argument('--no-spatial', action='store_true')
ap.add_argument('--vscale', type=float, default=1.0)
ap.add_argument('--mf-levels', type=int, default=3)
ap.add_argument('--em-smooth', type=float, default=0.0)
ap.add_argument('--no-flux', action='store_true')
ap.add_argument('--chain', action='store_true')
ap.add_argument('--planes', default='')
a = ap.parse_args()
split = a.split or ('sites' if a.route == 'raw' else 'planes')
rng = np.random.default_rng(11)

if a.route == 'raw':
    root = fz.SCR / 'raw' / a.name
    meta = json.load(open(root / 'tiles-meta.json'))
    planes = sorted(int(p.stem) for p in (root / 'crops').glob('[0-9]*.npy') if '.part' not in p.name)
    arrs = {k: np.load(root / 'crops' / ('%04d.npy' % k), mmap_mode='r') for k in planes}
    # plane flux: the lamp wanders between frames (root's note of 2026-12-10: about 2 % rms tonight). Each plane
    # is scaled by (smooth trend of the frame's mean level) / (its own frame mean); the slow trend (focus
    # breathing changes the framing and the effective aperture) is left in.
    FLUX = {k: 1.0 for k in planes}
    if not a.no_flux:
        flux = np.array([float(np.load(root / 'm' / ('%04d.npz' % k))['level'].mean()) for k in planes])
        trend = np.polyval(np.polyfit(np.array(planes, float), flux, 2), np.array(planes, float))
        FLUX = dict(zip(planes, trend / flux))
        print('plane flux: frame mean %.1f DN, wander about the trend %.2f %% rms, %.2f %% max; normalised' % (
            flux.mean(), 100 * np.std(flux / trend - 1), 100 * np.abs(flux / trend - 1).max()), flush=True)

    def tile_rep(t):
        return {k: [FLUX[k] * np.asarray(arrs[k][t, :, :, 0], float), FLUX[k] * np.asarray(arrs[k][t, :, :, 1], float)] for k in planes}
else:
    meta = fz.meta(a.name)
    planes = fz.planes_available(a.name)
    if a.planes:
        lo, hi = (int(v) for v in a.planes.split(':'))
        planes = [k for k in planes if lo <= k <= hi]
    assert all(b - a_ == 1 for a_, b in zip(planes, planes[1:])), 'planes must be contiguous'
    arrs = {k: fz.load(a.name, 'p%03d' % k) for k in planes}
    eng = {}
    for tag in ('fold-even', 'fold-odd', 'def-even', 'def-odd'):
        try:
            eng[tag] = fz.load(a.name, tag)
        except FileNotFoundError:
            pass

    def tile_rep(t):
        return {k: [np.asarray(arrs[k][t, :, :, 1], float)] for k in planes}

subj = [t for t, m in enumerate(meta) if m['kind'] == 'subject']
ground = [t for t, m in enumerate(meta) if m['kind'] == 'ground']
if a.tiles:
    subj = [int(v) for v in a.tiles.split(',')]
if a.max_tiles:
    subj = subj[:a.max_tiles]
print('route', a.route, 'planes', planes[0], '..', planes[-1], 'subject tiles', len(subj), 'split', split, 'step', a.step, flush=True)

# ---------------------------------------------------------------- pass 1: depth, shifts, cross matrices
T1 = []
for t in subj:
    tl = core.prepare(planes, tile_rep(t), a.lag, do_register=not a.no_register, chain=a.chain)
    if tl is None:
        print('tile', t, 'skipped (depth outside the planes)', flush=True)
        continue
    tl.t = t
    tl.X = core.cross_matrix(tl, 'F')
    tl.X0 = core.cross_matrix(tl, 'F0')
    sh = np.array([tl.sh[k] for k in tl.near])
    tl.shift_rms = float(np.sqrt((sh ** 2).sum(1).mean()))
    tl.shifts = {int(k): [float(tl.sh[k][0]), float(tl.sh[k][1])] for k in tl.near}
    lagk = np.array(tl.near, float)
    tl.shift_slope = [float(np.polyfit(lagk, sh[:, ax], 1)[0]) for ax in (0, 1)]
    del tl.img, tl.F, tl.F0
    T1.append(tl)
    print('tile %d D %.2f w %.2f level %.1f shift rms %.3f px slope %+.3f %+.3f px/plane' % (
        t, tl.D, tl.w, tl.level, tl.shift_rms, tl.shift_slope[0], tl.shift_slope[1]), flush=True)
print(len(T1), 'tiles kept', flush=True)

fold = [T1[0::2], T1[1::2]]
s_ring_fold = [core.fit_lag_widths(f, 'X') for f in fold]
s_band_fold = [core.fit_lag_widths(f, 'X', bands=True) for f in fold]
s_ring = core.fit_lag_widths(T1, 'X')
s_ring0 = core.fit_lag_widths(T1, 'X0')
s_band = core.fit_lag_widths(T1, 'X', bands=True)
s_band0 = core.fit_lag_widths(T1, 'X0', bands=True)
print('\ncoherent amplitude width s (planes): ring f, registered (fold A, fold B, all), unregistered; EW = 1.7725 s')
for r in range(fz.NR):
    print('  %.2f   %6.2f %6.2f %6.2f   %6.2f    EW %5.2f' % (fz.RING_F[r], s_ring_fold[0][r], s_ring_fold[1][r], s_ring[r], s_ring0[r], 1.7725 * s_ring[r]))
print('bands B1/B2/B3: registered', fz.fmt(s_band, '%.2f'), ' unregistered', fz.fmt(s_band0, '%.2f'), ' EW', fz.fmt(1.7725 * s_band, '%.2f'))
lt = core.lag_table(T1, 'X')
print('\npair coherence against lag at the midpoint nearest the depth (B1 / B2 / B3), and the Gaussian of the fitted band width')
for lg, row in lt.items():
    print('  lag %2d (over lag %d, n %d)  %s    model %s' % (lg, row['lag0'], row['n'], fz.fmt(row['ratio']),
                                                           fz.fmt(np.exp(-(lg ** 2 - row['lag0'] ** 2) * (planes[1] - planes[0]) ** 2 / (4 * s_band ** 2)))))

# ---------------------------------------------------------------- pass 2: estimators
# the stack's reference for the width check: the median over a sample of tiles of each tile's median kappa
KREF = None
if not a.no_spatial:
    meds = []
    for tl1 in T1[::max(len(T1) // 10, 1)][:10]:
        tl = core.prepare(planes, tile_rep(tl1.t), a.lag, do_register=not a.no_register, chain=a.chain)
        use = [k for k in tl.near if abs(k - tl.D) <= a.cap * tl.step]
        sp, _d = core.spatial_estimates(tl, use, core.level_widths_from_rings(np.where(np.isfinite(s_ring), s_ring, np.nanmedian(s_ring))),
                                        mf_levels=a.mf_levels, em_smooth=a.em_smooth, want=(),
                                        v0=core.empirical_var_map(tl) if a.route == 'eng' else None)
        meds.append(sp['_kappa_med'])
    KREF = [float(v) for v in np.median(np.array(meds), 0)]
    print('width check reference (median kappa over %d tiles), levels 0 / 1 / 2: %s' % (len(meds), fz.fmt(KREF)), flush=True)
score = core.Score()
placebo = core.Score()
depth_err = []
kappa_stats = []
N = a.step
for ti, tl1 in enumerate(T1):
    f = ti % 2
    sr, sb = s_ring_fold[1 - f], s_band_fold[1 - f]
    sr = np.where(np.isfinite(sr), sr, np.nanmedian(sr))
    s_level = core.level_widths_from_rings(sr)
    tl = core.prepare(planes, tile_rep(tl1.t), a.lag, do_register=not a.no_register, chain=a.chain)
    near = tl.near
    for phase in range(N):
        ks_all = near[phase::N]
        if split == 'sites':
            sets = [ks_all]
        else:
            sets = [ks_all[0::2], ks_all[1::2]]
        halves = []
        for ks in sets:
            if len(ks) < 3:
                halves = None
                break
            # depth from this set's own planes (B1 + B2 power of the replica mean; its noise is under 2 %)
            e = np.array([fz.ring_sum(np.abs(sum(tl.F[k]) / tl.nrep) ** 2)[core.MID].sum() for k in ks])
            D, w, A = fz.gauss_peak(np.array(ks, float), e)
            if not np.isfinite(D) or abs(D - tl.D) > 3 * max(N, 1) * tl.step:
                D = tl.D
            depth_err.append(D - tl.D)
            est = core.fft_estimates(tl, ks, D, sr, sb, a.cap)
            pl = core.fft_estimates(tl, ks, D, sr, sb, a.cap, rng=rng, shuffle=True)
            est['placebo: matched, planes shuffled in depth'] = pl['matched, ring widths']
            if not a.no_spatial:
                use = [k for k in ks if abs(k - D) <= a.cap * tl.step]
                sp, Dh = core.spatial_estimates(tl, use, s_level, mf_levels=a.mf_levels, vscale=a.vscale, em_smooth=a.em_smooth,
                                                v0=core.empirical_var_map(tl) if a.route == 'eng' else None, kappa_ref=KREF)
                kap = sp.pop('_kappa')
                sp.pop('_kappa_med')
                c = slice(fz.M, fz.M + fz.T)
                kappa_stats.append([[float(np.median(kv[c, c] if lv == 0 else kv[fz.M >> lv:(fz.M + fz.T) >> lv, fz.M >> lv:(fz.M + fz.T) >> lv])),
                                     float(np.mean((kv[c, c] if lv == 0 else kv[fz.M >> lv:(fz.M + fz.T) >> lv, fz.M >> lv:(fz.M + fz.T) >> lv]) > 1.5))]
                                    for lv, kv in enumerate(kap)])
                for label, imgs in sp.items():
                    est['pyramid ' + label] = [fz.spec(im, tl.level) for im in imgs]
            halves.append(est)
        if halves is None:
            continue
        for label in halves[0]:
            if split == 'sites':
                FA, FB = halves[0][label][0], halves[0][label][1]
            else:
                FA = sum(halves[0][label]) / tl.nrep
                FB = sum(halves[1][label]) / tl.nrep
            score.add(label, FA, FB)
    if a.route == 'eng' and N == 1:
        for arm in ('fold', 'def'):
            if arm + '-even' in eng:
                score.add_img('engine ' + arm + ' (half stacks)', np.asarray(eng[arm + '-even'][tl1.t, :, :, 1], float),
                              np.asarray(eng[arm + '-odd'][tl1.t, :, :, 1], float), tl.level)
    print('estimators tile', tl1.t, flush=True)

print('\nPooled over %d tiles, split %s, step %d. Ratio of sums; reference = nearest plane.' % (len(T1), split, N))
rows = score.table('nearest plane')
core.print_table(rows, 'nearest plane')
if a.route == 'eng' and 'engine fold (half stacks)' in score.acc:
    print('\nThe same, reference = the engine fold (half stacks)')
    rows_e = score.table('engine fold (half stacks)')
    core.print_table(rows_e, 'engine fold')
else:
    print('\nThe same, reference = pyramid election' if 'pyramid election' in score.acc else '')
    rows_e = score.table('pyramid election') if 'pyramid election' in score.acc else {}
    if rows_e:
        core.print_table(rows_e, 'pyramid election')
if kappa_stats:
    ksn = np.array(kappa_stats)
    print('\nkappa (through-focus energy width over the tile\'s median width), levels 0 / 1 / 2: median %s; share above 1.5 %s' % (
        fz.fmt(np.median(ksn[:, :, 0], 0)), fz.fmt(np.mean(ksn[:, :, 1], 0))))
de = np.array(depth_err)
print('\ndepth from the estimator planes minus the full-density depth: rms %.3f planes, max %.2f' % (np.sqrt((de ** 2).mean()), np.abs(de).max()))

json.dump(dict(route=a.route, name=a.name, split=split, step=N, cap=a.cap, lag=a.lag, planes=planes,
               tiles=[dict(t=tl.t, D=tl.D, w=tl.w, level=tl.level, peak=tl.peak, shift_rms=tl.shift_rms, shift_slope=tl.shift_slope, kref=tl.kref, shifts=tl.shifts) for tl in T1],
               ring_f=fz.RING_F.tolist(), s_ring=s_ring.tolist(), s_ring_unregistered=s_ring0.tolist(),
               s_ring_folds=[s.tolist() for s in s_ring_fold], s_band=s_band.tolist(), s_band_unregistered=s_band0.tolist(),
               lag_table=lt, rows=rows, kappa=kappa_stats, kappa_ref=KREF, rows_vs_election=rows_e, depth_err_rms=float(np.sqrt((de ** 2).mean()))),
          open(a.out, 'w'), indent=1)

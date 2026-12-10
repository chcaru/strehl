"""Fusion lane: through-focus coherence per ring, and estimators scored by disjoint halves.

  python analyse.py <name> <out.json> [--cap 8] [--step 1]

Input: crops from batch.py (single planes p<k>, engine half-stack masters fold-even/odd and def-even/odd).
Per subject tile:
  1. depth D (planes): Gaussian fit of the B1+B2 cross power of adjacent planes;
  2. each plane's residual shift against the plane nearest D (phase correlation, 1/50 px): the placement the
     stack's map leaves locally;
  3. cross power of every pair of planes within +-LAG of D, per ring, as rendered and with residuals removed.
Pooled over tiles:
  4. per ring the coherent through-focus width s (amplitude h(j) = exp(-j^2 / 2 s^2), planes), fitted to
     X_ab = P_tile * h(a - D) h(b - D), a != b (products of different planes carry no noise);
  5. estimators built twice, from even and from odd planes (--step N keeps every Nth plane of each parity):
     nearest plane; per-ring matched filter sum h y / sum h^2 (widths from step 4 on the OTHER tiles, so a
     tile does not fit its own noise); the same with one width per band; a noise-free soft-power selector
     (weights h_B2^16, the election's best case); the engine's fold-only and default half-stack masters.
     Signal = cross spectrum of the two halves, noise = auto - cross.
"""
import argparse
import json

import numpy as np

import fz

ap = argparse.ArgumentParser()
ap.add_argument('name')
ap.add_argument('out')
ap.add_argument('--cap', type=float, default=8.0)
ap.add_argument('--lag', type=int, default=10)
ap.add_argument('--step', type=int, default=1)
ap.add_argument('--tiles', default='')
ap.add_argument('--no-engine', action='store_true')
a = ap.parse_args()

name = a.name
meta = fz.meta(name)
planes = fz.planes_available(name)
print('planes', planes[0], '..', planes[-1], len(planes), flush=True)
P = {k: fz.load(name, 'p%03d' % k) for k in planes}
eng = {}
if not a.no_engine:
    for tag in ('fold-even', 'fold-odd', 'def-even', 'def-odd', 'fold', 'def'):
        try:
            eng[tag] = fz.load(name, tag)
        except FileNotFoundError:
            pass
subj = [t for t, m in enumerate(meta) if m['kind'] == 'subject']
if a.tiles:
    subj = [int(v) for v in a.tiles.split(',')]
kz = np.array(planes, float)
RB = fz.BAND_OF_RING
MID = (RB == 0) | (RB == 1)

tiles = []
for t in subj:
    g = {k: fz.green(P[k], t) for k in planes}
    level = float(np.mean([g[k][fz.M:fz.M + fz.T, fz.M:fz.M + fz.T].mean() for k in planes]))
    peak = float(max(g[k].max() for k in planes))
    F = {k: fz.spec(g[k], level) for k in planes}
    adj = np.array([fz.cross(F[planes[i]], F[planes[i + 1]])[MID].sum() for i in range(len(planes) - 1)])
    D, w, A = fz.gauss_peak(kz[:-1] + 0.5, np.maximum(adj, 0))
    if not np.isfinite(D) or D < planes[0] + a.lag - 2 or D > planes[-1] - a.lag + 2:
        print('tile', t, 'skipped: depth', D, flush=True)
        continue
    kref = int(round(D))
    near = [k for k in planes if abs(k - D) <= a.lag + 0.5]
    sh = {}
    Fr = {}
    for k in near:
        if k == kref:
            sh[k] = (0.0, 0.0)
            Fr[k] = F[k]
            continue
        dy, dx = fz.register(g[kref], g[k])
        sh[k] = (dy, dx)
        Fr[k] = fz.spec(fz.shift_img(g[k], dy, dx), level)
    n = len(near)
    X = np.zeros((n, n, fz.NR))
    Xr = np.zeros((n, n, fz.NR))
    for i, ka in enumerate(near):
        for j, kb in enumerate(near):
            if j < i:
                X[i, j], Xr[i, j] = X[j, i], Xr[j, i]
                continue
            X[i, j] = fz.cross(F[ka], F[kb])
            Xr[i, j] = fz.cross(Fr[ka], Fr[kb])
    tiles.append(dict(t=t, D=D, w=w, level=level, peak=peak, near=near, sh=sh, X=X, Xr=Xr, F=F, Fr=Fr, g=g))
    print('tile %d D %.2f w %.2f level %.4f peak %.3f shifts rms %.3f px' % (
        t, D, w, level, peak, np.sqrt(np.mean([s[0] ** 2 + s[1] ** 2 for s in sh.values()]))), flush=True)

print(len(tiles), 'tiles kept', flush=True)


# ------------------------------------------------------------------ 4. coherent widths per ring
S_GRID = np.exp(np.linspace(np.log(0.8), np.log(30.0), 120))


def fit_widths(key, use):
    """-> s per ring (amplitude width, planes), pooled over the tiles in `use`."""
    out = np.zeros(fz.NR)
    for r in range(fz.NR):
        best, bs = np.inf, np.nan
        for s in S_GRID:
            tot = 0.0
            for tl in use:
                u = np.array(tl['near'], float) - tl['D']
                Mx = np.exp(-(u[:, None] ** 2 + u[None, :] ** 2) / (2 * s * s))
                off = ~np.eye(len(u), dtype=bool)
                x = tl[key][:, :, r][off]
                m = Mx[off]
                p = (x * m).sum() / (m * m).sum()
                tot += ((x - p * m) ** 2).sum() / max((x ** 2).sum(), 1e-30)
            if tot < best:
                best, bs = tot, s
        out[r] = bs
    return out


s_all = fit_widths('X', tiles)
s_all_r = fit_widths('Xr', tiles)
print('\nring f (cy/px), coherent amplitude width s (planes) as rendered / residuals removed; power FWHM = 1.665 s; EW = 1.772 s')
for r in range(fz.NR):
    print('  %.2f  %6.2f  %6.2f   EW %5.2f / %5.2f' % (fz.RING_F[r], s_all[r], s_all_r[r], 1.7725 * s_all[r], 1.7725 * s_all_r[r]))

# non-parametric: mean normalised cross power against the lag pair, bands
lagtab = {}
for key in ('X', 'Xr'):
    acc = {}
    for tl in tiles:
        near = tl['near']
        kref = int(round(tl['D']))
        i0 = near.index(kref)
        for b in range(3):
            xb = tl[key][:, :, RB == b].sum(2)
            # P from the two pairs straddling the reference: (kref-1, kref+1)
            if i0 - 1 < 0 or i0 + 1 >= len(near):
                continue
            p0 = xb[i0 - 1, i0 + 1]
            for j in range(1, a.lag):
                if i0 - j < 0 or i0 + j >= len(near):
                    continue
                acc.setdefault((b, j), []).append((xb[i0 - j, i0 + j], p0))
    lagtab[key] = {'%d,%d' % k: float(sum(v[0] for v in vs) / sum(v[1] for v in vs)) for k, vs in acc.items()}
print('\ncross power of planes (kref - j, kref + j) over (kref - 1, kref + 1), ratio of sums: B1 / B2 / B3')
for j in range(1, a.lag):
    print('  j %d   as rendered %s    residuals removed %s' % (
        j, fz.fmt([lagtab['X'].get('%d,%d' % (b, j), np.nan) for b in range(3)]),
        fz.fmt([lagtab['Xr'].get('%d,%d' % (b, j), np.nan) for b in range(3)])))

# ------------------------------------------------------------------ 5. estimators by halves
ring_of_bin = fz.S['prof']


def weights_field(s_ring, lagv):
    """Per FFT bin weight exp(-lag^2 / 2 s^2), s by the bin's ring (bins outside the rings: the nearest ring)."""
    fr = np.hypot(fz.FY, fz.FX)
    idx = np.clip(np.digitize(fr, fz.bands.PROFILE_EDGES) - 1, 0, fz.NR - 1)
    s = s_ring[idx]
    return np.exp(-lagv ** 2 / (2 * s * s))


def depth_of(tl, ks, key):
    """Depth from one parity's own planes (B1+B2 auto power; noise is under 2 % of it there)."""
    e = np.array([fz.ring_sum(np.abs(tl[key][k]) ** 2)[MID].sum() for k in ks])
    D, w, A = fz.gauss_peak(np.array(ks, float), e)
    return D if np.isfinite(D) else tl['D']


EST = ['nearest plane', 'mean of 2 nearest', 'soft power 8 (noise-free weights)', 'matched, band widths', 'matched, ring widths',
       'matched, ring widths, cap 4']
res = {}


def add(label, sig, noi):
    r = res.setdefault(label, {'sig': np.zeros(fz.NR), 'noi': np.zeros(fz.NR), 'n': 0})
    r['sig'] += sig
    r['noi'] += noi
    r['n'] += 1


for variant, key, xkey in (('as rendered', 'F', 'X'), ('residuals removed', 'Fr', 'Xr')):
    for ti, tl in enumerate(tiles):
        others = [o for o in tiles if o is not tl]
        s_ring = fit_widths(xkey, others) if len(others) >= 3 else (s_all if key == 'F' else s_all_r)
        s_band = np.array([np.exp(np.mean(np.log(s_ring[RB == b]))) for b in range(3)])
        s_ring_band = np.array([s_band[max(RB[r], 0)] for r in range(fz.NR)])
        halves = {}
        for par in (0, 1):
            ks = [k for k in tl['near'] if k % 2 == par][::a.step]
            if a.step > 1:
                # keep the phase that includes the plane nearest D for this parity (a fair sparse stack)
                best = min((k for k in tl['near'] if k % 2 == par), key=lambda k: abs(k - tl['D']))
                allp = [k for k in tl['near'] if k % 2 == par]
                i0 = allp.index(best) % a.step
                ks = allp[i0::a.step]
            D = depth_of(tl, ks, key)
            lag = {k: k - D for k in ks}
            order = sorted(ks, key=lambda k: abs(lag[k]))
            h = {}
            h['nearest plane'] = tl[key][order[0]]
            h['mean of 2 nearest'] = 0.5 * (tl[key][order[0]] + tl[key][order[1]])
            for label, sr, cap, power in (('soft power 8 (noise-free weights)', s_ring_band, a.cap, 16),
                                          ('matched, band widths', s_ring_band, a.cap, 1),
                                          ('matched, ring widths', s_ring, a.cap, 1),
                                          ('matched, ring widths, cap 4', s_ring, 4.0, 1)):
                num = 0
                den = 0
                for k in ks:
                    if abs(lag[k]) > cap:
                        continue
                    if power == 16:
                        # the election weighs every fine band by the half-resolution luma band's energy (B2)
                        wf = np.exp(-lag[k] ** 2 / (2 * s_band[1] ** 2)) ** 16
                        num = num + wf * tl[key][k]
                        den = den + wf
                    else:
                        wf = weights_field(sr, lag[k])
                        num = num + wf * tl[key][k]
                        den = den + wf * wf
                h[label] = num / den
            halves[par] = h
        for label in EST:
            sig, noi = fz.snr_from_pair(halves[0][label], halves[1][label])
            add(variant + ' | ' + label, sig, noi)
        if variant == 'as rendered' and eng and a.step == 1:
            t = tl['t']
            for arm in ('fold', 'def'):
                if arm + '-even' in eng:
                    FA = fz.spec(fz.green(eng[arm + '-even'], t), tl['level'])
                    FB = fz.spec(fz.green(eng[arm + '-odd'], t), tl['level'])
                    sig, noi = fz.snr_from_pair(FA, FB)
                    add('engine ' + arm + ' halves', sig, noi)
        print('estimators', variant, 'tile', tl['t'], flush=True)

print('\nPooled over tiles (ratio of sums). SNR = signal / noise power per band; rel = SNR over the nearest plane (as rendered)')
base = res['as rendered | nearest plane']
bsnr = fz.band_sum(base['sig']) / fz.band_sum(base['noi'])
rows = {}
for label, r in res.items():
    sb, nb = fz.band_sum(r['sig']), fz.band_sum(r['noi'])
    snr = sb / nb
    rows[label] = dict(signal=sb.tolist(), noise=nb.tolist(), snr=snr.tolist(), rel=(snr / bsnr).tolist(),
                       ring_snr=(r['sig'] / np.maximum(r['noi'], 1e-30)).tolist(), ring_sig=r['sig'].tolist(), ring_noise=r['noi'].tolist(), n=r['n'])
    print('  %-52s n %2d  SNR B1/B2/B3 %s   rel %s   signal rel %s' % (
        label, r['n'], fz.fmt(snr, '%8.2f'), fz.fmt(snr / bsnr, '%5.2f'), fz.fmt(sb / fz.band_sum(base['sig']), '%5.3f')))

json.dump({'name': name, 'cap': a.cap, 'step': a.step, 'planes': planes,
           'tiles': [dict(t=tl['t'], D=tl['D'], w=tl['w'], level=tl['level'], peak=tl['peak'],
                          shifts={str(k): v for k, v in tl['sh'].items()}) for tl in tiles],
           'ring_f': fz.RING_F.tolist(), 's_ring': s_all.tolist(), 's_ring_registered': s_all_r.tolist(),
           'lag_table': lagtab, 'estimators': rows}, open(a.out, 'w'), indent=1)

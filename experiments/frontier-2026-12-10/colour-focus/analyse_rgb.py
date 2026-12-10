"""Colour-focus lane: through-focus fits per tile, band and channel from measure_rgb.py's planes.

  python analyse_rgb.py <measure folder> <label> <out json> [--plant N] [--min-snr 8]

For every tile, band (B1, B2, B3) and channel (R, G, Ga, Gb, B) the adjacent-plane cross-power
``pair`` (signal only, see measure_rgb.py) against the pair's mid focus position is fitted with
  P(z) = A exp(-4 ln2 (z - z0)^2 / W^2) + C
(W = full width at half maximum of the POWER curve, lens units). Entries whose tile has a clipped
sample in either plane of the pair are left out.

Subject tiles (per band): green's fit converged, its peak inside the run by 2 pairs, W between 1.5
and 40 steps, A above ``min-snr`` times the scatter of the fit residual, at least 8 points, and an
unclipped pair within W/4 of the peak. A colour's fit at a subject tile is kept under the same rules.

Reported: d_c = z0_c - z0_G per tile and band (median, 16-84 %, bootstrap se of the median over
tiles), the widths, and the cost of taking the colour at green's focus:
  kept_fit  = exp(-4 ln2 d^2 / W_c^2)                  (from the fits)
  kept_data = (pair_c interpolated at z0_G - C) / A    (from the points; no Gaussian assumed for the drop)
Controls: Ga against Gb (same estimator, independent sites; must read 0), and ``--plant N``: the red
series re-indexed by N planes before fitting (must read back N steps against the unplanted run).
"""
import argparse
import glob
import json
import pathlib
import sys

import numpy as np
from scipy.optimize import least_squares

CH = ('R', 'G', 'Ga', 'Gb', 'B')
BN = ('B1', 'B2', 'B3')
LN4 = 4 * np.log(2)


def load(folder):
    # several folders (a stack captured in chunks), comma-separated: pairs exist only inside a chunk
    files, P, chunk_of = [], [], []
    for ci, one in enumerate(str(folder).split(',')):
        fs = sorted(glob.glob(str(pathlib.Path(one) / 'p*.npz')))
        files += fs
        for f in fs:
            p = np.load(f)
            if 'pair_G' in p.files:
                P.append(p)
                chunk_of.append(ci)
    z = np.array([0.5 * (float(p['target']) + float(p['prev_target'])) for p in P])
    step = np.array([float(p['target']) - float(p['prev_target']) for p in P])
    out = {'z': z, 'step': float(np.median(np.abs(step))), 'sign': float(np.sign(np.median(step))),
           'planes': np.array([int(p['plane']) for p in P]), 'files': files}
    for c in CH:
        out['pair_' + c] = np.stack([p['pair_' + c] for p in P]).astype(np.float64)       # planes, ny, nx, 3
    for c in ('R', 'Ga', 'Gb', 'B'):
        out['level_' + c] = np.stack([0.5 * (p['level_' + c] + p['prev_level_' + c]) for p in P]).astype(np.float64)
        out['auto_' + c] = np.stack([p['auto_' + c] for p in P]).astype(np.float64)
    out['level_G'] = 0.5 * (out['level_Ga'] + out['level_Gb'])
    out['own'] = all('pairx_R' in p.files for p in P)
    if out['own']:
        for c in ('R', 'B'):
            out['pairx_' + c] = np.stack([p['pairx_' + c] for p in P]).astype(np.float64)
    clip_by_plane = {}
    for ci, one in enumerate(str(folder).split(',')):
        for f in sorted(glob.glob(str(pathlib.Path(one) / 'p*.npz'))):
            p = np.load(f)
            clip_by_plane[(ci, int(p['plane']))] = p['clip']
    out['clip'] = np.stack([np.maximum(clip_by_plane[(ci, int(p['plane']))], clip_by_plane.get((ci, int(p['prev_plane'])), clip_by_plane[(ci, int(p['plane']))]))
                            for ci, p in zip(chunk_of, P)])
    out['shift_q'] = np.stack([p['shift_q'] for p in P])
    out['shift'] = np.stack([p['shift'] for p in P])
    out['lat_R'] = np.stack([p['lat_R'] for p in P])
    out['lat_B'] = np.stack([p['lat_B'] for p in P])
    out['latq_R'] = np.stack([p['latq_R'] for p in P])
    out['latq_B'] = np.stack([p['latq_B'] for p in P])
    out['ztarget'] = np.array([float(p['target']) for p in P])
    return out


def fit_curve(z, y, step):
    """-> dict(z0, W, A, C, resid, n) or None."""
    ok = np.isfinite(y)
    if ok.sum() < 8:
        return None
    z, y = z[ok], y[ok]
    order = np.argsort(z)
    z, y = z[order], y[order]
    # initial guess from a lightly smoothed curve
    ys = np.convolve(y, np.ones(3) / 3, mode='same')
    k = int(np.argmax(ys))
    c0 = np.percentile(y, 10)
    a0 = max(ys[k] - c0, 1e-12)
    above = ys - c0 > 0.5 * a0
    w0 = max(above.sum() * np.median(np.diff(z)) if len(z) > 1 else step, 2 * step)
    scale = a0

    def res(p):
        return (p[2] * np.exp(-LN4 * (z - p[0]) ** 2 / p[1] ** 2) + p[3] - y) / scale

    try:
        r = least_squares(res, [z[k], w0, a0, c0], bounds=([z[0] - 5 * step, 0.5 * step, 0, -np.inf],
                                                          [z[-1] + 5 * step, 400 * step, np.inf, np.inf]),
                          loss='soft_l1', f_scale=0.1, max_nfev=200)
    except Exception:
        return None
    if not r.success:
        return None
    z0, W, A, C = r.x
    rr = (A * np.exp(-LN4 * (z - z0) ** 2 / W ** 2) + C - y)
    return {'z0': float(z0), 'W': float(W), 'A': float(A), 'C': float(C),
            'resid': float(1.4826 * np.median(np.abs(rr - np.median(rr)))), 'n': int(len(z)),
            'zlo': float(z[0]), 'zhi': float(z[-1])}


def accept(f, z, y, step, min_snr):
    if f is None:
        return False
    if not (1.5 * step <= f['W'] <= 40 * step):
        return False
    if not (f['zlo'] + 2 * step <= f['z0'] <= f['zhi'] - 2 * step):
        return False
    if f['A'] < min_snr * max(f['resid'], 1e-30):
        return False
    ok = np.isfinite(y)
    if not (np.abs(z[ok] - f['z0']) <= max(f['W'] / 4, step)).any():
        return False
    return True


def interp_at(z, y, z0):
    ok = np.isfinite(y)
    if ok.sum() < 2:
        return np.nan
    zz, yy = z[ok], y[ok]
    o = np.argsort(zz)
    zz, yy = zz[o], yy[o]
    if not (zz[0] <= z0 <= zz[-1]):
        return np.nan
    # quadratic through the three nearest points (a noisy curve near its flank)
    k = np.argsort(np.abs(zz - z0))[:3]
    if len(k) < 3:
        return float(np.interp(z0, zz, yy))
    co = np.polyfit(zz[k] - z0, yy[k], 2)
    return float(co[-1])


def med_ci(v, n_boot=400, seed=0):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return None
    rng = np.random.default_rng(seed)
    b = np.median(rng.choice(v, (n_boot, len(v))), axis=1)
    return {'median': float(np.median(v)), 'p16': float(np.percentile(v, 16)), 'p84': float(np.percentile(v, 84)),
            'se': float(b.std()), 'n': int(len(v))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('label')
    ap.add_argument('out')
    ap.add_argument('--plant', type=int, default=0)
    ap.add_argument('--min-snr', type=float, default=8.0)
    ap.add_argument('--share-r', type=float, default=0.18, help='green-band share of red raw signal (optics.rs ColourComponents)')
    ap.add_argument('--share-b', type=float, default=0.17)
    a = ap.parse_args()
    D = load(a.folder)
    z, step = D['z'], D['step']
    npl, ny, nx = D['clip'].shape
    if a.plant:
        # red re-indexed by N planes: red(k) := red(k + N) (so its peak moves by -N steps in z order of planes)
        r = np.full_like(D['pair_R'], np.nan)
        if a.plant > 0:
            r[:-a.plant] = D['pair_R'][a.plant:]
        else:
            r[-a.plant:] = D['pair_R'][:a.plant]
        D['pair_R'] = r
    extra = ()
    if D['own'] and not a.plant:
        # the own bands: the channel less the green-band light its filter passes (c - s G)
        for c, sh in (('R', a.share_r), ('B', a.share_b)):
            D['pair_' + c + 'o'] = D['pair_' + c] - sh * D['pairx_' + c] + sh * sh * D['pair_G']
        extra = ('Ro', 'Bo')
    clipped = D['clip'] > 0
    tiles = []
    for j in range(ny):
        for i in range(nx):
            rec = {'j': j, 'i': i, 'level': {c: float(np.nanmedian(D['level_' + c][:, j, i])) for c in ('R', 'G', 'B')}, 'bands': {}}
            any_ok = False
            for b, bn in enumerate(BN):
                yg = D['pair_G'][:, j, i, b].copy()
                yg[clipped[:, j, i]] = np.nan
                fg = fit_curve(z, yg, step)
                if not accept(fg, z, yg, step, a.min_snr):
                    continue
                entry = {'G': fg}
                for c in ('R', 'Ga', 'Gb', 'B') + extra:
                    y = D['pair_' + c][:, j, i, b].copy()
                    y[clipped[:, j, i]] = np.nan
                    f = fit_curve(z, y, step)
                    if accept(f, z, y, step, a.min_snr):
                        f['at_green'] = interp_at(z, y, fg['z0'])
                        f['at_own'] = interp_at(z, y, f['z0'])
                        entry[c] = f
                entry['G']['at_own'] = interp_at(z, yg, fg['z0'])
                rec['bands'][bn] = entry
                any_ok = True
            if any_ok:
                # in-plane lateral colour at green's and at the colour's own focus (B1 fit)
                e = rec['bands'].get('B1') or rec['bands'].get('B2')
                if e:
                    for c in ('R', 'B'):
                        kg = int(np.argmin(np.abs(D['ztarget'] - e['G']['z0'])))
                        rec['lat_' + c + '_at_green'] = [float(v) for v in D['lat_' + c][kg, j, i]] + [float(D['latq_' + c][kg, j, i])]
                        if c in e:
                            kc = int(np.argmin(np.abs(D['ztarget'] - e[c]['z0'])))
                            rec['lat_' + c + '_at_own'] = [float(v) for v in D['lat_' + c][kc, j, i]] + [float(D['latq_' + c][kc, j, i])]
                tiles.append(rec)
    # summaries
    summ = {'label': a.label, 'shares': [a.share_r, a.share_b] if extra else None, 'step': step, 'sign': D['sign'], 'pairs': int(npl), 'tiles': len(tiles), 'plant': a.plant, 'bands': {}}
    cy, cx = (ny - 1) / 2.0, (nx - 1) / 2.0
    rmax = np.hypot(cy, cx)
    for bn in BN:
        S = {}
        sel = [t for t in tiles if bn in t['bands']]
        S['green_tiles'] = len(sel)
        S['W_G'] = med_ci([t['bands'][bn]['G']['W'] for t in sel])
        for c in ('R', 'B', 'Ga', 'Gb') + extra:
            have = [t for t in sel if c in t['bands'][bn]]
            ref = 'Gb' if c == 'Ga' else 'G'
            if c == 'Ga':
                have = [t for t in have if 'Gb' in t['bands'][bn]]
            if c == 'Gb':
                continue
            d = np.array([t['bands'][bn][c]['z0'] - t['bands'][bn][ref]['z0'] for t in have])
            W = np.array([t['bands'][bn][c]['W'] for t in have])
            kept_fit = np.exp(-LN4 * d ** 2 / W ** 2)
            kept_data = np.array([(t['bands'][bn][c]['at_green'] - t['bands'][bn][c]['C']) / t['bands'][bn][c]['A'] for t in have]) if c != 'Ga' else np.array([])
            A = np.array([t['bands'][bn][c]['A'] for t in have])
            S[c] = {'d_units': med_ci(d), 'd_planes': med_ci(d / step), 'W': med_ci(W),
                    'kept_fit': med_ci(kept_fit), 'kept_data': med_ci(kept_data) if len(kept_data) else None,
                    'kept_fit_power_weighted': float((kept_fit * A).sum() / A.sum()) if len(A) else None,
                    'kept_data_power_weighted': float(np.nansum(kept_data * A) / np.nansum(A[np.isfinite(kept_data)])) if len(kept_data) else None}
            if c in ('R', 'B', 'Ro', 'Bo') and len(have) >= 12:
                rr = np.array([np.hypot(t['j'] - cy, t['i'] - cx) / rmax for t in have])
                yy = np.array([(t['j'] - cy) / rmax for t in have])
                xx = np.array([(t['i'] - cx) / rmax for t in have])
                Amat = np.stack([np.ones_like(rr), rr ** 2, yy, xx], 1)
                sol, *_ = np.linalg.lstsq(Amat, d, rcond=None)
                S[c]['field_fit_units'] = {'centre': float(sol[0]), 'r2': float(sol[1]), 'tilt_y': float(sol[2]), 'tilt_x': float(sol[3]),
                                           'resid_rms': float(np.sqrt(np.mean((Amat @ sol - d) ** 2)))}
                S[c]['by_radius'] = [{'r': [lo, hi], **(med_ci(d[(rr >= lo) & (rr < hi)]) or {})}
                                     for lo, hi in ((0, 0.33), (0.33, 0.66), (0.66, 1.01)) if ((rr >= lo) & (rr < hi)).sum() >= 3]
        summ['bands'][bn] = S
    json.dump({'summary': summ, 'tiles': tiles}, open(a.out, 'w'))

    def f(m, k='median', nd=2):
        return 'n/a' if not m else ('%.*f' % (nd, m[k]))

    print('==', a.label, 'step', step, 'units; pairs', npl, 'subject tiles (any band)', len(tiles), 'plant', a.plant)
    for bn in BN:
        S = summ['bands'][bn]
        print(' %s: green tiles %d, W_G %s units' % (bn, S['green_tiles'], f(S['W_G'], nd=1)))
        for c in ('Ga', 'R', 'B', 'Ro', 'Bo'):
            if c not in S or not S[c]['d_units']:
                continue
            s = S[c]
            print('   %-2s d = %s units (%s planes) [16-84 %%: %s..%s] se %s n %d | W %s | kept fit %s data %s | pw-weighted fit %s data %s'
                  % (c if c != 'Ga' else 'Ga-Gb', f(s['d_units']), f(s['d_planes']), f(s['d_units'], 'p16'), f(s['d_units'], 'p84'),
                     f(s['d_units'], 'se'), s['d_units']['n'], f(s['W'], nd=1), f(s['kept_fit'], nd=3),
                     f(s['kept_data'], nd=3) if s['kept_data'] else 'n/a',
                     ('%.3f' % s['kept_fit_power_weighted']) if s['kept_fit_power_weighted'] is not None else 'n/a',
                     ('%.3f' % s['kept_data_power_weighted']) if s['kept_data_power_weighted'] is not None else 'n/a'))
            if 'field_fit_units' in s:
                ff = s['field_fit_units']
                print('       field: centre %.1f, r^2 %.1f, tilt y %.1f x %.1f units (resid rms %.1f); by radius: %s'
                      % (ff['centre'], ff['r2'], ff['tilt_y'], ff['tilt_x'], ff['resid_rms'],
                         ' '.join('%s:%s(n%d)' % (r['r'], ('%.1f' % r['median']) if 'median' in r else 'n/a', r.get('n', 0)) for r in s['by_radius'])))


if __name__ == '__main__':
    main()

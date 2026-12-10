"""Sensor model from repeated frames of a smooth (fully defocused) field and from darks.

  python ptc.py flat <tag> [<tag> ...]     photon transfer, halves step, row/column structure
  python ptc.py dark <tag> [<tag> ...]     dark level, temporal and fixed structure, hot sites

Reads tonight's captures by tag from C:/strehl-scratch/frontier/rig/captures.json; writes
results/<tag>.json beside this file.

Method (flat). Frames of one exposure are compared in consecutive pairs (A, B) per CFA plane (R, G1, G2,
B; half resolution). The lamp's brightness moves a few percent between frames and the field is not flat, so
the pair difference D = A - k B (k = ratio of plane means) still holds a smooth residual; it is removed by
subtracting D's 33 x 33 box mean. Temporal variance per site = var(D_hp) / (1 + k^2), binned by the pair's
mean level in 40 log-spaced bins (bins need 20000 sites). Fit var = gain * S + read^2 by weighted least
squares over bins below 12000 DN. Controls: (1) a synthetic Poisson + Gaussian pair with known gain and
read noise through the same code (`python ptc.py plant`); (2) G1 against G2 fits must agree.

Halves: the ratio of 64 x 64 block means A / B per plane, median over the left and over the right half of
the sensor's columns; and the column profile of that ratio (median over rows) across the centre.
Rows / columns: the row means and column means of D_hp, their standard deviation against the white
expectation sigma / sqrt(n).
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'rig'))
import measure as M  # noqa: E402

CAPS = pathlib.Path('C:/strehl-scratch/frontier/rig/captures.json')
OUT = HERE / 'results'
OUT.mkdir(exist_ok=True)


def by_tag(tag):
    for row in json.loads(CAPS.read_text())['captures']:
        if row['tag'] == tag:
            return row
    raise SystemExit('no capture tagged ' + tag)


def planes_of(cfa):
    return {'R': cfa[0::2, 0::2], 'G1': cfa[0::2, 1::2], 'G2': cfa[1::2, 0::2], 'B': cfa[1::2, 1::2]}


def hp(d, n=33):
    return d - ndimage.uniform_filter(d, n, mode='nearest')


def ptc_pair(a, b, bins):
    k = float(a.mean() / b.mean())
    d = hp(a - k * b)
    m = 0.5 * (a + k * b)
    v = d * d / (1.0 + k * k)
    # drop a border the box mean handles badly and any clipped neighbourhood
    sl = (slice(40, -40), slice(40, -40))
    m, v = m[sl].ravel(), v[sl].ravel()
    idx = np.digitize(m, bins) - 1
    ok = (idx >= 0) & (idx < len(bins) - 1)
    n = np.bincount(idx[ok], minlength=len(bins) - 1)
    sv = np.bincount(idx[ok], weights=v[ok], minlength=len(bins) - 1)
    sm = np.bincount(idx[ok], weights=m[ok], minlength=len(bins) - 1)
    return n, sv, sm, k, d


def fit_line(S, V, N, top=12000.0):
    use = (N >= 20000) & (S < top) & (S > 0)
    if use.sum() < 3:
        return None
    w = N[use] / np.maximum(V[use], 1e-9) ** 2
    A = np.stack([S[use], np.ones(use.sum())], 1)
    W = np.sqrt(w)[:, None]
    coef, *_ = np.linalg.lstsq(A * W, V[use] * W[:, 0], rcond=None)
    return float(coef[0]), float(coef[1]), int(use.sum())


def flat(tag):
    row = by_tag(tag)
    fr = M.frames_of(row['folder'])
    groups = {}
    for f in fr:
        groups.setdefault(f[4], []).append(f[1])
    bins = np.concatenate([[-50, 2, 5], np.geomspace(10, 16000, 40)])
    res = {'tag': tag, 'folder': row['folder'], 'iso': row['iso'], 'f_number': row['f_number'], 'exposures': {}}
    for code, names in groups.items():
        sec = (code >> 16) / (code & 0xFFFF)
        frames = [M.load(row['folder'], n) for n in names]
        P = [planes_of(d['cfa']) for d in frames]
        out = {'seconds': sec, 'frames': names, 'planes': {}, 'pairs': []}
        for ch in ('R', 'G1', 'G2', 'B'):
            N = np.zeros(len(bins) - 1)
            SV = np.zeros_like(N)
            SM = np.zeros_like(N)
            for i in range(len(P) - 1):
                n, sv, sm, k, d = ptc_pair(P[i][ch], P[i + 1][ch], bins)
                N += n
                SV += sv
                SM += sm
            with np.errstate(invalid='ignore', divide='ignore'):
                S, V = SM / N, SV / N
            fit = fit_line(S, V, N)
            out['planes'][ch] = {'level': [None if not np.isfinite(x) else float(x) for x in S],
                                 'var': [None if not np.isfinite(x) else float(x) for x in V],
                                 'n': N.tolist(), 'fit_gain_read2_bins': fit}
        # halves, rows, columns on green 1 (and all planes for the halves)
        for i in range(len(P) - 1):
            pr = {'pair': [names[i], names[i + 1]]}
            for ch in ('R', 'G1', 'G2', 'B'):
                a, b = P[i][ch], P[i + 1][ch]
                H, W = a.shape
                bh, bw = H // 64, W // 64
                A = a[:bh * 64, :bw * 64].reshape(bh, 64, bw, 64).mean((1, 3))
                B = b[:bh * 64, :bw * 64].reshape(bh, 64, bw, 64).mean((1, 3))
                lit = (A > 200) & (B > 200)
                r = np.where(lit, A / np.maximum(B, 1e-6), np.nan)
                half = bw // 2
                left, right = np.nanmedian(r[:, :half]), np.nanmedian(r[:, half:])
                prof = np.nanmedian(r, 0)
                # the step at the centre against the local trend: mean of 6 blocks either side
                step = float(np.nanmean(prof[half:half + 6]) / np.nanmean(prof[half - 6:half]))
                # control: the same step measured at the quarter and three-quarter columns
                q1, q3 = bw // 4, 3 * bw // 4
                ctrl = [float(np.nanmean(prof[q:q + 6]) / np.nanmean(prof[q - 6:q])) for q in (q1, q3)]
                top, bot = np.nanmedian(r[:bh // 2]), np.nanmedian(r[bh // 2:])
                pr[ch] = {'overall': float(np.nanmedian(r)), 'left': float(left), 'right': float(right),
                          'centre_step': step, 'control_steps': ctrl, 'top': float(top), 'bottom': float(bot),
                          'profile': [None if not np.isfinite(x) else round(float(x), 5) for x in prof]}
            a, b = P[i]['G1'], P[i + 1]['G1']
            k = float(a.mean() / b.mean())
            d = hp(a - k * b)[40:-40, 40:-40]
            sig = float(d.std())
            rows, cols = d.mean(1), d.mean(0)
            pr['rowcol'] = {'sigma_site': sig, 'rows_sd': float(rows.std()), 'rows_white': sig / np.sqrt(d.shape[1]),
                            'cols_sd': float(cols.std()), 'cols_white': sig / np.sqrt(d.shape[0])}
            out['pairs'].append(pr)
        res['exposures']['%g' % sec] = out
        g = out['planes']['G1']['fit_gain_read2_bins']
        g2 = out['planes']['G2']['fit_gain_read2_bins']
        print(tag, 'ISO', row['iso'], '%g s' % sec, 'G1 gain %.4f DN/e-1 read^2 %.2f' % (g[0], g[1]) if g else g,
              '| G2 gain %.4f read^2 %.2f' % (g2[0], g2[1]) if g2 else g2)
        for pr in out['pairs']:
            h = pr['G1']
            rc = pr['rowcol']
            print('   pair overall %.4f left %.4f right %.4f centre step %.4f (controls %.4f %.4f) top %.4f bottom %.4f | rows sd %.3f (white %.3f) cols sd %.3f (white %.3f)'
                  % (h['overall'], h['left'], h['right'], h['centre_step'], h['control_steps'][0], h['control_steps'][1],
                     h['top'], h['bottom'], rc['rows_sd'], rc['rows_white'], rc['cols_sd'], rc['cols_white']))
    (OUT / (tag + '.json')).write_text(json.dumps(res))


def dark(tag):
    row = by_tag(tag)
    fr = M.frames_of(row['folder'])
    groups = {}
    for f in fr:
        groups.setdefault(f[4], []).append(f[1])
    res = {'tag': tag, 'folder': row['folder'], 'iso': row['iso'], 'exposures': {}}
    for code, names in groups.items():
        sec = (code >> 16) / (code & 0xFFFF)
        P = [planes_of(M.load(row['folder'], n)['cfa']) for n in names]
        out = {'seconds': sec, 'frames': names, 'planes': {}}
        for ch in ('R', 'G1', 'G2', 'B'):
            st = np.stack([p[ch] for p in P])
            mean = st.mean(0)
            # temporal sd from consecutive differences (robust to fixed pattern)
            dif = np.diff(st, axis=0) / np.sqrt(2.0)
            t_sd = float(np.sqrt((dif ** 2).mean()))
            t_mad = float(1.4826 * np.median(np.abs(dif - np.median(dif))))
            rows_t = float(dif.mean(2).std())      # per-frame row offsets (temporal)
            cols_t = float(dif.mean(1).std())
            rows_f = float(mean.mean(1).std())     # fixed row pattern in the mean dark
            cols_f = float(mean.mean(0).std())
            fixed = float(np.sqrt(max(mean.var() - t_sd ** 2 / len(P), 0.0)))
            med = float(np.median(mean))
            hot5 = int((mean > med + 5 * t_sd).sum())
            hot50 = int((mean > med + 50).sum())
            hot500 = int((mean > med + 500).sum())
            half = mean.shape[1] // 2
            out['planes'][ch] = {'mean': float(mean.mean()), 'median': med, 'temporal_sd': t_sd, 'temporal_mad_sd': t_mad,
                                 'rows_temporal_sd': rows_t, 'rows_white': t_sd / np.sqrt(mean.shape[1]),
                                 'cols_temporal_sd': cols_t, 'cols_white': t_sd / np.sqrt(mean.shape[0]),
                                 'rows_fixed_sd': rows_f, 'cols_fixed_sd': cols_f, 'fixed_sd': fixed,
                                 'left_mean': float(mean[:, :half].mean()), 'right_mean': float(mean[:, half:].mean()),
                                 'frame_means': [float(s.mean()) for s in st],
                                 'hot_over_5sd': hot5, 'hot_over_50dn': hot50, 'hot_over_500dn': hot500, 'sites': int(mean.size)}
        res['exposures']['%g' % sec] = out
        g = out['planes']['G1']
        print(tag, 'ISO', row['iso'], '%g s' % sec, 'G1 mean %.3f temporal sd %.3f (mad %.3f) | rows t %.3f (white %.4f) cols t %.3f (white %.4f) | fixed rows %.3f cols %.3f all %.3f | L %.3f R %.3f | hot >5sd %d >50 %d >500 %d of %d'
              % (g['mean'], g['temporal_sd'], g['temporal_mad_sd'], g['rows_temporal_sd'], g['rows_white'], g['cols_temporal_sd'],
                 g['cols_white'], g['rows_fixed_sd'], g['cols_fixed_sd'], g['fixed_sd'], g['left_mean'], g['right_mean'],
                 g['hot_over_5sd'], g['hot_over_50dn'], g['hot_over_500dn'], g['sites']))
    (OUT / (tag + '.json')).write_text(json.dumps(res))


def plant():
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:1500, 0:2200]
    base = 20 + 9000 * np.exp(-((xx - 700) / 900.0) ** 2 - ((yy - 800) / 700.0) ** 2)   # electrons / gain
    gain, read = 0.41, 1.35
    bins = np.concatenate([[-50, 2, 5], np.geomspace(10, 16000, 40)])
    N = np.zeros(len(bins) - 1)
    SV = np.zeros_like(N)
    SM = np.zeros_like(N)
    for lamp in (1.0, 1.03):
        a = (rng.poisson(base / gain) * gain + rng.normal(0, read, base.shape)).astype(np.float32)
        b = (rng.poisson(base * lamp / gain) * gain + rng.normal(0, read, base.shape)).astype(np.float32)
        n, sv, sm, k, d = ptc_pair(a, b, bins)
        N += n
        SV += sv
        SM += sm
    fit = fit_line(SM / np.maximum(N, 1), SV / np.maximum(N, 1), N)
    print('plant: gain %.4f (true %.4f) read %.3f (true %.3f) bins %d' % (fit[0], gain, np.sqrt(max(fit[1], 0)), read, fit[2]))


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'plant':
        plant()
    else:
        for t in sys.argv[2:]:
            {'flat': flat, 'dark': dark}[op](t)

"""Optics lane: read r1-transfer.json (r1_transfer.py) as transfers.

  python r1_model.py <r1-transfer.json> <out.json>

1. The f/11 cutoff, model-free: the cube root of the in-focus signal per frequency, linear in f near
   a diffraction cutoff, extrapolated to zero (the engine's `cube_root_cutoff` idea, on rings where
   the signal is at least 20x its pooled error). N_eff(f/11) = pitch / (lambda fc); the other
   apertures' diffraction cutoffs follow as fc x 11 / N.
2. The object spectrum from f/11 taken as diffraction limited: O(f) = S11(f) / [MTF_diff(f/fc11)
   sinc(f)]^2, a power law fitted over 0.06-0.20 cy/px, extrapolated above.
3. Each aperture's absolute transfer MTF_N(f) = sqrt(S_N / O) / sinc, against its own diffraction
   MTF: the aberration factor. A ring's S_N is read at that ring's own best focus (pooled profile).
4. Signal-to-noise per exposure second against f/8: one group's shot-limited SNR power goes as
   contrast power x level, so the ratio per second is (S_N / S_8) x (level_N / level_8) x
   (shutter_8 / shutter_N), with the arms' measured levels and the camera's shutters.
5. What the engine's one-parameter fit (`fit_cutoff`: A f^-alpha [MTF_diff(f/fc) sinc(f)]^2 in the
   cube-root domain over 0.20-0.49) returns on each aperture's spectrum, against the physical cutoff.
"""
import json
import sys

import numpy as np

PITCH = 3.76      # um
LAM_G = 0.535     # um, the engine's nominal green
NOM = {'f56a': 5.657, 'f63': 6.35, 'f71': 7.127, 'f8': 8.0, 'f11': 11.314, 'f11iso': 11.314, 'f56b': 5.657}  # true third-stop f-numbers
SHUT = {'f56a': 0.25, 'f63': 1 / 3, 'f71': 0.4, 'f8': 0.5, 'f11': 1.0, 'f11iso': 0.25, 'f56b': 0.25}


def mtf_diff(s):
    s = np.clip(s, 0, 1)
    return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def ring_bins(f, n=256):
    """Number of 2-D frequencies in the 0.02 ring at centre f with the axis bins (1.5) left out."""
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    fr = np.hypot(fy, fx)
    axis = (np.abs(fy) < 1.5 / n) | (np.abs(fx) < 1.5 / n)
    return int(((fr >= f - 0.01) & (fr < f + 0.01) & ~axis).sum())


def fit_cutoff(c, s):
    """The engine's fit_cutoff on a per-frequency mean spectrum s at centres c."""
    m = (c > 0.20) & (c < 0.49)
    cube = np.cbrt(np.maximum(s[m], 0))
    best = (np.inf, 0, 0)
    for fc in 0.40 + 0.004 * np.arange(126):
        base = (mtf_diff(c[m] / fc) * np.sinc(c[m])) ** 2
        for al in 0.4 + 0.05 * np.arange(57):
            mod = np.cbrt(c[m] ** (-al) * base)
            k = (cube * mod).sum() / max((mod * mod).sum(), 1e-30)
            r = np.sqrt(((cube - k * mod) ** 2).mean())
            if r < best[0]:
                best = (r, fc, al)
    rel = best[0] ** 2 * m.sum() / max((cube ** 2).sum(), 1e-300)
    return best[1], best[2], rel


def main():
    src, out = sys.argv[1:3]
    R = json.load(open(src))
    c = np.array(R['centres'])
    nb = np.array([ring_bins(f) for f in c], float)
    arms = {}
    for lab, a in R['arms'].items():
        bins = np.array(a['bins'])
        surf = np.array(a['surface'])
        cnt = np.array(a['count'])
        A = np.array([g['A'] if g['A'] is not None else np.nan for g in a['rings']])
        z0 = np.array([g.get('z0', np.nan) if g['A'] is not None else np.nan for g in a['rings']])
        W = np.array([g.get('W', np.nan) if g['A'] is not None else np.nan for g in a['rings']])
        nf = np.array([g['near'] - g['far'] if g['A'] is not None else np.nan for g in a['rings']])
        # pooled error of a ring's near-focus mean: per-group noise over the groups pooled in 3 bins
        k0 = len(bins) // 2
        err = np.array(a['noise']) / np.sqrt(max(cnt[k0 - 1:k0 + 2].sum(), 1))
        # a ring is trusted when its fitted centre lies within 60 units of the B2 peak, width 40..260
        ok = np.isfinite(A) & (np.abs(z0) < 60) & (W > 40) & (W < 260) & (A > 20 * err)
        arms[lab] = dict(A=A, z0=z0, W=W, nf=nf, err=err, ok=ok, mean=A / nb, noise=np.array(a['noise']), level=a['level_DN'])
    res = {'centres': c.tolist(), 'ring_bins': nb.tolist()}

    # 1. f/11 cutoff
    print('--- f/11 cutoff (cube root of mean power per frequency, linear fit, zero crossing)')
    cut = {}
    for lab in ('f11', 'f11iso'):
        a = arms[lab]
        m = a['ok'] & (c >= 0.15) & (c <= 0.27)
        y = np.cbrt(a['mean'][m])
        k = np.polyfit(c[m], y, 1)
        fc = -k[1] / k[0]
        cut[lab] = fc
        print(lab, 'rings', c[m].round(2).tolist(), 'cutoff %.4f cy/px' % fc, 'N_eff(535 nm) %.1f' % (PITCH / (LAM_G * fc)))
    fc11 = float(np.mean(list(cut.values())))
    res['fc11'] = fc11
    res['neff11'] = PITCH / (LAM_G * fc11)
    print('fc11 %.4f -> N_eff %.2f, N_eff / N %.3f' % (fc11, res['neff11'], res['neff11'] / 11.314))
    for lab in ('f8', 'f71', 'f63', 'f56a', 'f56b'):
        a = arms[lab]
        hi = np.nonzero(a['ok'])[0].max()
        m = a['ok'] & (c >= c[hi] - 0.09)
        k = np.polyfit(c[m], np.cbrt(a['mean'][m]), 1)
        print(lab, 'last trusted ring %.2f; own cube-root zero %.3f; diffraction cutoff from f/11 %.3f' % (c[hi], -k[1] / k[0], fc11 * 11.314 / NOM[lab]))
        res['cuberoot_' + lab] = float(-k[1] / k[0])

    # 2. object spectrum from f/11
    a = arms['f11']
    H11 = mtf_diff(c / fc11) * np.sinc(c)
    m = a['ok'] & (c >= 0.06) & (c <= 0.20)
    O = a['mean'][m] / H11[m] ** 2
    k = np.polyfit(np.log(c[m]), np.log(O), 1)
    alpha, logA = -k[0], k[1]
    Omod = np.exp(logA) * c ** (-alpha)
    print('--- object spectrum from f/11: alpha %.2f (fit residual rms %.3f in log)' % (alpha, np.sqrt(((np.log(O) - np.polyval(k, np.log(c[m]))) ** 2).mean())))
    res['object_alpha'] = float(alpha)

    # 3. absolute transfers
    print('--- absolute lens transfer (sinc removed) per ring at the ring\'s own best focus; in brackets diffraction at the cutoff scaled from f/11')
    print('   f    ' + '  '.join('%-13s' % l for l in ('f56a', 'f63', 'f71', 'f8', 'f11')))
    T = {}
    for lab in ('f56a', 'f56b', 'f63', 'f71', 'f8', 'f11', 'f11iso'):
        a = arms[lab]
        T[lab] = np.sqrt(np.maximum(a['mean'], 0) / Omod) / np.sinc(c)
    for r in range(1, 22):
        row = '  %.2f  ' % c[r]
        for lab in ('f56a', 'f63', 'f71', 'f8', 'f11'):
            d = mtf_diff(c[r] / (fc11 * 11.314 / NOM[lab]))
            row += ('%5.3f (%5.3f)  ' % (T[lab][r], d)) if arms[lab]['ok'][r] else ('  -   (%5.3f)  ' % d)
        print(row)
    res['transfer'] = {l: np.where(arms[l]['ok'], T[l], np.nan).tolist() for l in T}
    res['diffraction'] = {l: mtf_diff(c / (fc11 * 11.314 / NOM[l])).tolist() for l in T}

    # 4. SNR per capture second against f/8
    print('--- signal power against f/8 (one group, contrast), and SNR power per exposure second (x level ratio x shutter ratio)')
    print('   f    ' + '  '.join('%-15s' % l for l in ('f56a', 'f56b', 'f63', 'f71', 'f11')))
    snr = {l: [] for l in ('f56a', 'f56b', 'f63', 'f71', 'f11')}
    for r in range(1, 22):
        row = '  %.2f  ' % c[r]
        for lab in snr:
            if arms[lab]['ok'][r] and arms['f8']['ok'][r]:
                q = arms[lab]['A'][r] / arms['f8']['A'][r]
                t = q * (arms[lab]['level'] / arms['f8']['level']) * (SHUT['f8'] / SHUT[lab])
                row += '%5.2f -> %5.2f   ' % (q, t)
                snr[lab].append((float(c[r]), float(q), float(t)))
            elif arms[lab]['ok'][r]:
                row += ' f/8 has none   '
                snr[lab].append((float(c[r]), None, None))
            else:
                row += '      -         '
        print(row)
    res['snr_vs_f8'] = snr

    # 5. the engine's fit on each spectrum
    print('--- the engine\'s fit_cutoff on each arm\'s in-focus spectrum (rings not trusted set to 0)')
    for lab in ('f56a', 'f56b', 'f63', 'f71', 'f8', 'f11'):
        a = arms[lab]
        s = np.where(a['ok'], a['mean'], 0.0)
        fc, al, rel = fit_cutoff(c, s)
        print('%-6s fitted cutoff %.3f alpha %.2f rel.residual %.4f; physical %.3f; ratio %.2f' % (lab, fc, al, rel, fc11 * 11.314 / NOM[lab], fc / (fc11 * 11.314 / NOM[lab])))
        res['enginefit_' + lab] = dict(fc=float(fc), alpha=float(al), rel=float(rel), physical=float(fc11 * 11.314 / NOM[lab]))

    # best focus by frequency
    print('--- best focus of each ring against the B2 peak, units (spherical aberration signature)')
    print('   f    ' + '  '.join('%-7s' % l for l in ('f56a', 'f56b', 'f63', 'f71', 'f8', 'f11')))
    for r in range(2, 21):
        print('  %.2f  ' % c[r] + '  '.join(('%+6.1f ' % arms[l]['z0'][r]) if arms[l]['ok'][r] else '   -   ' for l in ('f56a', 'f56b', 'f63', 'f71', 'f8', 'f11')))
    res['z0'] = {l: np.where(arms[l]['ok'], arms[l]['z0'], np.nan).tolist() for l in arms}
    res['W'] = {l: np.where(arms[l]['ok'], arms[l]['W'], np.nan).tolist() for l in arms}
    json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    main()

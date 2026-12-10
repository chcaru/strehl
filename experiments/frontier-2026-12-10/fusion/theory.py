"""Fusion lane, theory: what a focal stack holds per frequency, and what estimators keep of it.

  python theory.py info      the stack information function from the defocus OTF (DERIVED)
  python theory.py mc        Monte Carlo of estimators on the per-band scalar model (DERIVED)

Model (one surface, depth D in planes, one band or frequency):
    y_k = h(k - D) s + n_k,   n_k ~ N(0, sigma^2) independent,   h(0) = 1.
Best linear unbiased estimate: s^ = sum h_k y_k / sum h_k^2, variance sigma^2 / sum h_k^2.
"Equivalent planes" EW = sum_k h_k^2: the stack is worth EW in-focus frames at that frequency.
"""
import sys

import numpy as np
from scipy import special


# ----------------------------------------------------------------------------- optics
def mtf_diffraction(nu):
    nu = np.clip(np.abs(nu), 0, 1)
    return (2 / np.pi) * (np.arccos(nu) - nu * np.sqrt(1 - nu ** 2))


def defocus_otf(nu, w20_waves):
    """Hopkins/Stokseth: diffraction MTF times jinc(a), a = 8 pi (W20/lambda) nu (1 - nu)."""
    a = 8 * np.pi * w20_waves * nu * (1 - nu)
    j = np.where(np.abs(a) < 1e-6, 1.0, 2 * special.j1(a) / np.where(a == 0, 1, a))
    return mtf_diffraction(nu) * j


def info():
    print('Through-focus power curve |H(nu, z)|^2 of a perfect lens: full width at half maximum and')
    print('equivalent width (integral / peak), in waves of W20 (W20 = dz_image / (8 N^2)).')
    print(' nu    MTF0   FWHM(W20 waves)  EW(W20 waves)  EW/FWHM   EW * nu(1-nu)')
    w = np.linspace(-40, 40, 400001)
    for nu in (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        p = defocus_otf(nu, w) ** 2
        p0 = p.max()
        half = w[p >= 0.5 * p0]
        fwhm = half.max() - half.min()
        ew = np.trapezoid(p, w) / p0
        print('%4.2f  %5.3f  %9.3f  %12.3f  %8.3f  %10.4f' % (nu, mtf_diffraction(nu), fwhm, ew, ew / fwhm, ew * nu * (1 - nu)))
    print()
    print('Analytic: EW = 16/(3 pi) * 2 / (8 pi nu (1-nu)) = %.4f / (nu (1-nu)) waves; FWHM = 3.2327 / (8 pi nu(1-nu)).' % (32 / (3 * np.pi) / (8 * np.pi)))
    print('Gaussian power curve: EW/FWHM = sqrt(pi / (4 ln 2)) = %.4f' % np.sqrt(np.pi / (4 * np.log(2))))
    print()
    print('Stack information per frequency (per unit noise variance), plane step dz, shutter t, at an absolute')
    print('frequency f (cy/px) for a perfect lens of working f-number N: photons per frame ~ t / N^2,')
    print('EW in planes = EW_waves * 8 N^2 lambda / dz, nu = f * lambda * N / pitch:')
    print('   I(f) ~ (t / dz) * lambda * MTF0(nu)^2 / (nu (1 - nu))        [N^2 cancels except through nu]')
    pitch, lam = 3.76e-3, 0.53e-3
    print(' f cy/px   I(f) at N_eff 11.6   13.1   15   18.7   (relative units, same t and dz)')
    for f in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45):
        row = []
        for n in (11.6, 13.1, 15.0, 18.7):
            nu = f * lam * n / pitch
            row.append(0.0 if nu >= 1 else mtf_diffraction(nu) ** 2 / (nu * (1 - nu)))
        print('  %4.2f   ' % f + '  '.join('%8.3f' % v for v in row))
    print()
    print('Same, but shutter scaled so each frame has the same exposure (t ~ N^2): multiply by N^2:')
    for f in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45):
        row = []
        for n in (11.6, 13.1, 15.0, 18.7):
            nu = f * lam * n / pitch
            row.append(0.0 if nu >= 1 else (n / 13.1) ** 2 * mtf_diffraction(nu) ** 2 / (nu * (1 - nu)))
        print('  %4.2f   ' % f + '  '.join('%8.3f' % v for v in row))


# ----------------------------------------------------------------------------- estimators
def run_mc(s_amp, snr, p=8.0, gate=2.0, step=1.0, n_frames=41, n_win=13, trials=20000, seed=1, s_weight=None,
           snr_weight=None, d_err=0.0):
    """Per-band scalar model. s_amp: amplitude width (planes) of h = exp(-j^2 / 2 s^2). snr: signal power over
    noise power of one in-focus coefficient. Election weights from the smoothed energy of a window of n_win
    coefficients sharing the depth (the fold's smooth5, nu = 13.4). s_weight / snr_weight: the band the weights
    are computed on (the four-shot fold weighs every site plane with the half-resolution luma band; default:
    the band itself). Returns dict of (gain, noise power relative to one frame's noise, snr gain over one
    in-focus frame) per estimator."""
    rng = np.random.default_rng(seed)
    k = (np.arange(n_frames) - n_frames // 2) * step
    D = rng.uniform(-0.5 * step, 0.5 * step, trials)
    h = np.exp(-(k[None, :] - D[:, None]) ** 2 / (2 * s_amp ** 2))            # trials, frames
    sig = rng.normal(0, np.sqrt(snr), (trials, n_win))                         # per coefficient
    y = h[:, :, None] * sig[:, None, :] + rng.normal(0, 1, (trials, n_frames, n_win))
    if s_weight is None:
        yw, hw = y, h
    else:
        hw = np.exp(-(k[None, :] - D[:, None]) ** 2 / (2 * s_weight ** 2))
        sw = rng.normal(0, np.sqrt(snr_weight), (trials, n_win))
        yw = hw[:, :, None] * sw[:, None, :] + rng.normal(0, 1, (trials, n_frames, n_win))
    e = (yw ** 2).mean(2)                                                      # smoothed band energy
    out = {}

    def score(name, est):
        # gain = E[est s] / E[s^2]; noise = E[(est - gain s)^2] in units of one frame's noise power
        g = (est * sig).mean() / (sig ** 2).mean()
        nz = ((est - g * sig) ** 2).mean()
        out[name] = (g, nz, g * g / nz)

    score('one frame (nearest to focus)', y[np.arange(trials), np.abs(k[None, :] - D[:, None]).argmin(1), :])
    # matched filter, depth known
    hm = np.exp(-(k[None, :] - D[:, None] - d_err) ** 2 / (2 * s_amp ** 2))
    score('matched filter, depth known' + (' (error %.1f)' % d_err if d_err else ''),
          (hm[:, :, None] * y).sum(1) / (hm ** 2).sum(1)[:, None])
    # soft-power election (noise-free weights): w = (h_w^2)^p
    w0 = hw ** (2 * p)
    score('soft power p=%g, noise-free weights' % p, (w0[:, :, None] * y).sum(1) / w0.sum(1)[:, None])
    # the fold's election: excess over gate * noise, to the power p
    ex = np.maximum(e - gate, 0.0)
    lw = np.where(ex > 0, p * np.log(np.maximum(ex, 1e-30)), -np.inf)
    lw -= np.max(np.where(np.isfinite(lw), lw, -1e30), axis=1, keepdims=True)
    w = np.where(np.isfinite(lw), np.exp(np.maximum(lw, -80)), 0.0)
    den = w.sum(1)
    sel = (w[:, :, None] * y).sum(1) / np.maximum(den, 1e-30)[:, None]
    mean = y.mean(1)
    score('fold election p=%g gate=%g (mean where nothing admitted)' % (p, gate), np.where((den > 0)[:, None], sel, mean))
    out['_admitted'] = float((den > 0).mean())
    # the same election at lower exponents (its gain loss is a known constant a band gain undoes)
    for pl in (1.0, 2.0):
        wl = np.maximum(e - gate, 0.0) ** pl
        dl = wl.sum(1)
        score('fold election p=%g gate=%g' % (pl, gate),
              np.where((dl > 0)[:, None], (wl[:, :, None] * y).sum(1) / np.maximum(dl, 1e-30)[:, None], mean))
    # one-pass energy-matched filter: w = (signal energy)^q for admitted frames, q = (s_w / s)^2 / 2, so that
    # w / w_peak is the signal band's own transfer; estimate = sqrt(P) sum w y / sum w^2, with the peak power
    # P = sqrt(2) sum w^4 / sum w^2 (exact for a Gaussian profile; no maximum, no depth, no width needed)
    q = 0.5 * ((s_weight if s_weight is not None else s_amp) / s_amp) ** 2
    for gm in (gate, 2.0 * gate):
        wm = np.where(e > gm, np.maximum(e - 1.0, 0.0), 0.0) ** q
        s2, s4 = (wm ** 2).sum(1), (wm ** 4).sum(1)
        pk = np.sqrt(np.sqrt(2.0) * s4 / np.maximum(s2, 1e-30))
        em = pk[:, None] * (wm[:, :, None] * y).sum(1) / np.maximum(s2, 1e-30)[:, None]
        score('one-pass energy-matched (q=%.2f, admission %g)' % (q, gm), np.where((s2 > 0)[:, None], em, mean))
    # matched filter with the depth estimated from the same smoothed energies (log-parabola centroid of the
    # top energies): the "two pass" route with a self-measured depth
    ee = np.maximum(e - 1.0, 1e-3)                                             # noise-corrected energy
    top = ee.argmax(1)
    lo, hi = np.clip(top - 2, 0, n_frames - 5), np.clip(top - 2, 0, n_frames - 5) + 5
    idx = lo[:, None] + np.arange(5)[None, :]
    kk = k[idx]
    le = np.log(np.take_along_axis(ee, idx, 1))
    # weighted least squares parabola per row
    X = np.stack([np.ones_like(kk), kk, kk ** 2], 2)
    wt = np.take_along_axis(ee, idx, 1)
    A = np.einsum('tki,tk,tkj->tij', X, wt, X)
    b = np.einsum('tki,tk,tk->ti', X, wt, le)
    c = np.linalg.solve(A + 1e-9 * np.eye(3)[None], b[:, :, None])[:, :, 0]
    Dh = np.where(c[:, 2] < -1e-6, -c[:, 1] / (2 * c[:, 2]), k[top])
    Dh = np.clip(Dh, k[top] - step, k[top] + step)
    hm2 = np.exp(-(k[None, :] - Dh[:, None]) ** 2 / (2 * s_amp ** 2))
    score('matched filter, depth from this window energies', (hm2[:, :, None] * y).sum(1) / (hm2 ** 2).sum(1)[:, None])
    out['_depth_rms'] = float(np.sqrt(((Dh - D) ** 2).mean()))
    out['_ew'] = float((h ** 2).sum(1).mean())
    return out


def mc():
    print('Per-band scalar model, exponent 8, gate 2.0, 13-coefficient energy window, step 1 plane.')
    print('gain = coherent amplitude kept; noise = error power in units of one frame; SNR x = (gain^2/noise) / snr one frame')
    # h = exp(-j^2 / 2 s^2): the power curve h^2 has FWHM 2 s sqrt(ln 2) = 1.665 s
    for s_amp, label in ((3.24, 'B3-like: power FWHM 5.4 planes'), (3.90, 'B2-like: power FWHM 6.5 planes'),
                         (5.95, 'B1-like: power FWHM 9.9 planes')):
        for snr in (0.3, 1.0, 3.0, 10.0, 100.0):
            r = run_mc(s_amp, snr)
            print('\n%s, one-frame SNR power %.1f; equivalent planes EW = %.2f; depth rms %.2f; admitted %.3f'
                  % (label, snr, r['_ew'], r['_depth_rms'], r['_admitted']))
            for name, v in r.items():
                if name.startswith('_'):
                    continue
                print('  %-58s gain %.3f  noise %.3f  SNR x %.2f' % (name, v[0], v[1], v[2]))
    print('\nFour-shot fold: every site plane of the fine bands is weighted by the half-resolution luma band')
    print('(B2-like, higher SNR). Signal band B3-like (s 3.24), weights from a B2-like band (s 3.90):')
    for snr, snr_w in ((0.3, 10.0), (1.0, 30.0), (3.0, 80.0)):
        r = run_mc(3.24, snr, s_weight=3.90, snr_weight=snr_w)
        print('\n B3 SNR %.1f, weight band SNR %.0f: EW %.2f' % (snr, snr_w, r['_ew']))
        for name, v in r.items():
            if name.startswith('_'):
                continue
            print('  %-58s gain %.3f  noise %.3f  SNR x %.2f' % (name, v[0], v[1], v[2]))
    print('\nDepth error sensitivity of the matched filter (B3-like, SNR 1):')
    for d in (0.0, 0.5, 1.0, 2.0, 3.0):
        r = run_mc(3.24, 1.0, d_err=d)
        name = [n for n in r if n.startswith('matched filter, depth known')][0]
        print('  depth error %.1f planes: gain %.3f noise %.3f SNR x %.2f' % (d, *r[name]))
    print('\nStep dependence (B3-like signal, SNR 1; weights from the B2-like band at SNR 30): step in default-step units')
    for step in (0.25, 0.5, 1.0, 2.0, 4.0):
        r = run_mc(3.24, 1.0, step=step, n_frames=int(48 / step) | 1, s_weight=3.90, snr_weight=30.0)
        print('  step %.2f: EW %.2f' % (step, r['_ew']))
        for name, v in r.items():
            if name.startswith('_') or 'noise-free' in name:
                continue
            print('    %-58s gain %.3f  noise %.3f  SNR x %.2f' % (name, v[0], v[1], v[2]))


def mc2():
    """The one-pass estimators beside the election, with the measured coherent widths of the butterfly f/8
    stack (fusion.md 3.3): signal band s 2.31 (B3), weight band s 2.85 (B2), planes of the shipping step."""
    def show(title, r):
        print(title, ' EW %.2f' % r['_ew'])
        for k, v in r.items():
            if not k.startswith('_'):
                print('    %-58s gain %.3f  noise %.3f  SNR x %.2f' % (k, v[0], v[1], v[2]))
    for snr, snr_w in ((0.3, 10.0), (1.0, 30.0), (3.0, 80.0), (1.0, 3.0), (0.3, 1.0)):
        show('B3 signal SNR %g, weights from the B2 band at SNR %g, 41 planes' % (snr, snr_w),
             run_mc(2.31, snr, s_weight=2.85, snr_weight=snr_w, trials=8000))
    show('the same at SNR 1 / 30 with 161 planes (leak of far planes)', run_mc(2.31, 1.0, s_weight=2.85, snr_weight=30.0, n_frames=161, trials=4000))
    show('the same at SNR 0.3 / 3 with 161 planes', run_mc(2.31, 0.3, s_weight=2.85, snr_weight=3.0, n_frames=161, trials=4000))
    for snr in (1.0, 10.0, 100.0):
        show('weights from the band itself (B2), SNR %g, 41 planes' % snr, run_mc(2.85, snr, trials=8000))
    print('\nStep dependence (B3 signal SNR 1, weights from B2 at SNR 30), step in units of the shipping step')
    for step in (0.25, 0.5, 1.0, 2.0, 3.0, 4.0):
        show('step %.2f' % step, run_mc(2.31, 1.0, step=step, n_frames=int(48 / step) | 1, s_weight=2.85, snr_weight=30.0, trials=6000))


if __name__ == '__main__':
    {'info': info, 'mc': mc, 'mc2': mc2}[sys.argv[1]]()

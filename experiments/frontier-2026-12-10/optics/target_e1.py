"""Optics lane, part 4: target families on E1's measured signal and noise (f/8, closest focus).

  python target_e1.py <e1 dump.json> <r1-model.json> [--blend 0.89] [--fc-engine 0.428]

The engine's design re-made in Python from the dump's green spectra (merged halves' signal, their
noise / 2), exactly as core `gain_at` does it: G = min(max(T W, H) / H, 8) x taper, zero from the
cutoff, W = S / (S + N) with S the fitted object model x H^2. Two system models:

  engine  H = MTF_diff(f / fc_engine) sinc sinc x blend
  true    H = Q(f) sinc sinc x blend, Q the measured f/8 lens transfer of R1 (r1_model.py), zero
          from 0.39 cycles/px

and targets: the engine's Gaussian (0.70 .. 0.35 px), and the aperture's own family
T = MTF_diff(f / fc)^g (g = 1: what a perfect lens of this aperture delivers, photosite aperture
removed; g < 1 sharper). Every design is scored against the TRUE system:

  delivered MTF at 0.1 / 0.2 / 0.3;   noise power x in 0.30-0.50 (the engine's budget quantity) and
  over the whole plane;   step response overshoot, %;   deepest negative lobe of the point spread
  over its peak, %;   line-spread FWHM, px.

DERIVED from MEASURED spectra. The check that the emulation is the engine's: design "engine,
Gaussian 0.70" must reproduce the render log's designed noise rise (x5.57) and its system ->
restored MTF (0.35 -> 0.67 at 0.2, 0.14 -> 0.39 at 0.3).
"""
import json
import sys

import numpy as np

N = 256
fy = np.fft.fftfreq(N)[:, None]
fx = np.fft.fftfreq(N)[None, :]
FR = np.hypot(fy, fx)
SINC2 = np.sinc(fx) * np.sinc(fy)


def mtf_diff(s):
    s = np.clip(s, 0, 1)
    return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def radial(c, v, f):
    return np.interp(f, c, v, left=v[0], right=v[-1])


def object_fit(c, signal, h1d):
    good = (c > 0.03) & (c < 0.47) & (signal > 0) & (h1d > 1e-3)
    k = np.polyfit(np.log(c[good]), np.log(signal[good] / h1d[good] ** 2), 1)
    return k[1], -k[0]          # log_a, alpha


def design(H, cutoff, log_a, alpha, noise2d, T, max_gain=8.0):
    S = np.exp(log_a) * np.maximum(FR, 1e-3) ** (-alpha) * H ** 2
    Wn = S / (S + np.maximum(noise2d, 1e-30))
    u = np.clip((FR - 0.85 * cutoff) / (0.15 * cutoff), 0, 1)
    taper = 0.5 * (1 + np.cos(np.pi * u))
    G = np.minimum(np.maximum(T * Wn, H) / np.maximum(H, 1e-12), max_gain) * taper
    G[(H <= 1e-4) | (FR >= cutoff)] = 0.0
    G[0, 0] = 1.0
    return G


def score(G, Ht, noise2d):
    D = G * Ht
    band = (FR >= 0.30) & (FR < 0.50)
    rise = (G[band] ** 2 * noise2d[band]).sum() / noise2d[band].sum()
    allp = (G ** 2 * noise2d).sum() / noise2d.sum()
    psf = np.real(np.fft.ifft2(D))
    lsf = np.fft.fftshift(psf.sum(0))
    lsf /= lsf.sum()
    esf = np.cumsum(lsf)
    over = max(esf.max() - 1, -esf.min(), 0) * 100
    half = np.nonzero(lsf >= 0.5 * lsf.max())[0]
    l, r = half[0], half[-1]
    h = 0.5 * lsf.max()
    fw = (r - l) + (lsf[l] - h) / (lsf[l] - lsf[l - 1]) + (lsf[r] - h) / (lsf[r] - lsf[r + 1])
    m = [float(D[0, int(round(f * N))]) for f in (0.1, 0.2, 0.3)]
    return m, rise, allp, over, -100 * psf.min() / psf.max(), fw


def main():
    D = json.load(open(sys.argv[1]))
    MD = json.load(open(sys.argv[2]))
    blend = float(sys.argv[sys.argv.index('--blend') + 1]) if '--blend' in sys.argv else 0.89
    fce = float(sys.argv[sys.argv.index('--fc-engine') + 1]) if '--fc-engine' in sys.argv else 0.428
    c = np.array(D['centres'])
    g = D['channels'][1]
    signal = np.array(g['out_signal'])
    noise = np.array(g['out_noise']) / 2.0
    noise2d = radial(c, noise, FR)
    # true lens transfer of f/8 (R1), radial
    rc = np.array(MD['centres'])
    tq = [(0.0, 1.0)] + [(float(f), float(v)) for f, v in zip(rc, MD['transfer']['f8']) if v is not None and np.isfinite(v)] + [(0.39, 0.0)]
    tf, tv = np.array([t[0] for t in tq]), np.array([t[1] for t in tq])
    Q2 = np.interp(FR, tf, tv, right=0.0)
    Q1 = np.interp(c, tf, tv, right=0.0)
    # the blend transfer: 1 at zero frequency, the measured value from 0.06 cycles/px (a constant down
    # to zero would lift every scale against the mean, which reads as a step overshoot that is no ringing)
    B2 = 1 - (1 - blend) * np.clip(FR / 0.06, 0, 1)
    B1 = 1 - (1 - blend) * np.clip(c / 0.06, 0, 1)
    He = mtf_diff(FR / fce) * SINC2 * B2
    Ht = Q2 * SINC2 * B2
    he1 = mtf_diff(c / fce) * np.sinc(c) * B1
    ht1 = Q1 * np.sinc(c) * B1
    la_e, al_e = object_fit(c, signal, he1)
    la_t, al_t = object_fit(c, signal, ht1)
    print('object fit: engine model alpha %.2f; true model alpha %.2f (R1 measured 1.20 on the single groups)' % (al_e, al_t))
    print('system MTF at 0.1/0.2/0.3: engine model %.3f %.3f %.3f; true %.3f %.3f %.3f' % (
        *[float(He[0, int(round(f * N))]) for f in (0.1, 0.2, 0.3)], *[float(Ht[0, int(round(f * N))]) for f in (0.1, 0.2, 0.3)]))
    print('measured S/N of the merged halves (green) at 0.11/0.19/0.27/0.31/0.35: ' + ' '.join('%.1f' % (radial(c, signal, f) / radial(c, noise, f)) for f in (0.11, 0.19, 0.27, 0.31, 0.35)))
    gauss = lambda s: np.exp(-2 * np.pi ** 2 * s * s * FR ** 2)
    perfect = lambda gg, fc: mtf_diff(FR / fc) ** gg
    rows = []
    rows.append(('unrestored', np.ones_like(FR)))
    rows.append(('engine model, Gaussian 0.70 (today)', design(He, fce, la_e, al_e, noise2d, gauss(0.70))))
    rows.append(('engine model, Gaussian 0.50', design(He, fce, la_e, al_e, noise2d, gauss(0.50))))
    rows.append(('true model, Gaussian 0.70', design(Ht, 0.39, la_t, al_t, noise2d, gauss(0.70))))
    for gg in (1.0, 0.85, 0.72, 0.6, 0.5):
        rows.append(('true model, perfect^%.2f' % gg, design(Ht, 0.39, la_t, al_t, noise2d, perfect(gg, 0.39))))
    # the engine model with its own check
    Ge = rows[1][1]
    band = (FR >= 0.30) & (FR < 0.50)
    print('check against the render log: designed rise x%.2f (log x5.57); engine-believed restored MTF at 0.2/0.3: %.2f %.2f (log 0.67 0.39)' % (
        (Ge[band] ** 2 * noise2d[band]).sum() / noise2d[band].sum(), float((Ge * He)[0, int(round(0.2 * N))]), float((Ge * He)[0, int(round(0.3 * N))])))
    print('%-38s  MTF 0.1/0.2/0.3      noise x 0.30-0.50 / all   overshoot %%  psf lobe %%  LSF fwhm px' % 'design (scored on the true system)')
    for name, G in rows:
        m, rise, allp, over, lobe, fw = score(G, Ht, noise2d)
        print('%-38s  %.3f %.3f %.3f     %6.2f / %5.2f          %5.2f       %5.2f       %5.2f' % (name, *m, rise, allp, over, lobe, fw))
    # the budget as a continuous choice of g on the true model
    print('--- g chosen so that the noise rise in 0.30-0.50 meets a budget (true model)')
    for budget in (1.0, 1.7, 3.3, 5.6):
        best = None
        for gg in np.arange(1.30, 0.29, -0.01):
            G = design(Ht, 0.39, la_t, al_t, noise2d, perfect(gg, 0.39))
            rise = (G[band] ** 2 * noise2d[band]).sum() / noise2d[band].sum()
            if rise <= budget:
                best = (gg, G)
            else:
                break
        if best is None:
            print('  budget %.1f: no g down from 1.30 meets it' % budget)
            continue
        m, rise, allp, over, lobe, fw = score(best[1], Ht, noise2d)
        print('  budget %.1f: g %.2f  MTF %.3f %.3f %.3f  noise x %.2f / %.2f  overshoot %.2f %%  lobe %.2f %%  fwhm %.2f' % (budget, best[0], *m, rise, allp, over, lobe, fw))


if __name__ == '__main__':
    main()

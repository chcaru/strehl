"""Optics lane, part 4: what the delivered transfer does to an edge and to the noise.

  python target_family.py

DERIVED, no data: for a lens with diffraction cutoff fc (cycles/px), Strehl-like factor q above
0.1 cy/px (the measured shape: 1 at DC falling to q by 0.12 cy/px, flat above), photosite aperture
sinc, and a white noise floor, compare delivered transfers D(f):

  gauss(sigma)+taper   the engine's: Gaussian target, gain capped, raised-cosine taper 0.85 fc..fc
  perfect              the diffraction MTF of the same aperture (what a perfect lens would deliver,
                       photosite aperture removed): D = MTF_diff(f / fc)
  perfect^g            MTF_diff(f / fc)^g, g < 1: sharper than a perfect lens inside the passband
  wiener(T)            any of the above times S / (S + N) with the true signal and noise

For each: MTF at 0.1/0.2/0.3, the step response's overshoot and largest ripple beyond 2 px from the
edge (percent of the step), the line-spread FWHM, and the noise power gain in 0.30-0.50 and overall
(white noise in, gain |D/H|^2).
"""
import numpy as np

N = 512


def mtf_diff(s):
    s = np.clip(s, 0, 1)
    return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def lens(f, fc, q):
    a = 1 - (1 - q) * np.clip(f / 0.12, 0, 1) ** 1.0
    return mtf_diff(f / fc) * a


def grid():
    fy = np.fft.fftfreq(N)[:, None]
    fx = np.fft.fftfreq(N)[None, :]
    return fy, fx, np.hypot(fy, fx)


def edge_stats(D):
    """D: 2-D delivered transfer (fftfreq order). Step response across x."""
    psf = np.real(np.fft.ifft2(D))
    lsf = np.fft.fftshift(psf.sum(0))
    lsf /= lsf.sum()
    esf = np.cumsum(lsf)
    c = N // 2
    over = max(esf.max() - 1, 0) * 100
    under = max(-esf.min(), 0) * 100
    x = np.arange(N) - c
    far = np.abs(x) > 2
    ripple = max(np.abs(esf[far & (x > 0)] - 1).max(), np.abs(esf[far & (x < 0)]).max()) * 100
    half = lsf >= 0.5 * lsf.max()
    # FWHM by linear interpolation
    idx = np.nonzero(half)[0]
    l, r = idx[0], idx[-1]
    fw = (r - l) + (lsf[l] - 0.5 * lsf.max()) / (lsf[l] - lsf[l - 1]) + (lsf[r] - 0.5 * lsf.max()) / (lsf[r] - lsf[r + 1])
    return over, under, ripple, fw, float(psf.min() / psf.max())


def run(fc, q, snr0, label):
    fy, fx, fr = grid()
    H = lens(fr, fc, q) * np.sinc(fx) * np.sinc(fy)
    # signal: object f^-1.2 per frequency (R1), scaled so S/N at 0.1 cy/px is snr0 for a perfect transfer
    O = np.maximum(fr, 1e-3) ** (-2.2)        # per 2-D frequency: ring power f^-1.2 over ring area f
    S = O * H ** 2
    Nn = (0.1 ** -2.2) / snr0
    Wf = S / (S + Nn)
    print('--- %s: fc %.3f, factor %.2f, S/N at 0.1 cy/px (perfect) %g; system MTF 0.1/0.2/0.3: %.3f %.3f %.3f' % (
        label, fc, q, snr0, *[lens(np.array(f), fc, q) * np.sinc(f) for f in (0.1, 0.2, 0.3)]))
    print('   %-26s  MTF .1/.2/.3      over%% under%% ripple%%  LSF fwhm  psf min/max   noise x (0.3-0.5 / all)' % 'delivered')

    def row(name, D):
        G = np.where(H > 1e-4, D / np.maximum(H, 1e-4), 0.0)
        band = (fr >= 0.30) & (fr < 0.50)
        o, u, rp, fw, mn = edge_stats(D)
        m = [D[0, int(round(f * N))] for f in (0.1, 0.2, 0.3)]
        print('   %-26s  %.3f %.3f %.3f   %5.2f %5.2f %5.2f    %5.2f    %+.4f      %6.2f / %5.2f' % (
            name, *m, o, u, rp, fw, mn, (G[band] ** 2).mean(), (G ** 2).mean()))

    def taper(fr, fc):
        u = np.clip((fr - 0.85 * fc) / (0.15 * fc), 0, 1)
        return np.where(fr < fc, 0.5 * (1 + np.cos(np.pi * u)), 0.0)

    row('system (unrestored)', H)
    for sg in (0.70, 0.50):
        T = np.exp(-2 * np.pi ** 2 * sg ** 2 * fr ** 2)
        D = np.minimum(np.maximum(T * Wf, H) / np.maximum(H, 1e-6), 8.0) * H * taper(fr, fc)
        row('gauss(%.2f) wiener+taper' % sg, D)
        D = np.minimum(T / np.maximum(H, 1e-6), 8.0) * H * taper(fr, fc)
        row('gauss(%.2f) no wiener' % sg, D)
    for g in (1.0, 0.75, 0.5):
        T = mtf_diff(fr / fc) ** g
        row('perfect^%.2f' % g, T)
        row('perfect^%.2f x wiener' % g, np.maximum(T * Wf, np.minimum(H, T)))


if __name__ == '__main__':
    run(0.382, 0.87, 300, 'f/8 at closest focus')
    run(0.429, 0.70, 300, 'f/7.1 at closest focus')
    run(0.540, 0.38, 300, 'f/5.6 at closest focus')
    run(0.600, 0.87, 300, 'f/8 near life size')
    run(0.382, 0.87, 30, 'f/8 at closest focus, dark tone')

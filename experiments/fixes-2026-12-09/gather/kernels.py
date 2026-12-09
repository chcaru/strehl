"""Gather lane (fix round 2026-12-09): interpolation kernels, their transfer and their ringing.

  python kernels.py            # DERIVED table: transfer per band, noise gain, negative lobe

Imported by the lane's other scripts for the weights (`KERNELS`). Weights follow strehl-core align.rs:
Catmull-Rom is Keys' cubic at a = -1/2 on taps -1..2; Lanczos-2/-3 normalised to unit sum. Keys' cubic
at other `a` and Keys' six-point cubic (fourth order) are the candidates.

Transfer at a sub-pixel phase phi: h_phi(f) = sum_i w_i(phi) exp(-2 pi i f (t_i - phi)). The phase
ramp is the placement (intended), so |h| is the amplitude kept and arg h the residual shift.
2-D: a separable gather keeps h_phix(fx) h_phiy(fy). Bands are the audit's (cycles per photosite,
radial, axis bins left out as bt.py does). Reported per band, with phases uniform and independent:
  amp  = sqrt(E|h|^2) over the band, uniform weight (the power ratio's root; noise kept equals this too:
         white noise passes |h|^2, so per-frequency SNR is unchanged by any linear gather)
  coh  = E Re h over phase, then band mean of |.|: the amplitude two frames at independent phases keep in
         common (what a merge of several frames keeps of a coherent signal)
  neg  = the most negative 2-D weight (a glint of height 1 on black ground reads this beside it)
"""
import numpy as np


def keys(a):
    def w(x):
        x = np.abs(x)
        return np.where(x < 1, (a + 2) * x ** 3 - (a + 3) * x ** 2 + 1,
                        np.where(x < 2, a * x ** 3 - 5 * a * x ** 2 + 8 * a * x - 4 * a, 0.0))
    return w, 2


def keys6(x):
    x = np.abs(x)
    return np.where(x < 1, 4 / 3 * x ** 3 - 7 / 3 * x ** 2 + 1,
                    np.where(x < 2, -7 / 12 * x ** 3 + 3 * x ** 2 - 59 / 12 * x + 15 / 6,
                             np.where(x < 3, 1 / 12 * x ** 3 - 2 / 3 * x ** 2 + 7 / 4 * x - 1.5, 0.0)))


def lanczos(a):
    def w(x):
        return np.where(np.abs(x) < a, np.sinc(x) * np.sinc(x / a), 0.0)
    return w, a


KERNELS = {
    'catmull-rom': keys(-0.5),
    'keys-0.75': keys(-0.75),
    'keys-1.0': keys(-1.0),
    'keys6': (keys6, 3),
    'lanczos2': lanczos(2),
    'lanczos3': lanczos(3),
}


def weights(name, phi):
    """Taps t (offsets from floor) and weights for phase phi in [0, 1); Lanczos normalised to unit sum."""
    w, r = KERNELS[name]
    t = np.arange(-r + 1, r + 1, dtype=float)
    ww = w(t - phi)
    if name.startswith('lanczos'):
        ww = ww / ww.sum()
    return t, ww


def response(name, phis, f):
    """h[phi, f], complex."""
    out = np.empty((len(phis), len(f)), complex)
    for i, p in enumerate(phis):
        t, w = weights(name, p)
        out[i] = (w[None, :] * np.exp(-2j * np.pi * f[:, None] * (t[None, :] - p))).sum(1)
    return out


BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}


def band_table(name, n=256, nphi=64):
    phis = (np.arange(nphi) + 0.5) / nphi
    f1 = np.fft.fftfreq(n)
    H = response(name, phis, np.abs(f1))  # symmetric kernels: |h(-f)| = |h(f)|
    p2 = (np.abs(H) ** 2).mean(0)  # E|h|^2 per 1-D bin
    co = H.real.mean(0)  # E Re h (phase-aligned mean); h(-f) = conj h(f) so Re is even
    fy, fx = f1[:, None], f1[None, :]
    fr = np.hypot(fy, fx)
    axis = (np.abs(fy) < 1.5 / n) | (np.abs(fx) < 1.5 / n)
    out = {}
    for b, (lo, hi) in BANDS.items():
        m = (fr >= lo) & (fr < hi) & ~axis
        P = np.outer(p2, p2)[m].mean()
        C = np.abs(np.outer(co, co)[m]).mean()
        out[b] = (np.sqrt(P), C)
    return out


def neg_lobe(name, nphi=64):
    lo = 0.0
    for p in (np.arange(nphi) + 0.5) / nphi:
        _, w = weights(name, p)
        for q in (np.arange(nphi) + 0.5) / nphi:
            _, v = weights(name, q)
            lo = min(lo, np.outer(w, v).min())
    return lo


if __name__ == '__main__':
    print('%-12s %s   %s' % ('kernel', '  '.join('%-15s' % (b + ' amp / coh') for b in BANDS), 'neg lobe  taps'))
    for k in KERNELS:
        bt = band_table(k)
        print('%-12s %s   %+.4f   %d' % (k, '  '.join('%.3f / %.3f    ' % bt[b] for b in BANDS), neg_lobe(k),
                                        2 * KERNELS[k][1]))

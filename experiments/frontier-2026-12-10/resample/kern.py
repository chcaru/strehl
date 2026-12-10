"""Resample lane (frontier 2026-12-10): interpolation kernels, their transfer by sub-pixel phase, and
gathers that apply them to real planes.

A gather evaluates a continuous model  c(x) = sum_n q[n] phi(x - n)  at the output's source
positions, where q = prefilter(s) makes the model pass through the samples s (q = s for an
interpolating phi: Keys' cubics, Lanczos). At a position of fractional phase p the output is an FIR on
the (prefiltered) source lattice, so signal AND noise of the frame pass the same transfer

    H_p(f) = sum_t phi(t - p) exp(-2 pi i f (t - p)) / P(f),      P(f) = sum_j phi(j) exp(-2 pi i f j)

(the phase ramp exp(+2 pi i f p) is the intended placement). |H_p| is what the frame keeps of a band at
that phase; a frame's per-frequency signal-to-noise ratio is unchanged by any such gather.

  python kern.py            # DERIVED table
"""
import numpy as np


def keys(a):
    def w(x):
        x = np.abs(x)
        return np.where(x < 1, (a + 2) * x ** 3 - (a + 3) * x ** 2 + 1,
                        np.where(x < 2, a * x ** 3 - 5 * a * x ** 2 + 8 * a * x - 4 * a, 0.0))
    return w


def bspline3(x):
    x = np.abs(x)
    return np.where(x < 1, 2 / 3 - x ** 2 + x ** 3 / 2, np.where(x < 2, (2 - x) ** 3 / 6, 0.0))


def omoms3(x):
    """Cubic O-MOMS (Blu, Thevenaz, Unser 2001): beta3 + (1/42) beta3''. Support 2, order 4."""
    x = np.abs(x)
    return np.where(x < 1, x ** 3 / 2 - x ** 2 + x / 14 + 13 / 21,
                    np.where(x < 2, -x ** 3 / 6 + x ** 2 - 85 * x / 42 + 29 / 21, 0.0))


def bspline5(x):
    x = np.abs(x)
    return np.where(x < 1, (66 - 60 * x ** 2 + 30 * x ** 4 - 10 * x ** 5) / 120,
                    np.where(x < 2, (51 + 75 * x - 210 * x ** 2 + 150 * x ** 3 - 45 * x ** 4 + 5 * x ** 5) / 120,
                             np.where(x < 3, (3 - x) ** 5 / 120, 0.0)))


def bspline7(x):
    """Septic B-spline by the truncated-power formula (support 4)."""
    x = np.asarray(x, float)
    out = np.zeros_like(x)
    from math import comb, factorial
    for k in range(9):
        out += (-1) ** k * comb(8, k) * np.maximum(x + 4 - k, 0.0) ** 7
    return out / factorial(7)


def lanczos(a):
    def w(x):
        return np.where(np.abs(x) < a, np.sinc(x) * np.sinc(x / a), 0.0)
    return w


# name -> (basis, half support r, needs prefilter, renormalise weights to unit sum)
KERNELS = {
    'catmull-rom': (keys(-0.5), 2, False, False),
    'keys-1.0': (keys(-1.0), 2, False, False),
    'lanczos3': (lanczos(3), 3, False, True),
    'lanczos4': (lanczos(4), 4, False, True),
    'bspline3': (bspline3, 2, True, False),
    'omoms3': (omoms3, 2, True, False),
    'bspline5': (bspline5, 3, True, False),
    'bspline7': (bspline7, 4, True, False),
}


def taps(name, p):
    """Tap offsets t (from floor(position)) and basis weights at fractional phase p (scalar or array).
    p array of shape (...,) -> weights (..., 2r)."""
    phi, r, _, renorm = KERNELS[name]
    t = np.arange(-r + 1, r + 1, dtype=float)
    w = phi(t - np.asarray(p, float)[..., None])
    if renorm:
        w = w / w.sum(-1, keepdims=True)
    return t, w


def symbol(name, f):
    """P(f): the transfer of the basis sampled at the integers (1 for an interpolating basis)."""
    phi, r, pre, _ = KERNELS[name]
    if not pre:
        return np.ones_like(np.asarray(f, float))
    j = np.arange(-r + 1, r)
    return (phi(j.astype(float))[None, :] * np.cos(2 * np.pi * np.asarray(f, float)[..., None] * j[None, :])).sum(-1)


def response(name, phases, f):
    """H[phase, f] (complex), prefilter included; 1-D."""
    f = np.asarray(f, float)
    out = np.empty((len(phases), len(f)), complex)
    P = symbol(name, f)
    for i, p in enumerate(phases):
        t, w = taps(name, p)
        out[i] = (w[None, :] * np.exp(-2j * np.pi * f[:, None] * (t[None, :] - p))).sum(1) / P
    return out


def cardinal(name, x, n=64):
    """The cardinal (interpolating) kernel of the scheme at real offsets x: what a unit sample at 0
    contributes at x. For a prefiltered basis the prefilter's impulse response is summed (n lattice
    terms each side)."""
    phi, r, pre, renorm = KERNELS[name]
    x = np.asarray(x, float)
    if not pre:
        if renorm:
            p = x - np.floor(x)
            t, w = taps(name, p)
            k = (np.floor(x)[..., None] + t)            # source index each tap reads
            return np.where(k == 0, w, 0.0).sum(-1)
        return phi(x)
    N = 4 * n
    f = np.fft.fftfreq(N)
    q = np.fft.ifft(1.0 / symbol(name, f)).real      # prefilter impulse response, index j mod N
    out = np.zeros_like(x)
    for j in range(-n, n + 1):
        out += q[j % N] * phi(x - j)
    return out


# ----------------------------------------------------------------------------- gathers on arrays
def prefilter(img, name, pad=48):
    """q such that sum_n q[n] phi(m - n) = img[m]; mirror-padded, solved in the Fourier domain."""
    if not KERNELS[name][2]:
        return np.asarray(img, np.float64)
    a = np.pad(np.asarray(img, np.float64), pad, mode='reflect')
    fy = np.fft.fftfreq(a.shape[0])
    fx = np.fft.rfftfreq(a.shape[1])
    F = np.fft.rfft2(a) / (symbol(name, fy)[:, None] * symbol(name, fx)[None, :])
    return np.fft.irfft2(F, a.shape)[pad:-pad, pad:-pad]


def _gather1(q, pos, name, axis):
    """Evaluate along one axis at real positions pos (1-D array of source coordinates)."""
    i0 = np.floor(pos).astype(int)
    t, w = taps(name, pos - i0)
    n = q.shape[axis]
    out = 0.0
    for k in range(len(t)):
        idx = np.clip(i0 + int(t[k]), 0, n - 1)
        v = np.take(q, idx, axis=axis)
        shape = [1, 1]
        shape[axis] = -1
        out = out + v * w[:, k].reshape(shape)
    return out


def gather(img, ypos, xpos, name, q=None):
    """Separable gather of img at the grid ypos x xpos (source coordinates, 1-D each: a rotation-free
    placement). q: a precomputed prefilter(img, name)."""
    if q is None:
        q = prefilter(img, name)
    return _gather1(_gather1(q, np.asarray(ypos, float), name, 0), np.asarray(xpos, float), name, 1)


def shift_fft(img, dy, dx):
    """Exact (periodic, band-limited) evaluation at positions (y + dy, x + dx)."""
    a = np.asarray(img, np.float64)
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    F = np.fft.rfft2(a) * np.exp(2j * np.pi * (fy * dy + fx * dx))
    # the Nyquist rows/columns of a real signal cannot carry a half-sample shift; keep them real
    return np.fft.irfft2(F, a.shape)


def gather_exact(img, ypos, xpos, up=4):
    """Near-exact evaluation at an arbitrary rotation-free grid: zero-padded FFT upsampling by `up`,
    then a septic spline on the fine lattice (its error at 1 / (2 up) cycles per fine sample is
    below 1e-6)."""
    a = np.asarray(img, np.float64)
    pad = 32
    a = np.pad(a, pad, mode='reflect')
    H, W = a.shape
    F = np.fft.fft2(a)
    G = np.zeros((H * up, W * up), complex)
    hy, hx = H // 2, W // 2
    G[:hy, :hx] = F[:hy, :hx]
    G[:hy, -hx:] = F[:hy, -hx:]
    G[-hy:, :hx] = F[-hy:, :hx]
    G[-hy:, -hx:] = F[-hy:, -hx:]
    fine = np.fft.ifft2(G).real * up * up
    return gather(fine, (np.asarray(ypos, float) + pad) * up, (np.asarray(xpos, float) + pad) * up, 'bspline7')


# ----------------------------------------------------------------------------- the DERIVED table
BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}


def band_masks(n=256):
    f1 = np.fft.fftfreq(n)
    fy, fx = f1[:, None], f1[None, :]
    fr = np.hypot(fy, fx)
    axis = (np.abs(fy) < 1.5 / n) | (np.abs(fx) < 1.5 / n)
    return f1, {b: (fr >= lo) & (fr < hi) & ~axis for b, (lo, hi) in BANDS.items()}, fr


def table(name, n=256, nphi=32, slope=0.0):
    """Band figures for independent uniform x and y phases. slope: signal amplitude ~ f^-slope inside a
    band (0 = uniform weight)."""
    phis = (np.arange(nphi) + 0.5) / nphi
    f1, masks, fr = band_masks(n)
    H = response(name, phis, f1)                      # [phase, f]
    A2 = np.abs(H) ** 2
    out = {}
    wgt = np.where(fr > 0, np.maximum(fr, 1e-6) ** (-2 * slope), 0.0)
    for b, m in masks.items():
        w = wgt * m
        w = w / w.sum()
        p2 = np.einsum('yx,py,qx->pq', w, A2, A2)      # band power kept at phase (py, px)
        amp = np.sqrt(p2)
        mean_re = H.real.mean(0)
        mean_h = H.mean(0)
        coh = (w * np.abs(np.outer(mean_re, mean_re))).sum()
        # equal-weight averaging of many frames at independent phases, at matched noise:
        # |E H|^2 / E|H|^2 per frequency (power SNR kept against de-filtering each frame first)
        eh2 = np.abs(np.outer(mean_h, mean_h)) ** 2
        e2 = np.outer(A2.mean(0), A2.mean(0))
        avg_eff = (w * eh2).sum() / (w * e2).sum()
        out[b] = dict(amp=float(np.sqrt(p2.mean())), coh=float(coh), lo=float(amp.min()), hi=float(amp.max()),
                      cov=float(amp.std() / amp.mean()), jensen=float(amp.mean() ** 2 / p2.mean()), avg_eff=float(avg_eff),
                      p00=float(np.sqrt(np.einsum('yx,y,x->', w, np.abs(response(name, [0.0], f1)[0]) ** 2,
                                                  np.abs(response(name, [0.0], f1)[0]) ** 2))),
                      p50=float(np.sqrt(np.einsum('yx,y,x->', w, np.abs(response(name, [0.5], f1)[0]) ** 2,
                                                  np.abs(response(name, [0.0], f1)[0]) ** 2))),
                      p55=float(np.sqrt(np.einsum('yx,y,x->', w, np.abs(response(name, [0.5], f1)[0]) ** 2,
                                                  np.abs(response(name, [0.5], f1)[0]) ** 2))))
    return out


def ringing(name):
    """1-D cardinal kernel: most negative value, where, and the response to a unit step and to a
    3-sample box (a clipped glint's flat top) on zero ground: deepest undershoot and how far it reaches
    (last offset from the edge with |error| > 1 % and > 0.1 %)."""
    x = np.arange(-16, 16, 1 / 64.0)
    c = cardinal(name, x)
    step = np.zeros_like(x)
    box = np.zeros_like(x)
    for n in range(0, 40):
        cn = cardinal(name, x - n)
        step += cn
        if n < 3:
            box += cn
    dark = x < -0.5                                   # positions on the dark side of the edge at -0.5
    under = step[dark].min()
    reach1 = -x[dark][np.abs(step[dark]) > 0.01].min() - 0.5 if (np.abs(step[dark]) > 0.01).any() else 0.0
    reach01 = -x[dark][np.abs(step[dark]) > 0.001].min() - 0.5 if (np.abs(step[dark]) > 0.001).any() else 0.0
    over = step[x > 0.5].max() - 1.0
    return dict(neg=float(c.min()), neg_at=float(abs(x[c.argmin()])), step_under=float(under), step_over=float(over),
                reach_1pc=float(reach1), reach_01pc=float(reach01), box_under=float(box[x < -0.5].min()))


if __name__ == '__main__':
    import sys
    slope = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    print('signal amplitude ~ f^-%g inside each band; x and y phases uniform and independent' % slope)
    print('%-12s taps  B1 amp   B2 amp  cov    B3 amp / coh   B3 at (0,0) (.5,0) (.5,.5)  min   cov    B3 avg-eff' % 'kernel')
    for k in KERNELS:
        t = table(k, slope=slope)
        print('%-12s %2d   %.4f   %.4f  %.3f  %.3f / %.3f   %.3f  %.3f  %.3f      %.3f  %.3f  %.3f' % (
            k, 2 * KERNELS[k][1], t['B1']['amp'], t['B2']['amp'], t['B2']['cov'], t['B3']['amp'], t['B3']['coh'],
            t['B3']['p00'], t['B3']['p50'], t['B3']['p55'], t['B3']['lo'], t['B3']['cov'], t['B3']['avg_eff']))
    print()
    print('%-12s cardinal min (at)   step undershoot / overshoot   reach >1%% / >0.1%% (px)   3-px box undershoot' % 'kernel')
    for k in KERNELS:
        r = ringing(k)
        print('%-12s %+.4f (%.2f)      %+.4f / %+.4f           %.2f / %.2f               %+.4f' % (
            k, r['neg'], r['neg_at'], r['step_under'], r['step_over'], r['reach_1pc'], r['reach_01pc'], r['box_under']))

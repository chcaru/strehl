"""Lane qh-compute: shared helpers (spectra, registration, filters, the local Wiener prototype).

Everything works on single-channel float64 crops of a scene-linear master (Strehl RGB32-float TIFF).
Frequencies are in cycles per output photosite. No product code; no capture is read here.
"""
import numpy as np
import tifffile

RING_W = 0.02


def load_master(path):
    """The whole master as float32 H x W x 3 (about 0.7 GB at 61 MP)."""
    a = tifffile.imread(path)
    assert a.ndim == 3 and a.shape[2] >= 3, a.shape
    return a[:, :, :3].astype(np.float32, copy=False)


def hann2(n):
    w = np.hanning(n)
    return np.outer(w, w)


def freq_grid(h, w):
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    return np.hypot(fx, fy)


def radial_power(tile, rings=None, window=True):
    """Mean |FFT|^2 per ring of width RING_W (Hann window, mean removed), normalised so that white noise of
    variance v reads v in every ring."""
    t = tile - tile.mean()
    if window:
        w = hann2(t.shape[0]) if t.shape[0] == t.shape[1] else np.outer(np.hanning(t.shape[0]),
                                                                          np.hanning(t.shape[1]))
        t = t * w
        norm = (w ** 2).sum()
    else:
        norm = t.size
    p = np.abs(np.fft.fft2(t)) ** 2 / norm
    f = freq_grid(*t.shape)
    return ring_mean(p, f, rings)


def ring_mean(p, f, rings=None):
    if rings is None:
        rings = np.arange(0.0, 0.7 + 1e-9, RING_W)
    idx = np.digitize(f.ravel(), rings) - 1
    out = np.full(len(rings) - 1, np.nan)
    pr = p.ravel()
    for i in range(len(rings) - 1):
        m = idx == i
        if m.any():
            out[i] = pr[m].mean()
    return out


def radial_cross(a, b, rings=None):
    """Real part of the cross-spectrum per ring (same normalisation as radial_power)."""
    w = hann2(a.shape[0])
    fa = np.fft.fft2((a - a.mean()) * w)
    fb = np.fft.fft2((b - b.mean()) * w)
    p = np.real(fa * np.conj(fb)) / (w ** 2).sum()
    return ring_mean(p, freq_grid(*a.shape), rings)


def ring_centres(rings=None):
    if rings is None:
        rings = np.arange(0.0, 0.7 + 1e-9, RING_W)
    return 0.5 * (rings[1:] + rings[:-1])


def band(vals, lo, hi, rings=None):
    c = ring_centres(rings)
    m = (c >= lo) & (c < hi)
    return float(np.nanmean(vals[m]))


def band_sum_2d(p2d, lo, hi):
    """Total power (mean over the plane's coefficients times share) in lo <= |f| < hi."""
    f = freq_grid(*p2d.shape)
    m = (f >= lo) & (f < hi)
    return float(p2d[m].sum() / p2d.size)


def phase_corr(a, b, up=20):
    """Shift (dy, dx) that moves b onto a, sub-pixel by local upsampled DFT around the integer peak."""
    w = hann2(a.shape[0])
    fa = np.fft.fft2((a - a.mean()) * w)
    fb = np.fft.fft2((b - b.mean()) * w)
    r0 = fa * np.conj(fb)
    r = r0 / (np.abs(r0) + 1e-12)
    c = np.real(np.fft.ifft2(r))
    r = r0  # refine on the plain cross-power: phase-only weights give noise-only frequencies a full vote
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    h, wd = c.shape
    dy0 = iy if iy <= h // 2 else iy - h
    dx0 = ix if ix <= wd // 2 else ix - wd
    # refine on a fine grid by direct DFT evaluation
    best = (-1e30, dy0, dx0)
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(wd)[None, :]
    for sy in np.arange(-1, 1 + 1e-9, 1.0 / up):
        for sx in np.arange(-1, 1 + 1e-9, 1.0 / up):
            dy, dx = dy0 + sy, dx0 + sx
            v = np.real((r * np.exp(2j * np.pi * (fy * dy + fx * dx))).sum())
            if v > best[0]:
                best = (v, dy, dx)
    return best[1], best[2]


def fourier_shift(img, dy, dx):
    h, w = img.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (fy * dy + fx * dx))))


def radial_filter(img, gain_of_f, pad=64):
    """Apply a zero-phase radial response gain_of_f(|f|) to img (mirror padded)."""
    p = np.pad(img, pad, mode='reflect')
    f = freq_grid(*p.shape)
    out = np.real(np.fft.ifft2(np.fft.fft2(p) * gain_of_f(f)))
    return out[pad:-pad, pad:-pad]


def stopband(fc_lo, fc_hi):
    """1 below fc_lo, raised cosine to 0 at fc_hi, 0 above."""
    def g(f):
        t = np.clip((f - fc_lo) / (fc_hi - fc_lo), 0, 1)
        return 0.5 * (1 + np.cos(np.pi * t))
    return g


def interp_gain(centres, gains):
    c = np.asarray(centres)
    g = np.asarray(gains)

    def fn(f):
        return np.interp(f, c, g, left=g[0], right=g[-1])
    return fn


# ---------------------------------------------------------------- the local Wiener prototype (WOLA STFT)

def _wola_windows(n):
    w = np.sqrt(np.hanning(n + 1)[:-1])  # periodic sqrt-Hann: analysis x synthesis = Hann, sums to 1 at n/2 hop
    return np.outer(w, w)


def _grid(shape, n):
    h0, w0 = shape
    hop = n // 2
    pad = n
    H, W = h0 + 2 * pad, w0 + 2 * pad
    H2 = int(np.ceil((H - n) / hop)) * hop + n
    W2 = int(np.ceil((W - n) / hop)) * hop + n
    return pad, hop, H, W, H2, W2


def _padded(img, n):
    pad, hop, H, W, H2, W2 = _grid(img.shape, n)
    x = np.pad(img, pad, mode='reflect')
    return np.pad(x, ((0, H2 - H), (0, W2 - W)), mode='reflect')


def design_local(img, lift_of_f, noise_shape_of_f, fc_stop, n=32, mode='lift', kappa=1.0,
                 stop_lo=None, stop_hi=0.5, smooth=1, level_map=None, noise_gain=1.0):
    """The prototype's design. img: one channel, linear. In each n x n window (hop n/2, sqrt-Hann WOLA):
    - the window's noise power per coefficient is measured where the optics pass nothing
      (stop_lo <= |f| <= stop_hi) and carried to every frequency by the global noise shape
      noise_shape_of_f (the stopband noise meter); a given level_map replaces the measurement;
    - the window's signal power per ring of width 1/n: S = max(P - N, 0);
    - W = S / (S + kappa N);
    - mode 'lift': gain = 1 + (lift - 1) W (today's lift where the window's S/N supports it, none where it
      does not; never below 1 inside the passband); mode 'shrink': gain = lift W (also removes noise where
      S/N is low); mode 'global': gain = lift (a plain radial filter, for controls);
    - everything past fc_stop is removed (the stopband), unless fc_stop is None.
    Returns (gains [ny, nx, n, n], level map [ny, nx])."""
    if stop_lo is None:
        stop_lo = fc_stop if fc_stop is not None else 0.45
    pad, hop, H, W, H2, W2 = _grid(img.shape, n)
    x = _padded(img, n)
    win = _wola_windows(n)
    f = freq_grid(n, n)
    ring = np.minimum(np.round(f * n).astype(int), n)
    nring = ring.max() + 1
    cnt = np.maximum(np.bincount(ring.ravel(), None, nring), 1)
    lift = lift_of_f(f)
    shape = noise_shape_of_f(f)
    stop_mask = (f >= stop_lo) & (f <= stop_hi)
    shape_stop = shape[stop_mask].mean()
    keep = np.ones_like(f) if fc_stop is None else (f < fc_stop).astype(float)
    ys = list(range(0, H2 - n + 1, hop))
    xs = list(range(0, W2 - n + 1, hop))
    wsum = (win ** 2).sum()
    P = np.empty((len(ys), len(xs), n, n))
    for i, y in enumerate(ys):
        for j, xx in enumerate(xs):
            P[i, j] = np.abs(np.fft.fft2(x[y:y + n, xx:xx + n] * win)) ** 2 / wsum
    lev = noise_gain * P[:, :, stop_mask].mean(axis=2) / shape_stop
    if level_map is not None:
        lev = level_map
    elif smooth:
        from scipy.ndimage import uniform_filter
        lev = uniform_filter(lev, size=2 * smooth + 1, mode='nearest')
    gains = np.empty_like(P)
    for i in range(len(ys)):
        for j in range(len(xs)):
            if mode == 'global':
                g = lift.copy()
            else:
                N = lev[i, j] * shape
                Pr = np.bincount(ring.ravel(), P[i, j].ravel(), nring) / cnt
                Nr = np.bincount(ring.ravel(), N.ravel(), nring) / cnt
                Sr = np.maximum(Pr - Nr, 0)
                Wr = Sr / (Sr + kappa * Nr + 1e-30)
                Wm = Wr[ring]
                g = 1 + (lift - 1) * Wm if mode == 'lift' else lift * Wm
            g = g * keep
            g[0, 0] = 1.0
            gains[i, j] = g
    return gains, lev


def apply_local(img, gains, n=32):
    pad, hop, H, W, H2, W2 = _grid(img.shape, n)
    x = _padded(img, n)
    win = _wola_windows(n)
    out = np.zeros_like(x)
    ny, nx = gains.shape[:2]
    for i in range(ny):
        y = i * hop
        for j in range(nx):
            xx = j * hop
            out[y:y + n, xx:xx + n] += np.real(np.fft.ifft2(np.fft.fft2(x[y:y + n, xx:xx + n] * win) * gains[i, j])) * win
    return out[pad:pad + img.shape[0], pad:pad + img.shape[1]]


def split_base(img, sigma=3.0):
    """A smooth base (Gaussian, sigma px) and the detail layer above it. The local design runs on the
    detail layer only, so that no window's gain multiplies the leakage of a large local mean (the plant
    showed that error at the window scale)."""
    from scipy.ndimage import gaussian_filter
    base = gaussian_filter(img, sigma, mode='reflect')
    return base, img - base


def local_restore(img, lift_of_f, noise_shape_of_f, fc_stop, sigma=3.0, design_on=None, gains=None, **kw):
    """Today's lift applied globally to the base, the local design applied to the detail layer.
    design_on: the image to design the gains on (default img); gains: reuse frozen gains.
    Returns (output, gains, level map)."""
    base, det = split_base(img, sigma)
    lev = None
    if gains is None:
        _, det_d = split_base(img if design_on is None else design_on, sigma)
        gains, lev = design_local(det_d, lift_of_f, noise_shape_of_f, fc_stop, **kw)
    out = radial_filter(base, lift_of_f) + apply_local(det, gains)
    return out, gains, lev


def engine_gate(x, restored, var_one_frame, lift_of_f, sigma=2.0, lam=1.0):
    """An emulation of the engine's noise gate (merge_cmd/optical-restore.rs gate_weights) in the linear
    domain: k = clamp(1 - lam * power * En / Ed, 0, 1) on the increment d = restored - x, Ed the Gaussian
    local mean of d^2, En that of one frame's model variance, power the white-noise power of the increment
    (mean of (lift - 1)^2 over the frequency square). The engine works in the square-root domain; this
    emulation does not, so it is a stand-in for the mechanism, not the engine's bytes."""
    from scipy.ndimage import gaussian_filter
    f = freq_grid(256, 256)
    power = float(np.mean((lift_of_f(f) - 1) ** 2))
    d = restored - x
    ed = gaussian_filter(d * d, sigma)
    en = gaussian_filter(var_one_frame, sigma)
    k = np.clip(1 - lam * power * en / np.maximum(ed, 1e-30), 0, 1)
    return x + k * d, k

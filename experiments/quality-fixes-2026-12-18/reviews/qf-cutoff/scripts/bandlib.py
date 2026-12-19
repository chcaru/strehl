"""Review qf-cutoff: green's band from single-shot RAWs, the pieces shared by the real and the planted runs.

The green sites of one RAW form a quincunx. Its spectrum at f is 1/2 [G(f) + G(f - (1/2, 1/2))], so on the lines
next to the frequency axes the folded term comes from a radius of at least 0.488 cycles/px, past any cutoff this
lens reaches at f/8 or f/11: those lines carry green's own spectrum up to 0.49 cycles/px with nothing folded in.
Two frames of one scene (noise independent) give the noise-free power as the real part of their cross-spectrum,
once each tile's translation between them is removed (integer peak of the phase correlation, then the linear
phase fitted at low frequency). The cutoff is then fitted with the engine's own model and grid
(strehl-core `fit_cutoff`, `cube_root_cutoff`), copied here line for line, the grid's floor a parameter (the
engine's is 0.40; the f/11 control needs a lower one).
"""
import numpy as np

TILE = 256
BINS = 72
BIN_WIDTH = 0.01
CENTRES = (np.arange(BINS) + 0.5) * BIN_WIDTH
AXIS_HALF = 2  # lines within 2 bins of each axis (Hann main lobe)

_f = np.fft.fftfreq(TILE)
FX, FY = np.meshgrid(_f, _f)  # FX varies along columns (x), FY along rows (y)
RADIUS = np.hypot(FX, FY)
_k = np.fft.fftfreq(TILE) * TILE
KX, KY = np.meshgrid(_k, _k)
AXIS = ((np.abs(KY) <= AXIS_HALF) | (np.abs(KX) <= AXIS_HALF))
BIN = np.minimum((RADIUS / BIN_WIDTH).astype(int), BINS)
LOW = (RADIUS > 0.012) & (RADIUS < 0.12)
_w = np.hanning(TILE)
WINDOW = np.outer(_w, _w).astype(np.float64)


def green_mask(pattern, colours, shape):
    """Boolean mask of green sites for a full frame; `pattern` the 2x2 CFA indices, `colours` the green indices."""
    m = np.zeros(shape, dtype=bool)
    for dy in (0, 1):
        for dx in (0, 1):
            if int(pattern[dy, dx]) in colours:
                m[dy::2, dx::2] = True
    return m


def tile_spectrum(tile_vals, tile_mask):
    """FFT of one windowed, mean-removed green-masked tile."""
    g = tile_vals[tile_mask]
    t = np.where(tile_mask, tile_vals - g.mean(), 0.0)
    return np.fft.fft2(t * WINDOW)


def register(f1, f2):
    """Phase factor that removes tile 2's translation from F1 conj(F2), and the translation (dy, dx)."""
    c = f1 * np.conj(f2)
    r = np.where(LOW, c / np.maximum(np.abs(c), 1e-30), 0.0)
    pc = np.real(np.fft.ifft2(r))
    iy, ix = np.unravel_index(np.argmax(pc), pc.shape)
    iy = iy - TILE if iy > TILE // 2 else iy
    ix = ix - TILE if ix > TILE // 2 else ix
    best = None
    for s in (1.0, -1.0):
        ph = np.exp(-2j * np.pi * s * (FX * ix + FY * iy))
        cc = c * ph
        val = np.real(cc[LOW]).sum()
        if best is None or val > best[0]:
            best = (val, s, cc)
    _, s, cc = best
    # Residual linear phase, weighted least squares over the low band.
    w = np.abs(cc[LOW])
    ang = np.angle(cc[LOW])
    a = np.stack([2 * np.pi * FX[LOW], 2 * np.pi * FY[LOW]], axis=1)
    aw = a * w[:, None]
    sol, *_ = np.linalg.lstsq(aw, ang * w, rcond=None)
    full = np.exp(-1j * (2 * np.pi * FX * sol[0] + 2 * np.pi * FY * sol[1]))
    # Translation in px (sign as the phase convention found; reported for orientation only).
    return (cc * full), (s * iy + s * sol[1], s * ix + s * sol[0])


def axis_bins(values):
    """Mean of `values` (real, 2-D spectrum) over the axis lines, per radial bin."""
    v = np.bincount(BIN[AXIS], weights=values[AXIS], minlength=BINS + 1)[:BINS]
    n = np.bincount(BIN[AXIS], minlength=BINS + 1)[:BINS]
    return v / np.maximum(n, 1)


def pair_terms(f1, f2):
    """Per bin on the axis lines: corrected cross power, the two auto powers; and the translation."""
    cc, shift = register(f1, f2)
    return (axis_bins(np.real(cc)), axis_bins(np.abs(f1) ** 2), axis_bins(np.abs(f2) ** 2), shift)


def mtf_diffraction(s):
    s = np.clip(s, 0.0, 1.0)
    return (2.0 / np.pi) * (np.arccos(s) - s * np.sqrt(1.0 - s * s))


def sinc(x):
    return np.sinc(x)


_MODELS = {}
FIT = (CENTRES > 0.20) & (CENTRES < 0.49)


def _models(floor, ceiling, step):
    key = (floor, ceiling, step)
    if key not in _MODELS:
        c = CENTRES[FIT]
        n = int(round((ceiling - floor) / step))
        fcs = floor + step * np.arange(n + 1)
        alphas = 0.4 + 0.05 * np.arange(57)
        base = (mtf_diffraction(c[None, :] / fcs[:, None]) * sinc(c)[None, :]) ** 2
        m = np.cbrt(c[None, None, :] ** (-alphas[None, :, None]) * base[:, None, :])
        mm = np.maximum((m * m).sum(-1), 1e-30)
        _MODELS[key] = (fcs, alphas, m, mm)
    return _MODELS[key]


def fit_cutoff(signal, floor=0.40, ceiling=0.90, step=0.004):
    """strehl-core `fit_cutoff`: A f^-alpha [MTF(f/fc) sinc f]^2 on the cube root over 0.20-0.49 (same grid,
    same first-minimum tie rule: fc outer, alpha inner)."""
    fcs, alphas, m, mm = _models(floor, ceiling, step)
    cube = np.cbrt(np.maximum(signal[FIT], 0.0))
    k = (m * cube).sum(-1) / mm
    res = np.sqrt(((cube - k[..., None] * m) ** 2).sum(-1) / FIT.sum())
    i = int(np.argmin(res))  # row-major: the first minimum in the engine's loop order
    a, b = divmod(i, len(alphas))
    return float(fcs[a]), float(alphas[b]), float(res.flat[i])


def cube_root_cutoff(signal, fc):
    """strehl-core `cube_root_cutoff`: the zero of a line through the cube root over 0.75-0.97 fc (< 0.49)."""
    idx = (CENTRES > 0.75 * fc) & (CENTRES < min(0.97 * fc, 0.49)) & (signal > 0)
    if idx.sum() < 4:
        return None
    k1, k0 = np.polyfit(CENTRES[idx], np.cbrt(signal[idx]), 1)
    return -k0 / k1 if k1 < 0 else None

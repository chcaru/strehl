"""Lane step-thin: tile spectra, placement and transfer between two renders of one stack (library for measure.py).

Tiles are 256 px of the linear master inside an ROI, Hann-windowed, mean removed, per channel. Placement of arm X on
the whole slab W: per tile phase correlation on green (sub-pixel by a parabola), an affine fit over the textured
tiles, then X's tile is cut at W's tile plus the fitted shift (whole pixels) and the remaining fraction is applied as
a Fourier phase. Convention: X(p + s) = W(p).
Bands (cycles/px of the full-resolution master): B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41 (the review's).
"""
import numpy as np

T = 256
_f = np.fft.fftfreq(T)
FY, FX = np.meshgrid(_f, _f, indexing='ij')
FR = np.hypot(FY, FX)
BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.41)}
MASK = {k: (FR >= lo) & (FR < hi) for k, (lo, hi) in BANDS.items()}
_w = np.hanning(T)
WIN = np.outer(_w, _w)


def spec(t):
    """t: (T, T, 3) float -> (3, T, T) complex spectra of the windowed, mean-removed channels."""
    t = np.asarray(t, np.float64)
    return np.stack([np.fft.fft2(WIN * (t[..., c] - t[..., c].mean())) for c in range(t.shape[-1])])


def phase_shift(a, b):
    """Sub-pixel s with b(p + s) = a(p), from green tiles a, b (T, T)."""
    A = np.fft.fft2(WIN * (a - a.mean()))
    B = np.fft.fft2(WIN * (b - b.mean()))
    R = B * np.conj(A)
    R /= np.maximum(np.abs(R), 1e-20)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)

    def par(m, z, p):
        d = m - 2 * z + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d

    dy = par(r[(iy - 1) % T, ix], r[iy, ix], r[(iy + 1) % T, ix])
    dx = par(r[iy, (ix - 1) % T], r[iy, ix], r[iy, (ix + 1) % T])
    sy = iy + dy
    sx = ix + dx
    if sy > T / 2:
        sy -= T
    if sx > T / 2:
        sx -= T
    # refine by the cross-spectrum's phase slope (B conj A = |A|^2 exp(-2 pi i f.s)) below 0.25 cycles/px
    Q0 = B * np.conj(A)
    m = (FR > 0) & (FR < 0.25)
    w = np.abs(Q0[m])
    fy, fx = FY[m], FX[m]
    M = np.array([[np.sum(w * fy * fy), np.sum(w * fy * fx)], [np.sum(w * fy * fx), np.sum(w * fx * fx)]])
    for _ in range(3):
        ph = np.angle(Q0[m] * np.exp(2j * np.pi * (fy * sy + fx * sx)))
        rhs = -np.array([np.sum(w * fy * ph), np.sum(w * fx * ph)]) / (2 * np.pi)
        d = np.linalg.solve(M, rhs)
        sy, sx = sy + d[0], sx + d[1]
    return float(sy), float(sx), float(r.max())


def grid(h, w, margin=48):
    return [(y, x) for y in range(margin, h - T - margin + 1, T) for x in range(margin, w - T - margin + 1, T)]


def fit_affine(pts, shifts, weights=None):
    """shift = c0 + c1 y + c2 x per axis, least squares (robust: drop residuals over 3 MAD, twice)."""
    P = np.array([[1.0, y, x] for y, x in pts])
    S = np.array(shifts)
    keep = np.ones(len(P), bool)
    for _ in range(3):
        cy, *_ = np.linalg.lstsq(P[keep], S[keep, 0], rcond=None)
        cx, *_ = np.linalg.lstsq(P[keep], S[keep, 1], rcond=None)
        res = np.hypot(P @ cy - S[:, 0], P @ cx - S[:, 1])
        mad = np.median(res[keep]) + 1e-3
        keep = res < max(3 * 1.4826 * mad, 0.15)
    return dict(cy=cy.tolist(), cx=cx.tolist(), used=int(keep.sum()), of=len(P),
                rms=float(np.sqrt(np.mean(res[keep] ** 2))))


def shift_at(g, y, x):
    p = np.array([1.0, y, x])
    return float(p @ np.array(g['cy'])), float(p @ np.array(g['cx']))


def cut(img, g, y, x):
    """X's tile matching W's tile at (y, x) (top-left), as a spectrum with the fractional shift applied; None at the
    ROI's edge."""
    sy, sx = shift_at(g, y + T / 2, x + T / 2)
    iy, ix = int(round(sy)), int(round(sx))
    y0, x0 = y + iy, x + ix
    if y0 < 0 or x0 < 0 or y0 + T > img.shape[0] or x0 + T > img.shape[1]:
        return None
    F = spec(img[y0:y0 + T, x0:x0 + T])
    fy, fx = sy - iy, sx - ix
    return F * np.exp(2j * np.pi * (FY * fy + FX * fx))[None]


def bandsum(P):
    """P: (3, T, T) real -> {band: (3,) sums}."""
    return {k: P[:, m].sum(1) for k, m in MASK.items()}


def selftest():
    rng = np.random.default_rng(1)
    big = rng.normal(size=(800, 800, 3))
    # band-limit
    Fb = np.fft.fft2(big, axes=(0, 1))
    fy = np.fft.fftfreq(800)[:, None]
    fx = np.fft.fftfreq(800)[None, :]
    Fb *= np.exp(-(fy ** 2 + fx ** 2) / (2 * 0.2 ** 2))[..., None]
    W = np.real(np.fft.ifft2(Fb, axes=(0, 1)))
    s = (2.3, -1.6)
    Fs = Fb * np.exp(-2j * np.pi * (fy * s[0] + fx * s[1]))[..., None]
    X = np.real(np.fft.ifft2(Fs, axes=(0, 1)))  # X(p) = W(p - s), so X(p + s) = W(p)
    a, b = W[200:456, 200:456, 1], X[200:456, 200:456, 1]
    sy, sx, _ = phase_shift(a, b)
    print('selftest shift', (round(sy, 3), round(sx, 3)), 'planted', s)
    g = dict(cy=[s[0], 0, 0], cx=[s[1], 0, 0])
    FW = spec(W[200:456, 200:456])
    FXc = cut(X, g, 200, 200)
    C = bandsum((FW * np.conj(FXc)).real)
    PW = bandsum(np.abs(FW) ** 2)
    print('selftest transfer', {k: np.round(C[k] / PW[k], 4).tolist() for k in C})


if __name__ == '__main__':
    selftest()

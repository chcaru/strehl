"""Census lane, part 2: the two-layer occlusion model, its renderer and its inversion.

Model (geometric optics, two fronto-parallel layers, foreground matte M, foreground colour F, background B):

  a pupil point u (|u| <= 1) sees a pinhole picture in which a layer defocused by radius r is displaced by r u:
      I_u(x) = (F M)(x - rF u) + (1 - M(x - rF u)) B(x - rB u)
  and the frame is the mean over the pupil. `render_pupil` computes exactly that (the control's forward model).

  The layered approximation replaces the mean of the product by the product of the means,
      I = (F M) * D_rF + (1 - M * D_rF) (B * D_rB)                              (* = convolution, D = disc)
  which is exact when either layer is in focus. `render_layered` computes it; the inversion uses it.

Inversion (`solve_background`): with P = F M (premultiplied foreground) and M known,
      S_k = P * D_rF(k)          the foreground's defocused light in frame k (the additive veil)
      A_k = 1 - M * D_rF(k)      the share of the pupil that still sees the background (the attenuation)
  B minimises sum_k w_k || I_k - S_k - A_k (B * D_rB(k)) ||^2 + lam ||B - B0||^2 by conjugate gradients, over
  the frames in which the background is close to focus. With one frame exactly at the background's focus this is
  B = (I_k - S_k) / A_k; more frames lower the noise the division by A_k amplifies.

Foreground (`solve_foreground`): from the frame focused on the foreground,
      I_f = M F + (1 - M) (B * D_rB(f))
  so P = I_f - (1 - M) (B * D_rB(f)); the matte comes from the caller (a depth label) or from `matte_from_ridge`.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.signal import fftconvolve


def disc(r, law='disc'):
    """Normalised 2-D kernel of radius r. law: 'disc' (geometric), 'gauss' (same second moment, sigma = r/2),
    'ring' (all the light on the rim: an over-corrected / annular pupil, the opposite error to a Gaussian)."""
    if r < 0.05:
        return np.ones((1, 1))
    if law == 'gauss':
        n = int(np.ceil(2.5 * r)) + 1
        y, x = np.mgrid[-n:n + 1, -n:n + 1]
        k = np.exp(-0.5 * (x * x + y * y) / (r / 2) ** 2)
        return k / k.sum()
    n = int(np.ceil(r)) + 1
    s = 5
    g = (np.arange((2 * n + 1) * s) + 0.5) / s - 0.5 - n
    yy, xx = np.meshgrid(g, g, indexing='ij')
    rr = np.hypot(xx, yy)
    k = (rr <= r).astype(float) if law == 'disc' else ((rr <= r) & (rr >= 0.8 * r)).astype(float)
    k = k.reshape(2 * n + 1, s, 2 * n + 1, s).mean(axis=(1, 3))
    return k / k.sum()


def conv(img, r, law='disc'):
    """Convolve (h, w) or (h, w, c) with the kernel of radius r, reflect borders."""
    k = disc(r, law)
    if k.size == 1:
        return img.copy()
    p = k.shape[0] // 2
    if img.ndim == 2:
        return fftconvolve(np.pad(img, p, mode='reflect'), k, mode='valid')
    return np.stack([fftconvolve(np.pad(img[..., c], p, mode='reflect'), k, mode='valid') for c in range(img.shape[-1])], axis=-1)


def pupil_points(n=11):
    g = (np.arange(n) + 0.5) / n * 2 - 1
    yy, xx = np.meshgrid(g, g, indexing='ij')
    keep = xx * xx + yy * yy <= 1
    return np.stack([xx[keep], yy[keep]], axis=1)


def render_pupil(F, M, B, rF, rB, sF=1.0, sB=1.0, n=13):
    """Exact two-layer picture: mean over pupil points of the displaced pinhole pictures. sF, sB = +-1 (which
    side of focus each layer is on; only the relative sign matters to the parallax)."""
    P = F * M[..., None]
    acc = np.zeros_like(B, dtype=np.float64)
    pts = pupil_points(n)
    for ux, uy in pts:
        Pu = ndi.shift(P, (sF * rF * uy, sF * rF * ux, 0), order=1, mode='reflect')
        Mu = ndi.shift(M, (sF * rF * uy, sF * rF * ux), order=1, mode='reflect')
        Bu = ndi.shift(B, (sB * rB * uy, sB * rB * ux, 0), order=1, mode='reflect')
        acc += Pu + (1 - Mu[..., None]) * Bu
    return acc / len(pts)


def render_layered(P, M, B, rF, rB, law='disc'):
    return conv(P, rF, law) + (1 - conv(M, rF, law))[..., None] * conv(B, rB, law)


def solve_background(frames, P, M, rF, rB, law='disc', lam=1e-3, B0=None, iters=30, floor=0.0):
    """frames: list of (h, w, c); rF, rB: per-frame radii. Returns (B, Amin) where Amin is the largest pupil
    share any used frame keeps (pixels with a small Amin are the unrecoverable ones)."""
    S = [conv(P, r, law) for r in rF]
    A = [np.clip(1 - conv(M, r, law), floor, 1)[..., None] for r in rF]
    if B0 is None:
        i0 = int(np.argmin(rB))
        B0 = (frames[i0] - S[i0]) / np.maximum(A[i0], 0.25)
    w = [1.0 / (1.0 + r) ** 2 for r in rB]

    def L(X):
        return sum(wi * conv(Ai * (Ai * conv(X, r, law)), r, law) for wi, Ai, r in zip(w, A, rB)) + lam * X

    rhs = sum(wi * conv(Ai * (Ik - Sk), r, law) for wi, Ai, Ik, Sk, r in zip(w, A, frames, S, rB)) + lam * B0
    X = B0.copy()
    R = rhs - L(X)
    Pd = R.copy()
    rs = float((R * R).sum())
    for _ in range(iters):
        Q = L(Pd)
        a = rs / max(float((Pd * Q).sum()), 1e-30)
        X += a * Pd
        R -= a * Q
        rs2 = float((R * R).sum())
        if rs2 < 1e-12 * max(float((rhs * rhs).sum()), 1e-30):
            break
        Pd = R + (rs2 / rs) * Pd
        rs = rs2
    return X, np.max(np.stack([a[..., 0] for a in A]), axis=0)


def solve_foreground(If, M, B, rB_f, law='disc'):
    """Premultiplied foreground from the frame focused on it."""
    return If - (1 - M)[..., None] * conv(B, rB_f, law)


def matte_from_ridge(If, Bblur, grow=5, lo=0.08):
    """A matte for thin bright foreground on a darker background from the foreground-focused frame: the excess
    over the defocused background, divided by its own local maximum along the structure (an opaque core is
    assumed), zero where the excess is below `lo` of the local maximum's median."""
    ex = np.clip((If - Bblur).mean(axis=-1), 0, None)
    peak = ndi.grey_dilation(ex, size=(grow, grow))
    peak = ndi.gaussian_filter(peak, 1.5)
    t = lo * np.median(peak[peak > 0]) if (peak > 0).any() else 0
    M = np.where(ex > t, ex / np.maximum(peak, 1e-9), 0)
    return np.clip(M, 0, 1)

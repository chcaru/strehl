"""A view from inside the lens's own aperture, synthesised from the aligned focal volume (no depth map).

usage: python lfview.py <vol.npy> <x0> <y0> <size> <rho> <k0> <ux> <uy> <lambda> <out.npy>

Physics (ARGUED, derived here; the projection-slice view of a focal stack as in Levin and Durand
2010, written from the paper's description): in an aligned stack a point at frame depth z is, in
frame k, a disc of radius rho |k - z| about its chief-ray position X. Light through pupil position u
(in units of the pupil radius) lands at X + u rho (k - z). Shifting frame k by u rho (k - k0) and
summing over k puts the point at X + u rho (z - k0) (a view from one side of the pupil, focused at
k0) convolved with H_u = sum_t disc(rho |t|) shifted by u rho t, which does not depend on z while
the stack covers the point's defocus range. A Wiener division by H_u gives the view.
The volume is (K, H, W, 3) float16 at plane px. Output: (size, size, 3) float32, plus raw sum.
"""
import sys

import numpy as np
from scipy.ndimage import shift as ndshift


def disc_spec(r, fy, fx):
    """Fourier transform of a unit-mass uniform disc of radius r (px) at frequencies in cycles/px."""
    q = 2 * np.pi * r * np.hypot(fy, fx)
    from scipy.special import j1
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(q > 1e-9, 2 * j1(q) / q, 1.0)
    return v


def h_spec(K, zc, rho, u, fy, fx, sigma0=0.5):
    """H_u for a point at frame depth zc, frames 0..K-1."""
    H = np.zeros(np.broadcast(fy, fx).shape, complex)
    g0 = np.exp(-2 * (np.pi * sigma0) ** 2 * (fx * fx + fy * fy))
    for k in range(K):
        t = k - zc
        sx, sy = u[0] * rho * t, u[1] * rho * t
        H += g0 * disc_spec(rho * abs(t), fy, fx) * np.exp(-2j * np.pi * (fx * sx + fy * sy))
    return H


def synth(cube, rho, k0, u, lam, zc=None):
    """cube: (K, h, w, C) float32. Returns (view, raw sum) of shape (h, w, C)."""
    K, h, w, C = cube.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    raw = np.zeros((h, w, C), np.float64)
    for k in range(K):
        s = (u[1] * rho * (k - k0), u[0] * rho * (k - k0))
        for c in range(C):
            # subpixel shift in Fourier (periodic; crops carry margins)
            F = np.fft.fft2(cube[k, :, :, c])
            raw[:, :, c] += np.real(np.fft.ifft2(F * np.exp(-2j * np.pi * (fy * s[0] + fx * s[1]))))
    zc = (K - 1) / 2 if zc is None else zc
    # the blur a point at zc carries about its displaced position X + u rho (zc - k0); dividing by it
    # removes the blur and keeps the shift
    H = h_spec(K, zc, rho, u, fy, fx)
    W = np.conj(H) / (np.abs(H) ** 2 + lam * K * K)
    view = np.zeros_like(raw)
    for c in range(C):
        view[:, :, c] = np.real(np.fft.ifft2(np.fft.fft2(raw[:, :, c]) * W))
    return view.astype(np.float32), (raw / K).astype(np.float32)


def main():
    vpath = sys.argv[1]
    x0, y0, size = (int(v) for v in sys.argv[2:5])
    rho, k0, ux, uy, lam = (float(v) for v in sys.argv[5:10])
    out = sys.argv[10]
    vol = np.load(vpath, mmap_mode="r")
    cube = np.asarray(vol[:, y0:y0 + size, x0:x0 + size, :], np.float32)
    view, raw = synth(cube, rho, k0, (ux, uy), lam)
    np.save(out, view)
    np.save(out.replace(".npy", "-raw.npy"), raw)


if __name__ == "__main__":
    main()

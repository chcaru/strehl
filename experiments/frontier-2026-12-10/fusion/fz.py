"""Fusion lane library: crops of engine-rendered single planes (batch.py) -> rings, depth, registration,
through-focus coherence and estimators.

Unit: the audit's (experiments/audit-2026-12-08/capture/bands.py): 256 px tiles, Hann window, contrast power
(image / tile mean), radial rings of 0.02 cy/px from 0.02 to 0.50 with the bins within 1.5 bins of either axis
left out, and bands B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px. Green channel of the linear master.

Signal and noise of an estimator come from two estimates built from disjoint planes (A, B): signal = real
cross-spectrum, noise = mean auto-spectrum minus it. SNR per ring = signal / noise is unchanged by any linear
filter applied to both estimates alike, so it compares estimators independently of their delivered MTF: at a
matched MTF the noise power ratio of two estimators is the inverse of their SNR ratio.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import bands  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/frontier/fusion')
CROP, T = 384, 256
M = (CROP - T) // 2
S = bands._setup(T, 1.0)
NR = len(bands.PROFILE_EDGES) - 1
RING_F = 0.5 * (bands.PROFILE_EDGES[:-1] + bands.PROFILE_EDGES[1:])
BAND_OF_RING = np.array([0 if 0.06 <= f < 0.15 else 1 if 0.15 <= f < 0.30 else 2 if f >= 0.30 else -1 for f in RING_F])
FY, FX = np.meshgrid(np.fft.fftfreq(T), np.fft.fftfreq(T), indexing='ij')


def load(name, tag):
    return np.load(SCR / 'crops' / name / (tag + '.npy'), mmap_mode='r')


def planes_available(name):
    out = []
    for p in sorted((SCR / 'crops' / name).glob('p[0-9][0-9][0-9].npy')):
        out.append(int(p.stem[1:]))
    return out


def green(arr, t):
    """Tile t's green, CROP x CROP float64."""
    return np.asarray(arr[t, :, :, 1], dtype=np.float64)


def spec(img, level):
    """Central T x T window -> windowed FFT in contrast units (divide by `level`)."""
    a = img[M:M + T, M:M + T]
    return np.fft.fft2((a - a.mean()) * S['hann']) / (level * np.sqrt(S['wE']) * T)


def ring_sum(v):
    """Real array over the FFT grid -> per-ring sums."""
    lbl = S['prof'].ravel()
    ok = lbl >= 0
    return np.bincount(lbl[ok], v.ravel()[ok], minlength=NR)[:NR]


def band_sum(rings):
    return np.array([rings[..., BAND_OF_RING == b].sum(-1) for b in range(3)]).T if rings.ndim > 1 else \
        np.array([rings[BAND_OF_RING == b].sum() for b in range(3)])


def cross(Fa, Fb):
    return ring_sum((Fa * np.conj(Fb)).real)


def shift_img(img, dy, dx):
    """Sub-pixel shift of a crop by Fourier phase (periodic; use the central window only)."""
    fy = np.fft.fftfreq(img.shape[0])[:, None]
    fx = np.fft.fftfreq(img.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (fy * dy + fx * dx))).real


_BP = None


def register(ref, mov, up=50):
    """-> (dy, dx) such that shift_img(mov, dy, dx) lines up with ref. Phase correlation on the central
    window, band-passed to 0.03-0.25 cy/px (defocus-robust), refined on an up-sampled peak."""
    global _BP
    from skimage.registration import phase_cross_correlation
    if _BP is None:
        fr = np.hypot(FY, FX)
        _BP = ((fr > 0.03) & (fr < 0.25)).astype(float)
    a = np.fft.ifft2(np.fft.fft2((ref[M:M + T, M:M + T] - ref[M:M + T, M:M + T].mean()) * S['hann']) * _BP).real
    b = np.fft.ifft2(np.fft.fft2((mov[M:M + T, M:M + T] - mov[M:M + T, M:M + T].mean()) * S['hann']) * _BP).real
    sh, _, _ = phase_cross_correlation(a, b, upsample_factor=up, normalization=None)
    return float(sh[0]), float(sh[1])


def gauss_peak(z, e):
    """Through-focus samples e(z) >= 0 -> (peak position, sigma of the POWER curve exp(-(z-D)^2 / sg^2 ... ) as a
    Gaussian exp(-(z - D)^2 / (2 w^2)), amplitude). Weighted log-parabola on the samples above 20 % of the max,
    then two Gauss-Newton refinements in the linear domain."""
    e = np.asarray(e, float)
    z = np.asarray(z, float)
    if not np.isfinite(e).all() or e.max() <= 0:
        return np.nan, np.nan, np.nan
    ok = e > 0.2 * e.max()
    if ok.sum() < 3:
        return np.nan, np.nan, np.nan
    c = np.polyfit(z[ok], np.log(e[ok]), 2, w=e[ok])
    if c[0] >= 0:
        return np.nan, np.nan, np.nan
    D, w = -c[1] / (2 * c[0]), np.sqrt(-1 / (2 * c[0]))
    A = np.exp(c[2] - c[1] ** 2 / (4 * c[0]))
    for _ in range(8):
        g = np.exp(-(z - D) ** 2 / (2 * w * w))
        r = e - A * g
        J = np.stack([g, A * g * (z - D) / w ** 2, A * g * (z - D) ** 2 / w ** 3], 1)
        try:
            d = np.linalg.lstsq(J, r, rcond=None)[0]
        except np.linalg.LinAlgError:
            break
        A, D, w = A + d[0], D + d[1], abs(w + d[2])
        if not (np.isfinite([A, D, w]).all() and w > 0.2):
            return np.nan, np.nan, np.nan
    return D, w, A


def snr_from_pair(FA, FB):
    """Two independent estimates -> (signal per ring, noise per ring)."""
    c = cross(FA, FB)
    a = 0.5 * (ring_sum(np.abs(FA) ** 2) + ring_sum(np.abs(FB) ** 2))
    return c, a - c


def fmt(v, f='%.3f'):
    return ' / '.join(f % x for x in v)


def meta(name):
    return json.load(open(SCR / (name + '-tiles-meta.json')))

"""Review of audit rows 3-4: how much of the adjacent-plane disagreement is local (non-rigid) and real?

  python placement_check.py <stack> <plane> [<plane> ...]

Independent of the engine's warp map and of the merge lane's renders. For each named plane p, the base
groups of planes p and p + 1 (the last base group of each, member 1), decoded with the capture lane's
loader; each frame's G1 lattice (half resolution, 4752 x 3168). Per 128 x 128 lattice tile (= the shared
unit's 256 photosite tile) the shift of p + 1 against p by phase correlation (upsample 100) in two
disjoint bands: L = difference of Gaussians 2-4 lattice px (about 0.04-0.08 cy/lattice px), H = DoG 0.7-1.4
px. Tiles: textured in both frames (band energy above the 70th percentile of the frame's tiles). A
similarity (scale, rotation, shift) is fitted to all tiles' shifts per band (robust, 3 passes): the best
any per-frame global map can do for this pair. Residuals after it are the local disagreement a global
map cannot remove (a lower bound on what the engine's map leaves).
Estimator noise: L and H residuals have independent estimator noise but share the true residual, so
cov(rL, rH) per axis estimates the true residual variance; rms(rL - rH)/sqrt(2) the estimator noise.
Reported in photosite px (lattice px x 2). Control: a copy of frame p shifted by (0.30, -0.20) photosite
px (Fourier) must read back, and its residual after the similarity must be about 0.
"""
import json
import os
import pathlib
import sys

import numpy as np
from scipy import ndimage
from skimage.registration import phase_cross_correlation

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\review\raw')
import common  # noqa: E402

N = 128


def g1(stack, g):
    cfa, clip, pat, meta = common.decode(stack, g['files'][0])
    lat, _ = common.lattice(cfa, pat, 'G1')
    return lat.astype(np.float64)


def dog(img, a, b):
    return ndimage.gaussian_filter(img, a) - ndimage.gaussian_filter(img, b)


def fshift(img, dy, dx):
    ky = np.fft.fftfreq(img.shape[0])[:, None]
    kx = np.fft.fftfreq(img.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (ky * dy + kx * dx))).real


def tile_shifts(A, B, band):
    a, b = dog(A, *band), dog(B, *band)
    ny, nx = A.shape[0] // N, A.shape[1] // N
    out, en = np.full((ny, nx, 2), np.nan), np.zeros((ny, nx))
    hann = np.outer(np.hanning(N), np.hanning(N))
    for j in range(ny):
        for i in range(nx):
            ta = a[j * N:(j + 1) * N, i * N:(i + 1) * N]
            tb = b[j * N:(j + 1) * N, i * N:(i + 1) * N]
            en[j, i] = min(ta.var(), tb.var()) / max(A[j * N:(j + 1) * N, i * N:(i + 1) * N].mean(), 1.0) ** 2
            s, _, _ = phase_cross_correlation(ta * hann, tb * hann, upsample_factor=100, normalization=None)
            if np.max(np.abs(s)) < 8:
                out[j, i] = s           # a(p) ~ b(p - s): b displaced by -s ... sign kept consistent across bands
    return out, en


def fit_similarity(xy, d, keep):
    for _ in range(3):
        X = np.zeros((2 * keep.sum(), 4))
        P = xy[keep]
        X[0::2] = np.c_[P[:, 0], -P[:, 1], np.ones(len(P)), np.zeros(len(P))]
        X[1::2] = np.c_[P[:, 1], P[:, 0], np.zeros(len(P)), np.ones(len(P))]
        q = np.linalg.lstsq(X, d[keep].reshape(-1), rcond=None)[0]
        pred = np.c_[q[0] * xy[:, 0] - q[1] * xy[:, 1] + q[2], q[1] * xy[:, 0] + q[0] * xy[:, 1] + q[3]]
        r = d - pred
        mag = np.hypot(*r.T)
        sd = 1.4826 * np.median(mag[keep]) + 0.01
        keep = keep & (mag < 4 * sd)
    return q, r, keep


def analyse(A, B, label):
    sL, eL = tile_shifts(A, B, (2.0, 4.0))
    sH, eH = tile_shifts(A, B, (0.7, 1.4))
    ny, nx = sL.shape[:2]
    jj, ii = np.mgrid[0:ny, 0:nx]
    xy = np.c_[(ii.ravel() + 0.5) * N - A.shape[1] / 2, (jj.ravel() + 0.5) * N - A.shape[0] / 2]  # (x, y)
    dL = sL.reshape(-1, 2)[:, ::-1]   # (dx, dy)
    dH = sH.reshape(-1, 2)[:, ::-1]
    e = np.minimum(eL, eH).ravel()
    ok = np.isfinite(dL).all(1) & np.isfinite(dH).all(1) & (e > np.percentile(e, 70))
    qL, rL, kL = fit_similarity(xy, np.nan_to_num(dL), ok.copy())
    qH, rH, kH = fit_similarity(xy, np.nan_to_num(dH), ok.copy())
    k = kL & kH
    rl, rh = rL[k] * 2, rH[k] * 2       # photosite px
    res = {'label': label, 'tiles': int(k.sum()),
           'similarity_L': {'scale_minus_1': float(qL[0]), 'rotation': float(qL[1]), 'shift_px': [float(qL[2] * 2), float(qL[3] * 2)]},
           'rms_resid_L_xy': [float(np.sqrt((rl[:, c] ** 2).mean())) for c in (0, 1)],
           'rms_resid_H_xy': [float(np.sqrt((rh[:, c] ** 2).mean())) for c in (0, 1)],
           'true_rms_xy_cov': [float(np.sqrt(max(np.mean(rl[:, c] * rh[:, c]), 0))) for c in (0, 1)],
           'corr_LH_xy': [float(np.corrcoef(rl[:, c], rh[:, c])[0, 1]) for c in (0, 1)],
           'estimator_noise_xy': [float(np.sqrt(((rl[:, c] - rh[:, c]) ** 2).mean() / 2)) for c in (0, 1)]}
    t = np.hypot(*res['true_rms_xy_cov'])
    res['true_rms_2d'] = float(t)
    return res


if __name__ == '__main__':
    stack = sys.argv[1]
    gs = common.groups(stack)
    base = {}
    for g in gs:
        if g['members'] == 4 and g['tier'] == 'base':
            base[g['plane']] = g
    out = []
    for p in map(int, sys.argv[2:]):
        A = g1(stack, base[p])
        if not out:  # control on the first pair's frame a
            C = fshift(A, -0.10, 0.15)  # lattice px = (-0.20, +0.30) photosite px in (y, x)
            c = analyse(A, C, 'control shift (dy -0.20, dx +0.30) photosite px')
            c['note'] = 'similarity shift must read about (+-0.30, +-0.20) and residuals about 0'
            print(json.dumps(c), flush=True)
            out.append(c)
        B = g1(stack, base[p + 1])
        r = analyse(A, B, f'planes {p}/{p + 1}')
        print(json.dumps(r), flush=True)
        out.append(r)
    name = pathlib.Path(stack).name
    pathlib.Path(__file__).with_name('results').mkdir(exist_ok=True)
    json.dump(out, open(pathlib.Path(__file__).with_name('results') / f'placement-{name}.json', 'w'), indent=1)

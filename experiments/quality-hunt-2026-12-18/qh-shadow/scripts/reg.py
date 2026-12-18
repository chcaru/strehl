"""Lane qh-shadow: register one master onto another (a global affine shift field from 256 px blocks).

fit(ref, mov): phase correlation of luminance on a grid of 256 px blocks whose reference shows texture (band power
0.06-0.30 over 20x the block's flat-ground level), then a least-squares affine shift field dx(x, y), dy(x, y) with
one rejection pass (residual over 0.3 px). Returns the field's six coefficients per axis and the residual rms.
`shift_at(field, y, x)` gives the shift that moves `mov` onto `ref` at a point. Masters by memmap.
"""
import numpy as np

import shadow as S

B = 256


def fit(ref, mov, step=768, y0=128, x0=128, limit=None):
    H, W = ref.shape[:2]
    pts = []
    for y in range(y0, H - B, step):
        for x in range(x0, W - B, step):
            a = S.lum(S.crop(ref, y, x, B))
            if a.mean() < 0.01:
                continue
            if S.band_power(a, 0.06, 0.30) < 1e-6:
                continue
            b = S.lum(S.crop(mov, y, x, B))
            dy, dx = S.phase_corr(a, b, up=10)
            pts.append((y + B / 2, x + B / 2, dy, dx))
            if limit and len(pts) >= limit:
                break
    p = np.array(pts)
    A = np.c_[np.ones(len(p)), p[:, 0] / 1000, p[:, 1] / 1000]
    keep = np.ones(len(p), bool)
    for _ in range(2):
        cy = np.linalg.lstsq(A[keep], p[keep, 2], rcond=None)[0]
        cx = np.linalg.lstsq(A[keep], p[keep, 3], rcond=None)[0]
        r = np.hypot(A @ cy - p[:, 2], A @ cx - p[:, 3])
        keep = r < 0.3
    rms = float(np.sqrt((r[keep] ** 2).mean()))
    return dict(cy=cy.tolist(), cx=cx.tolist(), n=int(len(p)), kept=int(keep.sum()), rms=rms,
                mean_shift=[float(np.median(p[keep, 2])), float(np.median(p[keep, 3]))])


def shift_at(f, y, x):
    v = np.array([1, y / 1000, x / 1000])
    return float(v @ f['cy']), float(v @ f['cx'])


def aligned_crop(mov, f, y, x, s, pad=24):
    """A crop of `mov` moved onto the reference's grid at (y, x), size s (integer part by indexing, the fraction by
    a Fourier shift of a padded crop)."""
    dy, dx = shift_at(f, y + s / 2, x + s / 2)
    iy, ix = int(np.floor(dy)), int(np.floor(dx))
    fy, fx = dy - iy, dx - ix
    c = S.crop(mov, y - iy - pad, x - ix - pad, s + 2 * pad)
    out = np.stack([S.fshift(c[..., k], fy, fx) for k in range(3)], -1)
    return out[pad:pad + s, pad:pad + s]

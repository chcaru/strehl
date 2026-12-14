"""Emulate the owner's Web preset on a full-size developed picture (lane screen-rest).

The product's reduced export (finish-export.md, "Where reduced pictures are written today"): develop at
full size into display values; decode sRGB to display-linear; Mitchell (B = C = 1/3) to the long edge;
output sharpening on sRGB-coded luminance (amount 0.5, radius 0.8 px, threshold 0.016, gain clamped
0.5..2, as crates/strehl-edit/src/sharpen.rs); encode. The owner's preset is an HDR AVIF; this is its
SDR rendition, written as a 16-bit sRGB TIFF, so the label of anything read from it is DERIVED.

  python webcopy.py <tag> [<tag> ...]      reads dev/<tag>/full.tiff, writes dev/<tag>/web.tiff
"""
import pathlib
import sys

import numpy as np
import scipy.ndimage as ndi
import scipy.sparse as sp
import tifffile

SCR = pathlib.Path('C:/strehl-scratch/impl/review-screen')
LONG = 2546


def srgb_decode(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def srgb_encode(y):
    y = np.clip(y, 0.0, 1.0)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - 0.055)


def mitchell(x):
    b = c = 1.0 / 3.0
    x = np.abs(x)
    out = np.zeros_like(x)
    m1 = x < 1
    m2 = (x >= 1) & (x < 2)
    out[m1] = ((12 - 9 * b - 6 * c) * x[m1] ** 3 + (-18 + 12 * b + 6 * c) * x[m1] ** 2 + (6 - 2 * b)) / 6
    out[m2] = ((-b - 6 * c) * x[m2] ** 3 + (6 * b + 30 * c) * x[m2] ** 2 + (-12 * b - 48 * c) * x[m2]
               + (8 * b + 24 * c)) / 6
    return out


def resample_matrix(n_in, n_out):
    scale = n_in / n_out
    rows, cols, vals = [], [], []
    for o in range(n_out):
        centre = (o + 0.5) * scale - 0.5
        lo = int(np.floor(centre - 2 * scale)) - 1
        hi = int(np.ceil(centre + 2 * scale)) + 1
        idx = np.arange(lo, hi + 1)
        w = mitchell((idx - centre) / scale)
        keep = w != 0
        idx, w = np.clip(idx[keep], 0, n_in - 1), w[keep]
        w = w / w.sum()
        rows += [o] * len(idx)
        cols += list(idx)
        vals += list(w)
    return sp.csr_matrix((vals, (rows, cols)), shape=(n_out, n_in), dtype=np.float64)


def sharpen(lin, amount=0.5, radius=0.8, threshold=0.016):
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    coded = srgb_encode(np.maximum(y, 0))
    r = max(1, int(np.ceil(3 * radius)))
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * radius * radius))
    k /= k.sum()
    blurred = ndi.convolve1d(ndi.convolve1d(coded, k, axis=1, mode='nearest'), k, axis=0, mode='nearest')
    detail = coded - blurred
    cored = np.sign(detail) * np.maximum(np.abs(detail) - threshold, 0)
    target = srgb_decode(np.clip(coded + amount * cored, 0, 1))
    with np.errstate(divide='ignore', invalid='ignore'):
        gain = np.clip(target / y, 0.5, 2.0)
    gain = np.where((cored == 0) | ~(y > 1e-6), 1.0, gain)
    return lin * gain[..., None]


def web(full_u16):
    h, w, _ = full_u16.shape
    ow = LONG if w >= h else int(round(w * LONG / h))
    oh = int(round(h * LONG / w)) if w >= h else LONG
    ax, ay = resample_matrix(w, ow), resample_matrix(h, oh)
    lin = srgb_decode(full_u16.astype(np.float64) / 65535.0)
    out = np.empty((oh, ow, 3))
    for c in range(3):
        out[..., c] = ay @ (ax @ lin[..., c].T).T
    out = np.maximum(out, 0)
    out = sharpen(out)
    return np.round(srgb_encode(out) * 65535).astype(np.uint16)

def web_region(region_u16, full_width=9504):
    """A region of the full-size picture reduced at the Web preset's scale (2546 / full width) and sharpened."""
    h, w, _ = region_u16.shape
    ow, oh = int(round(w * LONG / full_width)), int(round(h * LONG / full_width))
    ax, ay = resample_matrix(w, ow), resample_matrix(h, oh)
    lin = srgb_decode(region_u16.astype(np.float64) / 65535.0)
    out = np.empty((oh, ow, 3))
    for c in range(3):
        out[..., c] = ay @ (ax @ lin[..., c].T).T
    out = sharpen(np.maximum(out, 0))
    return np.round(srgb_encode(out) * 65535).astype(np.uint16)


if __name__ == '__main__':
    for tag in sys.argv[1:]:
        a = tifffile.imread(str(SCR / 'dev' / tag / 'full.tiff'))
        b = web(a)
        tifffile.imwrite(str(SCR / 'dev' / tag / 'web.tiff'), b)
        print(tag, a.shape, '->', b.shape, flush=True)

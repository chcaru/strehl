"""Fast local Laplacian filter on log2 luminance (Paris, Hasinoff, Kautz 2011; the sampled form of Aubry et
al. 2014, written from the papers).

For sample levels g_j (every `step` stops over the image's range) the image is remapped about g_j:
  d = l - g_j;  |d| <= sigma: detail, r = g_j + alpha * d   (alpha 1 keeps it, > 1 raises it)
                |d| >  sigma: edge,   r = g_j + sign(d) (alpha * sigma + beta * (|d| - sigma))
and its Laplacian pyramid is built. The output pyramid takes, at every level and pixel, the coefficient of
the remapped pyramids interpolated at the input's Gaussian-pyramid value there. Collapsing it gives an image
whose small variations (under sigma stops) keep their contrast at every scale while steps larger than sigma
are compressed by beta. The coarsest Gaussian level (the residual) is compressed about `pivot` by beta too.

A mask (the subject matte) makes the pyramids normalised: ground pixels carry no weight, so the black ground
does not pull the levels beside the silhouette.
"""
import numpy as np
from scipy import ndimage as ndi

K = np.array([1, 4, 6, 4, 1], np.float32) / 16.0


def _blur(a):
    a = ndi.convolve1d(a, K, axis=0, mode='nearest')
    return ndi.convolve1d(a, K, axis=1, mode='nearest')


def down(a, w=None):
    if w is None:
        return _blur(a)[::2, ::2]
    num = _blur(a * w)[::2, ::2]
    den = _blur(w)[::2, ::2]
    return np.where(den > 1e-6, num / np.maximum(den, 1e-6), 0.0).astype(np.float32), den.astype(np.float32)


_UPW = {}


def up(a, shape):
    """Zero-stuffed 5-tap upsampling, normalised by the same filter on the stuffing mask (exact at borders)."""
    out = np.zeros(shape, np.float32)
    out[::2, ::2] = a
    if shape not in _UPW:
        w = np.zeros(shape, np.float32)
        w[::2, ::2] = 1.0
        _UPW[shape] = _blur(w)
    return _blur(out) / _UPW[shape]


def gauss_pyr(a, levels, w=None):
    g = [a.astype(np.float32)]
    ws = [w]
    for _ in range(levels - 1):
        if w is None:
            g.append(down(g[-1]))
        else:
            d, w = down(g[-1], ws[-1])
            g.append(d)
            ws.append(w)
    return g, ws


def lap_pyr(a, levels):
    g, _ = gauss_pyr(a, levels)
    return [g[i] - up(g[i + 1], g[i].shape) for i in range(levels - 1)] + [g[-1]]


def collapse(lp):
    out = lp[-1]
    for l in reversed(lp[:-1]):
        out = up(out, l.shape) + l
    return out


def remap(l, g, sigma, alpha, beta):
    d = l - g
    a = np.abs(d)
    return g + np.where(a <= sigma, alpha * d, np.sign(d) * (alpha * sigma + beta * (a - sigma)))


def llf(l, sigma=1.0, alpha=1.0, beta=0.5, levels=None, step=None, pivot=None, mask=None, residual='remap'):
    """l: log2 luminance (2-D). Returns the filtered log2 luminance."""
    H, W = l.shape
    levels = levels or max(2, int(np.floor(np.log2(min(H, W)))) - 1)
    step = step or sigma
    if mask is not None:
        # fill the ground with a smooth extension of the subject so no pyramid level sees the black ground
        w = mask.astype(np.float32)
        fill = l.copy()
        g, ws = gauss_pyr(l, levels + 2, w)
        ext = g[-1]
        for i in range(len(g) - 2, -1, -1):
            upv = up(ext, g[i].shape)
            ext = np.where(ws[i] > 0.05, g[i], upv) if i > 0 else np.where(w > 0.5, l, upv)
        l_in = ext.astype(np.float32)
    else:
        l_in = l.astype(np.float32)
    G, _ = gauss_pyr(l_in, levels)
    lo, hi = float(l_in.min()), float(l_in.max())
    gs = np.arange(lo, hi + step, step, dtype=np.float32)
    out = [np.zeros_like(G[i]) for i in range(levels)]
    for j, gj in enumerate(gs):
        lp = lap_pyr(remap(l_in, gj, sigma, alpha, beta), levels)
        for i in range(levels - 1):
            wgt = np.clip(1.0 - np.abs(G[i] - gj) / step, 0.0, 1.0)
            out[i] += wgt * lp[i]
    piv = float(np.median(l_in)) if pivot is None else pivot
    out[-1] = remap(G[-1], piv, sigma, alpha, beta) if residual == 'remap' else (piv + beta * (G[-1] - piv) if residual == 'beta' else G[-1])
    return collapse(out)

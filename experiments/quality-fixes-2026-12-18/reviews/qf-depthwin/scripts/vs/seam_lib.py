"""qf-veilseam: pyramid operators and the veil reading shared by this lane's model scripts.

Two operator flavours:
  rev  the depth-window reviewer's model (veilblend.py): Gaussian sigma 1 (scipy, mode reflect, truncate 4),
       REDUCE = blur then [::2, ::2]; EXPAND = zero insertion, blur, x4.
  eng  the engine's (crates/strehl-core/src/pyramid.rs `reduce`, `expand`; the same taps in
       crates/strehl-gpu/src/fold.wgsl): the binomial [1, 4, 6, 4, 1] / 16, borders replicate, sizes by ceiling
       division; EXPAND as the two phases [1, 6, 1] / 8 (even) and [1, 1] / 2 (odd), borders replicate.

Side-restricted ("edge-stopping") operators, used from a level K up: a coarse cell takes the side of its centre
sample; REDUCE of side s is a normalised convolution over side-s samples only; EXPAND to a fine sample of side s
is normalised over side-s coarse samples only (ordinary EXPAND where no side-s coarse sample is in reach). The
decomposition and the collapse use the same operators, so a single image reconstructs exactly whatever the mask.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.ndimage import uniform_filter1d

KERNEL = np.array([1, 4, 6, 4, 1], np.float64) / 16.0


# ---------------------------------------------------------------- engine operators
def _reduce_axis(a, axis):
    n = a.shape[axis]
    m = (n + 1) // 2
    out = 0.0
    for t in range(5):
        idx = np.clip(2 * np.arange(m) + t - 2, 0, n - 1)
        out = out + KERNEL[t] * np.take(a, idx, axis=axis)
    return out


def reduce_eng(a):
    return _reduce_axis(_reduce_axis(a, 1), 0)


def _expand_axis(a, n_out, axis):
    n = a.shape[axis]
    x = np.arange(n_out)
    c = x // 2
    even = (x % 2) == 0
    cm1 = np.clip(c - 1, 0, n - 1)
    c0 = np.clip(c, 0, n - 1)
    cp1 = np.clip(c + 1, 0, n - 1)
    w_m1 = np.where(even, 0.125, 0.0)
    w_0 = np.where(even, 0.75, 0.5)
    w_p1 = np.where(even, 0.125, 0.5)
    shape = [1] * a.ndim
    shape[axis] = n_out
    return (w_m1.reshape(shape) * np.take(a, cm1, axis=axis) + w_0.reshape(shape) * np.take(a, c0, axis=axis)
            + w_p1.reshape(shape) * np.take(a, cp1, axis=axis))


def expand_eng(a, shape):
    return _expand_axis(_expand_axis(a, shape[1], 1), shape[0], 0)


# ---------------------------------------------------------------- the reviewer's operators
def reduce_rev(a):
    return ndi.gaussian_filter(a, 1.0)[::2, ::2]


def expand_rev(a, shape):
    up = np.zeros(shape, np.float64)
    up[::2, ::2] = a
    return ndi.gaussian_filter(up, 1.0) * 4.0


OPS = {'eng': (reduce_eng, expand_eng), 'rev': (reduce_rev, expand_rev)}


# ---------------------------------------------------------------- side-restricted operators
ONLY = None  # None: both sides restricted; 0: only side 0 (the near side) restricted, side 1 ordinary


def masked_reduce(g, s_fine, s_coarse, red):
    out = red(g)
    for v in ((0, 1) if ONLY is None else (ONLY,)):
        m = (s_fine == v).astype(np.float64)
        den = red(m)
        num = red(m * g)
        sel = (s_coarse == v) & (den > 1e-9)
        out[sel] = num[sel] / den[sel]
    return out


def masked_expand(g1, s_coarse, s_fine, shape, exp):
    out = exp(g1, shape)
    for v in ((0, 1) if ONLY is None else (ONLY,)):
        m = (s_coarse == v).astype(np.float64)
        den = exp(m, shape)
        num = exp(m * g1, shape)
        sel = (s_fine == v) & (den > 1e-6)
        out[sel] = num[sel] / den[sel]
    return out


def side_levels(side0, n):
    s = [side0.astype(np.int8)]
    for _ in range(n):
        s.append(s[-1][::2, ::2])
    return s


def build(img, n, ops='eng', sides=None, K=None):
    """Laplacian pyramid: n bands plus the base. With sides and K, operators from level K up are
    side-restricted (REDUCE from level K to K+1 and the EXPAND paired with it, and coarser)."""
    red, exp = OPS[ops]
    g = [np.asarray(img, np.float64)]
    for k in range(n):
        if sides is not None and K is not None and k >= K:
            g.append(masked_reduce(g[k], sides[k], sides[k + 1], red))
        else:
            g.append(red(g[k]))
    lap = []
    for k in range(n):
        if sides is not None and K is not None and k >= K:
            e = masked_expand(g[k + 1], sides[k + 1], sides[k], g[k].shape, exp)
        else:
            e = exp(g[k + 1], g[k].shape)
        lap.append(g[k] - e)
    lap.append(g[n])
    return lap


def collapse(lap, ops='eng', sides=None, K=None):
    red, exp = OPS[ops]
    a = lap[-1]
    n = len(lap) - 1
    for k in range(n - 1, -1, -1):
        if sides is not None and K is not None and k >= K:
            a = lap[k] + masked_expand(a, sides[k + 1], sides[k], lap[k].shape, exp)
        else:
            a = lap[k] + exp(a, lap[k].shape)
    return a


def gauss_levels(img, n, ops='eng'):
    red, _ = OPS[ops]
    g = [np.asarray(img, np.float64)]
    for _ in range(n):
        g.append(red(g[-1]))
    return g


# ---------------------------------------------------------------- readings
def row_edges(eye, rows, x_lo, x_hi):
    """veilblend.py's rule: the largest rise of the 5 px row mean over 8 px, in columns x_lo..x_hi; rows are array
    rows; returns array columns."""
    s = uniform_filter1d(eye[rows], 5, axis=1)
    rise = s[:, 8:] - s[:, :-8]
    return np.argmax(rise[:, x_lo:x_hi], axis=1) + x_lo + 4


def veil_read(img, rows, edges):
    """veilabs / veilblend reading on fixed edges: eye level -150..-100 px, veil band -32..-16 px, plus the median
    over rows of v(d) / base - 1 at d = -48, -32, -24, -16 (on the same fixed edges)."""
    base, band, prof = [], [], []
    ds = (-48, -32, -24, -16)
    for r, c in zip(rows, edges):
        b = img[r, c - 150:c - 100].mean()
        base.append(b)
        band.append(img[r, c - 32:c - 16].mean())
        prof.append([img[r, c + d] / b - 1 for d in ds])
    b, v = float(np.mean(base)), float(np.mean(band))
    med = np.median(np.array(prof), 0)
    return dict(eye=b, band=v, excess=v - b, ratio=v / b - 1, prof={d: float(m) for d, m in zip(ds, med)})


def fmt(r):
    return 'eye %.5f band %.5f excess %.5f ratio %.3f | profile 48/32/24/16: %+.3f %+.3f %+.3f %+.3f' % (
        r['eye'], r['band'], r['excess'], r['ratio'], r['prof'][-48], r['prof'][-32], r['prof'][-24], r['prof'][-16])

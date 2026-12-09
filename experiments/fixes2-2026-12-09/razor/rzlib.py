"""Razor lane helpers: four-shot assembly of all three colours, single-exposure colour, chroma metrics.

Conventions (the audit's, experiments/audit-2026-12-08/capture/bands.py and register.py): a crop is
black-removed CFA in active-area photosites starting on the active area's CFA phase; pattern[y][x] is
'R', 'G1', 'G2' or 'B'; member m's photosite q sees the subject point member 0's photosite q + s_m
sees (A7CR_SEQUENCE), plus a sub-photosite residual r_m (photosites, (y, x)).

Colour images are full-resolution arrays (R, G, B) on member 0's site grid. Two estimators:
- four-shot: each site's R, G (mean of the G1 and G2 members) and B taken from the members whose
  photosite there carries that colour (no interpolation, the pixel-shift assembly);
- single exposure: one member's own lattices only, reconstructed by normalised convolution
  (Gaussian of sigma photosites over the sampled sites of each colour). No member mixing: whatever
  colour this shows was recorded at one instant through one lens state.
Every spatial filter is applied to a 2-D plane.
"""
import numpy as np
from scipy import ndimage

A7CR_SEQUENCE = [(0, 0), (1, 0), (1, -1), (0, -1)]
EDGE = (0.554, 4488.0)   # rig.md: cutting edge x = 0.554 y + 4488 (active photosites)


def parity(pattern, colour):
    return [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] == colour]


def colour_masks(shape, pattern, sy=0, sx=0):
    """Per colour, which sites p of member 0's grid a member with offset s sees with that colour
    (its photosite q = p - s)."""
    H, W = shape
    yy = (np.arange(H)[:, None] - sy) % 2
    xx = (np.arange(W)[None, :] - sx) % 2
    out = {}
    for c in ('R', 'G1', 'G2', 'B'):
        (py, px), = parity(pattern, c)
        out[c] = (yy == py) & (xx == px)
    return out


def assemble(cfas, pattern, offsets=A7CR_SEQUENCE, residuals=None):
    """Four members -> (R, G1, G2, B) full resolution on member 0's grid, cropped by 2 px each side.
    residuals: optional per-member (ry, rx) photosites; each member's colour lattices are resampled
    (cubic, per 2-D lattice) to undo it before picking (first-order compensation)."""
    H, W = cfas[0].shape
    m = 2
    out = {c: np.full((H - 2 * m, W - 2 * m), np.nan, np.float32) for c in ('R', 'G1', 'G2', 'B')}
    for k, (cfa, (sy, sx)) in enumerate(zip(cfas, offsets)):
        if residuals is not None and k > 0:
            ry, rx = residuals[k]
            cfa = cfa.copy()
            for y in (0, 1):
                for x in (0, 1):
                    # member k's sample at lattice j sees nominal site P_j + r, so the nominal value is
                    # the lattice read at j - r/2: ndimage.shift(L, r/2)[j] = L[j - r/2]
                    cfa[y::2, x::2] = ndimage.shift(cfa[y::2, x::2], (ry / 2.0, rx / 2.0), order=3, mode='nearest')
        sub = cfa[m - sy:H - m - sy, m - sx:W - m - sx]
        cm = colour_masks(sub.shape, pattern, sy - m, sx - m)
        for c, mk in cm.items():
            out[c][mk] = sub[mk]
    for c, v in out.items():
        if np.isnan(v).any():
            raise ValueError('offsets do not cover colour %s everywhere' % c)
    return out


def four_shot_rgb(cfas, pattern, sigma=0.0, residuals=None):
    a = assemble(cfas, pattern, residuals=residuals)
    rgb = [a['R'], 0.5 * (a['G1'] + a['G2']), a['B']]
    if sigma > 0:
        rgb = [ndimage.gaussian_filter(c, sigma) for c in rgb]
    return np.stack(rgb)


def single_rgb(cfa, pattern, sigma=2.0):
    """One exposure -> low-passed full-resolution RGB by normalised convolution per colour, cropped by
    2 px each side to match four_shot_rgb."""
    cm = colour_masks(cfa.shape, pattern)
    chans = []
    for cs in (('R',), ('G1', 'G2'), ('B',)):
        mk = np.zeros(cfa.shape, bool)
        for c in cs:
            mk |= cm[c]
        num = ndimage.gaussian_filter(np.where(mk, cfa, 0).astype(np.float64), sigma)
        den = ndimage.gaussian_filter(mk.astype(np.float64), sigma)
        chans.append((num / den)[2:-2, 2:-2].astype(np.float32))
    return np.stack(chans)


def bevel_mask(shape, top, left, lo=30.0, hi=150.0, crop=2):
    """Sites whose distance right of the cutting edge (along x) lies in [lo, hi) photosites."""
    H, W = shape
    yy = np.arange(H)[:, None] + top + crop
    xx = np.arange(W)[None, :] + left + crop
    d = xx - (EDGE[0] * yy + EDGE[1])
    return (d >= lo) & (d < hi)


def chroma(rgb, mask, eps=1.0):
    """-> (a, b) log chromaticities ln(R/G), ln(B/G), each with its mean over mask removed (a
    neutral surface gives 0 whatever the white balance)."""
    R, G, B = [np.maximum(c, eps) for c in rgb]
    a = np.log(R / G)
    b = np.log(B / G)
    return a - a[mask].mean(), b - b[mask].mean()


def chroma_rms(ab, mask, weight=None):
    a, b = ab
    v = a ** 2 + b ** 2
    if weight is None:
        return float(np.sqrt(v[mask].mean()))
    w = weight[mask]
    return float(np.sqrt((v[mask] * w).sum() / w.sum()))


def corr(ab1, ab2, mask):
    """Correlation of two chroma maps over mask (both components pooled)."""
    x = np.concatenate([ab1[0][mask], ab1[1][mask]])
    y = np.concatenate([ab2[0][mask], ab2[1][mask]])
    x = x - x.mean()
    y = y - y.mean()
    return float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum()))


def display(rgb, wb, scale, gamma=1 / 2.2):
    """One display transform: per-channel white balance gains wb, divide by scale, clip, gamma, 8 bit."""
    x = np.stack([rgb[i] * wb[i] for i in range(3)], -1) / scale
    return (np.clip(x, 0, 1) ** gamma * 255 + 0.5).astype(np.uint8)

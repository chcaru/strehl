"""qf-chroma: shared functions. The product's chroma smoothing mirrored (from qh-code's chroma.py, which the
hunt's review checked against the product: median relative difference 1e-7 to 7e-5 off the glint layer), the
guided filter mirrored from this lane's Rust (`colour-carry.rs`, `STREHL_CHROMA_FILTER=guided` and
`guided-dark`), the review's classes and measures (qh-code review's chroma_review.py), and readers.

Units: a master is linear RGB in the render's output primaries; `cam` is the master taken back to camera RGB
with the render log's matrix (`cam_from_out`), which is the normalised camera RGB the write smooths
(`v = DN * wb gain * exposure gain / range`; green's white-balance gain is 1).
"""
import json
import re

import numpy as np
import tifffile
from scipy import ndimage as ndi

SIGMA = 1.0

SRGB_TO_XYZ = np.array([[0.4124564, 0.3575761, 0.1804375],
                        [0.2126729, 0.7151522, 0.0721750],
                        [0.0193339, 0.1191920, 0.9503041]])
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])
LUMA = np.array([0.2126, 0.7152, 0.0722])


def taps(sigma=SIGMA):
    r = int(np.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2).astype(np.float32)
    return r, (k / k.sum(dtype=np.float32)).astype(np.float32)


def blur(p):
    """axial_colour::blur: separable, f32 taps, edge clamped, tap order from zero."""
    r, k = taps()
    p = p.astype(np.float32)
    h, w = p.shape
    tmp = np.zeros_like(p)
    for t, kv in enumerate(k):
        idx = np.clip(np.arange(w) + t - r, 0, w - 1)
        tmp += kv * p[:, idx]
    out = np.zeros_like(p)
    for t, kv in enumerate(k):
        idx = np.clip(np.arange(h) + t - r, 0, h - 1)
        out += kv * tmp[idx, :]
    return out


def smooth_chroma(rgb):
    out = rgb.astype(np.float32).copy()
    for c in (0, 2):
        out[..., c] = rgb[..., 1] + blur(rgb[..., c] - rgb[..., 1])
    return out


def ln_var(g, dn_per_unit, gain, floor):
    """Variance of ln G for one frame's sample from the injected model: (gain s + floor^2) / s^2, s in DN.
    Samples at or under one DN take the variance at one DN (their weights are all but flat)."""
    s = np.maximum(g.astype(np.float64) * dn_per_unit, 1.0)
    return ((gain * s + floor * floor) / (s * s)).astype(np.float32)


def guided(rgb, dn_per_unit, gain, floor, k_sigma, dark_only=False, ratio=False):
    """The lane's guided filter: the product's Gaussian taps (sigma 1, radius 3) as a 7 x 7 product, each
    neighbour weighted by exp(-0.5 (ln G_j - ln G_i)^2 / (k^2 (v_i + v_j))), v the model's variance of ln G.
    `dark_only` (guided-dark): the range weight applies only to a neighbour brighter than the centre, so a
    dark sample stops borrowing from a bright side and every other pair keeps the Gaussian's weight.
    `ratio` (guided-ratio): the difference lent at the sample's own brightness, G_i sum(w d) / sum(w G), so
    shading inside the range lends no colour; where sum(w G) is not positive, the plain weighted mean.
    Edge clamped, as the product's blur."""
    r, k = taps()
    rgb = rgb.astype(np.float32)
    h, w, _ = rgb.shape
    g = rgb[..., 1]
    lg = np.log(np.maximum(g, np.float32(1e-9))).astype(np.float32)
    v = ln_var(g, dn_per_unit, gain, floor)
    inv = np.float32(-0.5 / (k_sigma * k_sigma))
    d = {c: (rgb[..., c] - g).astype(np.float32) for c in (0, 2)}
    num = {c: np.zeros((h, w), np.float32) for c in (0, 2)}
    den = np.zeros((h, w), np.float32)
    gsum = np.zeros((h, w), np.float32)
    ys, xs = np.arange(h), np.arange(w)
    for dy in range(-r, r + 1):
        yy = np.clip(ys + dy, 0, h - 1)
        for dx in range(-r, r + 1):
            xx = np.clip(xs + dx, 0, w - 1)
            nlg = lg[yy][:, xx]
            nv = v[yy][:, xx]
            diff = nlg - lg
            rw = np.exp(inv * diff * diff / (v + nv)).astype(np.float32)
            if dark_only:
                rw = np.where(diff > 0, rw, np.float32(1.0))
            wt = (k[dy + r] * k[dx + r]) * rw
            den += wt
            gsum += wt * g[yy][:, xx]
            for c in (0, 2):
                num[c] += wt * d[c][yy][:, xx]
    out = rgb.copy()
    for c in (0, 2):
        if ratio:
            ok = gsum > 0
            out[..., c] = g + np.where(ok, g * num[c] / np.where(ok, gsum, 1), num[c] / den)
        else:
            out[..., c] = g + num[c] / den
    return out


def cam_from_out(log_path):
    """strehl-core color.rs camera_to_srgb, steps 1-2: row-normalised xyz_to_cam . sRGB_to_XYZ, from the
    'XYZ->cam rows' line of the render log (4 decimals). Maps output linear RGB to camera RGB."""
    line = next(l for l in open(log_path, encoding='utf-8', errors='replace') if 'XYZ->cam rows' in l)
    v = np.array([float(x) for x in re.findall(r'-?\d+\.\d+', line.split('rows:')[1])]).reshape(3, 3)
    m = v @ SRGB_TO_XYZ
    return m / m.sum(axis=1, keepdims=True)


def baseline(path):
    desc = tifffile.TiffFile(path).pages[0].description
    b = json.loads(desc.split('DisplayBaseline:')[1].strip().splitlines()[0])
    return b['white'], b['black']


def shape(path):
    return tifffile.memmap(path, mode='r').shape


def read_crop(path, x, y, s, t=None):
    t = s if t is None else t
    return np.ascontiguousarray(tifffile.memmap(path, mode='r')[y:y + t, x:x + s]).astype(np.float32)


def oklab(v):
    return np.cbrt(np.maximum(v, 0).astype(np.float64) @ M1.T) @ M2.T


def from_oklab(l):
    return (l @ np.linalg.inv(M2).T) ** 3 @ np.linalg.inv(M1).T


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def box(a, r):
    return ndi.uniform_filter(a, size=2 * r + 1, mode='nearest')


def hp(a):
    return a - box(a, 2)


def classes(r_out, cam, white, black):
    """The hunt review's classes on the raw arm (output RGB `r_out`, camera RGB `cam`)."""
    G = cam[..., 1].astype(np.float64)
    lum = r_out @ LUMA
    lo1 = ndi.minimum_filter(G, 3, mode='nearest')
    hi1 = ndi.maximum_filter(G, 3, mode='nearest')
    lo3 = ndi.minimum_filter(G, 7, mode='nearest')
    hi3 = ndi.maximum_filter(G, 7, mode='nearest')
    core = lum > 2 * white
    ring = ndi.binary_dilation(core, np.ones((5, 5), bool)) & ~core
    lit = (lum > white / 64) & (lum < white) & ~ring & ~core
    return {
        'bright': (G >= 3 * np.maximum(lo1, 1e-9)) & (lum < white) & ~ring & ~core,
        'dark': (G <= hi1 / 3) & (lum > white / 64) & ~ring & ~core,
        'core': core,
        'ring': ring & (lum < 2 * white),
        'flat': (hi3 < 1.25 * lo3) & (lum > white / 32) & (lum < white / 2),
        'lit': lit,
        'ground': lum < 2 * black,
    }


def measure(lab_ref, lab_arm, m):
    """Signed mean OKLab x100 against the reference, chroma ratio, colour noise a/b (x100) on mask m."""
    n = int(m.sum())
    if n < 20:
        return None
    ch_r = np.hypot(lab_ref[m][:, 1], lab_ref[m][:, 2]).mean()
    ch = np.hypot(lab_arm[m][:, 1], lab_arm[m][:, 2]).mean()
    diff = (lab_arm[m] - lab_ref[m]) * 100
    return {'n': n, 'dL': diff[:, 0].mean(), 'da': diff[:, 1].mean(), 'db': diff[:, 2].mean(),
            'ratio': ch / ch_r, 'na': 100 * hp(lab_arm[..., 1])[m].std(), 'nb': 100 * hp(lab_arm[..., 2])[m].std()}

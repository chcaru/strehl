"""Finish-lane analysis helpers (audit-finish-2026-12-08).

Band transfer: bands are differences of Gaussians, b0 = I - G(1), bk = G(2^(k-1)) - G(2^k),
so b0 carries periods of about 2-6 px, b1 4-12 px, b2 8-25 px, b3 16-50 px, b4 32-100 px.
For an input band a and an output band b over a mask:
  gain = sum(a*b) / sum(a*a)            coherent transfer; added uncorrelated noise does not raise it
  nsr  = sum((b - gain*a)^2) / sum(a*a) what the output carries that is not a scaled input
Fooled by: a spatially varying gain (a mean gain hides local loss), and by signal-dependent
error correlated with a (rounding of a smooth ramp correlates with the ramp). Controls in
controls.py.
"""
import json, pathlib
import numpy as np
from scipy import ndimage as ndi

KR, KG, KB = 0.2126, 0.7152, 0.0722
SIGMAS = [1, 2, 4, 8, 16]


def load_dump(d, name, ch=3):
    d = pathlib.Path(d)
    m = json.loads((d / 'meta.json').read_text())
    x0, y0, x1, y1 = m['rect']
    dt = np.uint8 if name.endswith('.u8') else np.float32
    a = np.fromfile(d / name, dtype=dt)
    return a.reshape(y1 - y0, x1 - x0, ch), m


def luma(rgb):
    return KR * rgb[..., 0] + KG * rgb[..., 1] + KB * rgb[..., 2]


def srgb_encode(v):
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def srgb_decode(v):
    return np.where(v <= 0.04045, v / 12.92, np.power((v + 0.055) / 1.055, 2.4))


def pq_encode(nits):
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    y = np.power(np.clip(nits, 0, 10000) / 10000.0, m1)
    return np.power((c1 + c2 * y) / (1 + c3 * y), m2)


def pq_decode(code):
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    p = np.power(np.clip(code, 0, 1), 1 / m2)
    return 10000.0 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)


M709_2020 = np.array([[0.6274040, 0.3292820, 0.0433136],
                      [0.0690970, 0.9195400, 0.0113612],
                      [0.0163916, 0.0880132, 0.8955950]])


def bands(img, sigmas=SIGMAS):
    img = img.astype(np.float32)
    prev = img
    out = []
    for s in sigmas:
        g = ndi.gaussian_filter(img, s, mode='nearest')
        out.append(prev - g)
        prev = g
    return out


def transfer(a, b, mask=None, sigmas=SIGMAS):
    """Per-band coherent gain and residual NSR of output b against input a (2-D)."""
    rows = []
    for ba, bb in zip(bands(a, sigmas), bands(b, sigmas)):
        if mask is not None:
            ba, bb = ba[mask], bb[mask]
        aa = float(np.sum(ba.astype(np.float64) ** 2))
        ab = float(np.sum(ba.astype(np.float64) * bb))
        g = ab / aa if aa > 0 else float('nan')
        r = float(np.sum((bb - g * ba).astype(np.float64) ** 2)) / aa if aa > 0 else float('nan')
        rows.append({'gain': g, 'nsr': r, 'rms_in': (aa / ba.size) ** 0.5})
    return rows


def erode(mask, r):
    return ndi.binary_erosion(mask, iterations=r) if r > 0 else mask


def png(path, rgb8):
    from PIL import Image
    Image.fromarray(np.ascontiguousarray(rgb8)).save(path)

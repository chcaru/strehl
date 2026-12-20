"""Review qf-review-huekeep: my own colour code (written without the lane's hk.py).

Rec.2020 light in nits <-> BT.709 linear; Oklab (scale-free hue); ICtCp (absolute, PQ); CIE u'v'.
"""
import numpy as np


def prim_to_xyz(xr, yr, xg, yg, xb, yb, xw=0.3127, yw=0.3290):
    def col(x, y):
        return np.array([x / y, 1.0, (1 - x - y) / y])
    p = np.stack([col(xr, yr), col(xg, yg), col(xb, yb)], axis=1)
    s = np.linalg.solve(p, col(xw, yw))
    return p * s


X709 = prim_to_xyz(0.640, 0.330, 0.300, 0.600, 0.150, 0.060)
X2020 = prim_to_xyz(0.708, 0.292, 0.170, 0.797, 0.131, 0.046)
M709_2020 = np.linalg.solve(X2020, X709)
M2020_709 = np.linalg.inv(M709_2020)
Y709 = X709[1]
Y2020 = X2020[1]

# Oklab (Ottosson), from linear BT.709.
OK1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
OK2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def oklab709(rgb):
    lms = rgb @ OK1.T
    return np.cbrt(lms) @ OK2.T


def oklab2020(nits):
    return oklab709(nits @ M2020_709.T)


# ICtCp (BT.2100), from Rec.2020 nits.
LMS2100 = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]], dtype=np.float64) / 4096
ICTCP = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]], dtype=np.float64) / 4096


def pq_oetf(nits):
    m1, m2 = 2610 / 16384, 2523 / 4096 * 128
    c1, c2, c3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    y = np.clip(nits / 10000.0, 0, None) ** m1
    return ((c1 + c2 * y) / (1 + c3 * y)) ** m2


def pq_eotf(e):
    m1, m2 = 2610 / 16384, 2523 / 4096 * 128
    c1, c2, c3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    e = np.clip(e, 0, 1) ** (1 / m2)
    return 10000.0 * (np.maximum(e - c1, 0) / (c2 - c3 * e)) ** (1 / m1)


def ictcp(nits):
    return pq_oetf(nits @ LMS2100.T) @ ICTCP.T


def uvp709(rgb):
    xyz = rgb @ X709.T
    d = xyz[:, 0] + 15 * xyz[:, 1] + 3 * xyz[:, 2]
    d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    w = np.array([0.3127 / 0.3290, 1.0, (1 - 0.3127 - 0.3290) / 0.3290])
    dw = w[0] + 15 + 3 * w[2]
    return np.stack([4 * xyz[:, 0] / d - 4 * w[0] / dw, 9 * xyz[:, 1] / d - 9 / dw], axis=1)


def hue_of(space, nits2020):
    """Hue angle (degrees) and chroma of Rec.2020 light in nits, in a named space."""
    if space == 'oklab':
        c = oklab2020(nits2020)[:, 1:3]
    elif space == 'ictcp':
        c = ictcp(nits2020)[:, [2, 1]]  # (P, T): hue = atan2(T, P)
    elif space == 'uv':
        c = uvp709(nits2020 @ M2020_709.T)
    else:
        raise ValueError(space)
    return np.degrees(np.arctan2(c[:, 1], c[:, 0])), np.hypot(c[:, 0], c[:, 1])


def dh(a, b):
    return (a - b + 180) % 360 - 180


def pc(v, ps=(5, 50, 95)):
    v = np.asarray(v)
    if v.size == 0:
        return 'n/a'
    return ' / '.join(f'{np.percentile(v, p):.3g}' for p in ps)


def decode(path):
    import imagecodecs
    a = imagecodecs.avif_decode(open(path, 'rb').read())
    assert a.dtype == np.uint16 and a.ndim == 3 and a.shape[2] == 3, (a.dtype, a.shape)
    return a


def load_dump(prefix):
    import json
    meta = json.load(open(prefix + '.json'))
    n = meta.get('arms', 7)
    idx = np.fromfile(prefix + '.idx', dtype=np.uint32)
    rec = np.fromfile(prefix + '.rec', dtype=np.float32).reshape(-1, 3 + 3 * n)
    flg = np.fromfile(prefix + '.flg', dtype=np.uint8)
    return idx, rec, flg, meta

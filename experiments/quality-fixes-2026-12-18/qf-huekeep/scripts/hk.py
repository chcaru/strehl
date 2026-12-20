"""Lane qf-huekeep: shared loading and colour measures for the dumps of qfk_dump.

A dump <name>.idx (u32, high bit = above white: a channel of `pre` over 1), <name>.rec (f32 per
record: pre (3, linear BT.709, white 1), then the light of each arm (3 each, Rec.2020 nits after
hdr_gamut)), <name>.flg (u8 per record: bit k = hdr_gamut acted on arm k), <name>.json.
Arms: 0 today, 1 max0, 2 hue1, 3 hue2, 4 lum1, 5 refY, 6 prod.
"""
import json

import numpy as np

D = 'C:/strehl-scratch/impl/qf-huekeep/dump/'
ARMS = ['today', 'max0', 'hue1', 'hue2', 'lum1', 'refY', 'prod']
M709_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
M2020_XYZ = np.array([[0.6370, 0.1446, 0.1689], [0.2627, 0.6780, 0.0593], [0.0000, 0.0281, 1.0610]])
# The product's own BT.709 -> Rec.2020 matrix (color.rs).
M709_2020 = np.array([[0.627404, 0.329283, 0.043313],
                      [0.069097, 0.919540, 0.011363],
                      [0.016391, 0.088013, 0.895596]])
Y709 = np.array([0.2126, 0.7152, 0.0722])
Y2020 = np.array([0.2627, 0.6780, 0.0593])
LMS = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]], dtype=np.float64) / 4096


def load(name, d=D):
    meta = json.load(open(d + name + '.json'))
    n_arms = meta.get('arms', 7)
    idx = np.fromfile(d + name + '.idx', dtype=np.uint32)
    rec = np.fromfile(d + name + '.rec', dtype=np.float32).reshape(-1, 3 + 3 * n_arms).astype(np.float64)
    flg = np.fromfile(d + name + '.flg', dtype=np.uint8)
    pre = rec[:, 0:3]
    light = [rec[:, 3 + 3 * k:6 + 3 * k] for k in range(n_arms)]
    return idx, pre, light, flg, meta


M2020_709 = np.linalg.inv(M709_2020)


def uv_raw(rgb, m):
    xyz = rgb @ m.T
    d = xyz[:, 0] + 15 * xyz[:, 1] + 3 * xyz[:, 2]
    d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    return np.stack([4 * xyz[:, 0] / d, 9 * xyz[:, 1] / d], axis=1)


# D65 as the BT.709 matrix maps equal channels: every u'v' below goes through this one matrix, and
# Rec.2020 light is first carried back to BT.709 by the exact inverse of the product's matrix, so a
# pure scaling of a colour reads a turn of exactly 0 (control P9).
WP = uv_raw(np.ones((1, 3)), M709_XYZ)[0]


def uv(rgb, m):
    xyz = rgb @ m.T
    d = xyz[:, 0] + 15 * xyz[:, 1] + 3 * xyz[:, 2]
    d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    return np.stack([4 * xyz[:, 0] / d, 9 * xyz[:, 1] / d], axis=1) - WP


def uv709(rgb):
    return uv(rgb, M709_XYZ)


def uv2020(rgb):
    return uv(rgb @ M2020_709.T, M709_XYZ)


def sat(c):
    return np.hypot(c[:, 0], c[:, 1])


def hue(c):
    return np.degrees(np.arctan2(c[:, 1], c[:, 0]))


def turn(a, b):
    """Signed hue of a minus hue of b (u'v' offsets from D65), degrees in (-180, 180]."""
    d = hue(a) - hue(b)
    return (d + 180) % 360 - 180


def pq(y):
    m1, m2 = 2610 / 16384, 2523 / 4096 * 128
    c1, c2, c3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    y = np.clip(y / 10000.0, 0, None) ** m1
    return ((c1 + c2 * y) / (1 + c3 * y)) ** m2


def pq_inv(e):
    m1, m2 = 2610 / 16384, 2523 / 4096 * 128
    c1, c2, c3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    e = np.clip(e, 0, 1) ** (1 / m2)
    return 10000.0 * (np.maximum(e - c1, 0) / (c2 - c3 * e)) ** (1 / m1)


def itp(rgb2020_nits):
    lms = rgb2020_nits @ LMS.T
    l, m, s = [pq(lms[:, k]) for k in range(3)]
    i = 0.5 * l + 0.5 * m
    ct = (6610 * l - 13613 * m + 7003 * s) / 4096
    cp = (17933 * l - 17390 * m - 543 * s) / 4096
    return np.stack([i, 0.5 * ct, cp], axis=1)


def de_itp(a, b):
    return 720.0 * np.sqrt(((a - b) ** 2).sum(axis=1))


def pc(v, ps=(5, 50, 95)):
    if v.size == 0:
        return 'n/a'
    return ' / '.join(f'{np.percentile(v, p):.3g}' for p in ps)

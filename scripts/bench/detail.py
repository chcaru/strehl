"""Fine detail, as `lost` and `w.why` measure it, and pictures as PNG files. No call lives here."""
import functools
import struct
import zlib

import numpy as np

from . import closed

# Detail is what a blur of 1 px leaves and one of 2 px takes away, in `steady` light. A wider band, or
# the light as it is, takes the rim of a blurred glint for the sharpest thing there is: at 14 spots of a
# beetle, 40 px a side, a band of 1 to 4 px in plain light named a wrong plane six times, this one never.
NEAR, FAR = 1.0, 2.0


def blur(a, sigma):
    """`a` under a round Gaussian; the edge goes on past the edge."""
    r = int(4 * sigma + 0.5)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        wide = np.moveaxis(np.pad(a, [(r, r) if q == axis else (0, 0) for q in (0, 1)], 'edge'), axis, 0)
        a = np.moveaxis(sum(v * wide[q:q + a.shape[axis]] for q, v in enumerate(k)), 0, axis)
    return a


def steady(a, dark=1.8, slope=0.4):
    """Light in counts, bent so that the sensor's noise has a variance of 1 everywhere, bright or dark.
    `dark` and `slope`: the noise variance at black and for each count more."""
    return 2 / np.sqrt(slope) * np.sqrt(np.maximum(np.asarray(a, np.float64), 0) + dark / slope)


def expected(a, dark=1.8, slope=0.4):
    """The noise variance that `steady` reckons with at light `a`."""
    return dark + slope * np.maximum(a, 0)


def band(a):
    """The fine detail of `a`: about 3 to 8 px across."""
    return blur(a, NEAR) - blur(a, FAR)


def sample(a, row, col):
    """`a` read between its samples (Catmull-Rom), at arrays of rows and columns."""
    r0, c0 = np.floor(row).astype(int), np.floor(col).astype(int)

    def weights(t):
        return (((-0.5 * t + 1.0) * t - 0.5) * t, (1.5 * t - 2.5) * t * t + 1.0,
                ((-1.5 * t + 2.0) * t + 0.5) * t, (0.5 * t - 0.5) * t * t)

    wr, wc = weights(row - r0), weights(col - c0)
    h, w = a.shape
    out = np.zeros(np.shape(row))
    for i in range(4):
        rows = np.clip(r0 - 1 + i, 0, h - 1)
        out += wr[i] * sum(wc[j] * a[rows, np.clip(c0 - 1 + j, 0, w - 1)] for j in range(4))
    return out


def green(mosaic):
    """Green at every pixel of a mosaic whose first sample is red: measured on every second one, and
    the mean of its four neighbours between them."""
    r, c = np.indices(mosaic.shape)
    is_green = (r + c) % 2 == 1
    p = np.pad(np.where(is_green, mosaic, 0.0), 1, 'reflect')
    return np.where(is_green, mosaic, (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)


@functools.lru_cache
def noise_left():
    """The share of a green site's noise variance that is left in `band` of a shot's green, laid on
    another grid: read once from made noise."""
    n = 320
    made = np.random.default_rng(1).standard_normal((n, n))
    i, j = np.indices((n - 40, n - 40)) + 20.0
    return float(band(sample(green(made), 0.98 * i + 3.3, 0.98 * j + 2.7))[20:-20, 20:-20].var())


@functools.lru_cache
def white_left():
    """The same for a placed plane, which has green at every pixel: the share of white noise."""
    made = np.zeros((41, 41))
    made[20, 20] = 1
    return float((band(made) ** 2).sum())


def picture(a, stops=0.0, white=None):
    """An array of linear light [i, j] or [i, j, 3] as 8-bit codes: `stops` brighter, sRGB's curve."""
    a = np.nan_to_num(np.asarray(a, np.float64))
    a = a if a.ndim == 3 else np.repeat(a[..., None], 3, 2)
    white = float(np.percentile(a, 99.5)) if white is None else white
    v = np.clip(a / max(white, 1e-9) * 2.0 ** stops, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (255 * v + 0.5).astype(np.uint8)


def save_png(codes, file):
    """8-bit codes [i, j, 3] as a new PNG: never over an old one, and never in a capture folder."""
    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data)))

    h, w = codes.shape[:2]
    rows = b''.join(b'\0' + row.tobytes() for row in codes)
    closed.refuse(file)
    with closed.new(file) as part, open(part, 'xb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))
    return str(file)

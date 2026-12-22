"""The hunt's viewer: one display transform for every tile, native pixels, no resampling.

Light in nits, Rec.2020 (the export's), goes to sRGB primaries, negative parts cut to 0. The largest channel m = light / 203 is kept as
it is up to 0.5 and bent above it by f(m) = 0.5 + 0.5 g(u) / g(U), g(u) = u / (1 + u), u = (m - 0.5) / 0.5, U at 1000 nits; the three
channels share the factor, so hue is kept and nothing up to 1000 nits clips. Then the sRGB curve and 8 bits. "x8" and "x64" multiply
the light first. A mean grey of 50 nits therefore reads 0.246 linear, code 136.
"""
import pathlib

import numpy as np
from PIL import Image, ImageDraw

W = pathlib.Path('C:/strehl-scratch/impl/qf-javanicahunt')
M709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]], np.float32)
LUM = np.array([0.2627, 0.6780, 0.0593], np.float32)
T = 400
U = (1000 / 203 - .5) / .5


def curve(m):
    u = np.maximum(m - .5, 0) / .5
    return np.where(m <= .5, m, .5 + .5 * (u / (1 + u)) / (U / (1 + U)))


def show(a, gain=1.0):
    v = np.maximum((np.asarray(a, np.float32) * gain / 203.0) @ M709.T, 0)
    m = v.max(-1, keepdims=True)
    v = np.clip(v * (curve(m) / np.maximum(m, 1e-12)), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (v * 255 + .5).astype(np.uint8)


def sheet(a, r, c, gains, n=2, gap=4):
    """n x n tiles from tile row r, column c, once for each gain, side by side, with a grey gutter between tiles."""
    s = n * T + (n - 1) * gap
    out = np.full((s, len(gains) * s + (len(gains) - 1) * 3 * gap, 3), 90, np.uint8)
    for k, g in enumerate(gains):
        for i in range(n):
            for j in range(n):
                b = a[(r + i) * T:(r + i + 1) * T, (c + j) * T:(c + j + 1) * T]
                if b.size:
                    y, x = i * (T + gap), k * (s + 3 * gap) + j * (T + gap)
                    out[y:y + b.shape[0], x:x + b.shape[1]] = show(b, g)
    return out


def crop(a, x, y, w=400, h=None, gain=1.0, zoom=1):
    v = show(a[y:y + (h or w), x:x + w], gain)
    return np.repeat(np.repeat(v, zoom, 0), zoom, 1)


def save(v, path):
    Image.fromarray(v).save(path)


def steps(a, half=.1, sigma=48):
    """For smooth places only: log2 light less its own blur, +-half a stop fraction from black to white. Shows steps the eye cannot see."""
    import cv2
    y = np.log2(np.maximum(np.asarray(a, np.float32) @ LUM, 1e-3))
    d = y - cv2.GaussianBlur(y, (0, 0), sigma)
    return np.repeat((np.clip(d / (2 * half) + .5, 0, 1) * 255).astype(np.uint8)[..., None], 3, 2)

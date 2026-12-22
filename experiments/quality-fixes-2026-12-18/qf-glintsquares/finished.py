"""Crops of finished HDR pictures (AVIF, Rec.2020, PQ) at native scale.

    python finished.py OUT.png FULL.avif WEB.avif x,y [x,y ...] [size=48] [scale=8] [white=203]

x,y are full-size (master) pixels. Per place one row: the full-size export round the place, and the Web export round the
same place (its own pixels, so it shows more of the animal). Display: light over `white` nits, Rec.2020 to sRGB, clipped,
sRGB coded; the same transform for every panel. Nearest-neighbour enlargement by `scale` only (scale=1: native).
"""
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image

M709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]], np.float32)
m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32


def load(path):
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
    v = np.arange(1024) / 1023.0
    p = np.power(v, 1 / m2)
    lut = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
    return lut, a


def cut(im, x, y, n, k, white):
    lut, a = im
    x0, y0 = min(max(int(x) - n // 2, 0), a.shape[1] - n), min(max(int(y) - n // 2, 0), a.shape[0] - n)
    v = np.clip(lut[a[y0:y0 + n, x0:x0 + n, :3]] / white @ M709.T, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    v = (v * 255 + 0.5).astype(np.uint8).repeat(k, 0).repeat(k, 1)
    return np.pad(v, ((0, 4), (0, 4), (0, 0)), constant_values=128)


if __name__ == '__main__':
    o = dict(a.split('=') for a in sys.argv[4:] if '=' in a)
    at = [tuple(float(v) for v in a.split(',')) for a in sys.argv[4:] if '=' not in a]
    n, k, white = int(o.get('size', 48)), int(o.get('scale', 8)), float(o.get('white', 203))
    full, web = load(sys.argv[2]), load(sys.argv[3])
    r = web[1].shape[1] / full[1].shape[1]
    Image.fromarray(np.concatenate([np.concatenate(
        [cut(full, x, y, n, k, white), cut(web, x * r, y * r, n, k, white)], 1) for x, y in at], 0)).save(sys.argv[1])

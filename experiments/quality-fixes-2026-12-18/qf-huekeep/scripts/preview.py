"""Lane qf-huekeep: an SDR preview PNG of an off/on pair of HDR crops, side by side, for orientation
only (the owner judges the HDR files). One display transform for both sides: Rec.2020 nits to
BT.709, divided by <scale> nits (default 1000, so the peak is the SDR white and nothing clips at
the peak), clipped to 0..1, sRGB-coded. A gap of 8 px between the sides.

usage: python preview.py <off.avif> <on.avif> <out.png> [scale nits]
"""
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from decode import light_of  # noqa: E402
from hk import M2020_709  # noqa: E402

off, on, out = sys.argv[1:4]
scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1000.0


def sdr(path):
    L = light_of(path).astype(np.float64)
    v = np.clip((L @ M2020_709.T) / scale, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


a, b = sdr(off), sdr(on)
gap = np.full((a.shape[0], 8, 3), 255, np.uint8)
Image.fromarray(np.concatenate([a, gap, b], axis=1)).save(out)
print(out, a.shape)

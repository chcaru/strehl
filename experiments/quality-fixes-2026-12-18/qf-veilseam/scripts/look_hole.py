"""qf-veilseam: a 96 px window round the largest 'hole' component of the HDR exports, today | cured-plain | cured,
shown 4x by pixel repetition (for looking only; display white 20 nits as pairs.py).

    python -I look_hole.py <today> <plain> <cured> <out png> <cx> <cy>
"""
import sys

import imagecodecs
import numpy as np
from PIL import Image

M1, M2 = 2610 / 16384, 2523 / 4096 * 128
C1, C2, C3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
R = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
cx, cy = int(sys.argv[5]), int(sys.argv[6])
tiles = []
for p in sys.argv[1:4]:
    c = imagecodecs.avif_decode(open(p, 'rb').read())[cy - 48:cy + 48, cx - 48:cx + 48]
    e = np.clip(c / 1023.0, 0, 1) ** (1 / M2)
    n = 10000.0 * (np.maximum(e - C1, 0) / (C2 - C3 * e)) ** (1 / M1)
    v = np.clip((n / 20.0) @ R.T, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    t = (v * 255 + 0.5).astype(np.uint8).repeat(4, 0).repeat(4, 1)
    tiles += [t, np.full((t.shape[0], 8, 3), 255, np.uint8)]
Image.fromarray(np.hstack(tiles[:-1])).save(sys.argv[4])

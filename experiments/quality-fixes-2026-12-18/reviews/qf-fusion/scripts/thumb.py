"""Overview of a linear master: every n-th pixel, T3-like display (x gain, soft knee, sRGB), a 256 px grid.

    python -I thumb.py <master> <out.png> <n> <gain>
"""
import sys

import numpy as np
import tifffile
from PIL import Image

src, out, n, gain = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
a = np.asarray(tifffile.memmap(src, mode='r')[::n, ::n]).astype(np.float32) * gain
a = np.where(a <= 0.8, a, 0.8 + 0.2 * (1 - np.exp(-(a - 0.8) / 0.8)))
a = np.clip(a, 0, 1)
a = np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.power(a, 1 / 2.4) - 0.055)
img = (a * 255 + 0.5).astype(np.uint8)
step = max(1, 512 // n)
img[::step, :, :] = (img[::step, :, :] * 0.5 + 64).astype(np.uint8)
img[:, ::step, :] = (img[:, ::step, :] * 0.5 + 64).astype(np.uint8)
Image.fromarray(img).save(out)
print(out, img.shape, 'grid every 512 master px')

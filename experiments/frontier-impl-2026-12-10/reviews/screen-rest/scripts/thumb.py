"""Orientation-only overview of a developed picture (every 8th pixel, a grid every 1000 full-size px)."""
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

src, dst = sys.argv[1], sys.argv[2]
a = tifffile.memmap(src)[::8, ::8]
a = np.clip(np.round(a / 257.0), 0, 255).astype(np.uint8)
im = Image.fromarray(np.ascontiguousarray(a))
d = ImageDraw.Draw(im)
for k in range(0, a.shape[1], 125):
    d.line([(k, 0), (k, a.shape[0])], fill=(80, 80, 200))
    d.text((k + 2, 2), str(k * 8), fill=(255, 255, 0))
for k in range(0, a.shape[0], 125):
    d.line([(0, k), (a.shape[1], k)], fill=(80, 80, 200))
    d.text((2, k + 2), str(k * 8), fill=(255, 255, 0))
im.save(dst)

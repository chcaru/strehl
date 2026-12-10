"""Orientation only: a 1/8 overview of a master with the TEST blocks outlined (white) and block indices.

  python overview.py <master> <out.png> [white]
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

import lib

a = lib.load(sys.argv[1])
white = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0 * float(np.percentile(a[::16, ::16] @ lib.LUMA, 90))
H, W = a.shape[0] // 8 * 8, a.shape[1] // 8 * 8
t = a[:H, :W].reshape(H // 8, 8, W // 8, 8, 3).mean((1, 3)) / white
t = np.clip(t, 0, 1)
t = np.where(t <= 0.0031308, 12.92 * t, 1.055 * t ** (1 / 2.4) - 0.055)
im = Image.fromarray((t * 255 + 0.5).astype(np.uint8))
dr = ImageDraw.Draw(im)
tr, te = lib.blocks(a.shape)
for y0, x0 in te:
    dr.rectangle([x0 // 8, y0 // 8, (x0 + lib.BLOCK) // 8 - 1, (y0 + lib.BLOCK) // 8 - 1], outline=(255, 255, 255))
    dr.text((x0 // 8 + 3, y0 // 8 + 2), '%d,%d' % (y0, x0), fill=(255, 255, 0))
im.save(sys.argv[2])
print('white', white)

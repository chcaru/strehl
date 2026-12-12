"""Reviewer of restore-bright: orientation crop of a master (render's own coordinates), not a measurement.

  python -I mpeek.py <tag> <y0> <x0> <size> <out.png> [gain]

Native pixels, value * gain / 0.12 clipped, gamma 1/2.2, with a tick every 32 px on the top and left borders.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

tag, y0, x0, size, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
gain = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
m = tifffile.imread('C:/strehl-scratch/impl/review-restore/out/%s/master.tiff' % tag, maxworkers=4)
scale = 3.17 if tag.startswith(('B7', 'B2')) else 1.0
c = m[y0:y0 + size, x0:x0 + size, :3].astype(np.float32) / scale
v = (np.clip(c * gain / 0.12, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
v[0, ::32] = [255, 0, 0]
v[::32, 0] = [255, 0, 0]
Image.fromarray(v).save(out)

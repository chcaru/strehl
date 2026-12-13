"""Reviewer of restore-bright: a look at a quad-grid window of decoded planes (orientation only, not a measurement).

  python -I peek.py <tag> <cy> <cx> <half> <out.png> [planes, comma separated | max]

Writes the window (quad px) of the per-pixel maximum over planes, or of the listed planes side by side, each scaled by
its own 99.5th percentile, gamma 1/2.2, enlarged 2 x by pixel repetition (orientation only).
"""
import pathlib
import sys

import numpy as np
from PIL import Image

tag, cy, cx, half, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
which = sys.argv[6] if len(sys.argv) > 6 else 'max'
d = pathlib.Path('C:/strehl-scratch/impl/review-restore/planes') / tag
files = sorted(d.glob('*.npy'))
win = lambda f: np.load(f, mmap_mode='r')[cy - half:cy + half, cx - half:cx + half].astype(np.float32)
if which == 'max':
    ims = [np.max([win(f) for f in files], 0)]
else:
    ims = [win(files[int(k)]) for k in which.split(',')]
tiles = []
for a in ims:
    v = np.clip(a / np.percentile(a, 99.5), 0, 1) ** (1 / 2.2)
    tiles.append(np.repeat(np.repeat((v * 255).astype(np.uint8), 2, 0), 2, 1))
    tiles.append(np.zeros((tiles[-1].shape[0], 4), np.uint8))
Image.fromarray(np.concatenate(tiles[:-1], 1)).save(out)

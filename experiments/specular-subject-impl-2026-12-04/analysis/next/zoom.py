"""Pixel-replicated zoom (nearest, integer factor) of one small region, runs side by side; display only.

usage: zoom.py <out.png> <x> <y> <w> <h> <factor> <gain> <run> [<run> ...]   (runs under $NEXT_ROOT/runs)
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
out, x, y, w, h, f = sys.argv[1], *map(int, sys.argv[2:7])
gain, runs = float(sys.argv[7]), sys.argv[8:]
tiles = []
for r in runs:
    a = tifffile.imread(f"{ROOT}/{r}/result.tiff", maxworkers=8)[y:y + h, x:x + w].astype(np.float64)
    c = (np.minimum(a * gain, 65535) / 256).astype(np.uint8)
    tiles += [c.repeat(f, 0).repeat(f, 1), np.full((h * f, 6, 3), 255, np.uint8)]
Image.fromarray(np.concatenate(tiles[:-1], axis=1)).save(out)
print("ok")

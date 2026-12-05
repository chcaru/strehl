"""Native crops of result.tiff (sRGB 16-bit) side by side, same display transform (8-bit truncation of the encoded values).

usage: crops.py <out-prefix> <run> <run> [...]
"""
import sys

import numpy as np
import tifffile
from PIL import Image

ROOT = "C:/strehl-scratch/perf/runs"
CROPS = {"tarsus": (8200, 1650, 450, 300), "setae": (6200, 1150, 450, 300), "claw": (800, 2450, 450, 300),
         "hindleg": (1700, 4650, 450, 300), "ground-edge": (300, 300, 450, 300)}
prefix, runs = sys.argv[1], sys.argv[2:]
imgs = [tifffile.imread(f"{ROOT}/{r}/result.tiff", maxworkers=8) for r in runs]
for name, (x, y, w, h) in CROPS.items():
    tiles = []
    for a in imgs:
        c = a[y:y + h, x:x + w]
        tiles += [(c >> 8).astype(np.uint8), np.full((h, 4, 3), 255, np.uint8)]
    Image.fromarray(np.concatenate(tiles[:-1], axis=1)).save(f"{prefix}-{name}.png")
# exact-black share and a 1/8 overview of the first
for r, a in zip(runs, imgs):
    print(r, "exactly black", round(float((a.max(axis=2) == 0).mean()) * 100, 1), "%")
Image.fromarray((imgs[0][::8, ::8] >> 8).astype(np.uint8)).save(f"{prefix}-overview.png")
print("ok")

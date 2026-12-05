"""Native crops of result.tiff (sRGB 16-bit), runs side by side, same display transform.

usage: crops.py <out-prefix> <crop set> <run> <run> [...]   (runs under $NEXT_ROOT/runs)
crop sets: scarab | wing. Each crop 400 x 300 px, no resampling; 8-bit by truncation of the encoded values.
Optional env CROPS_GAIN=k multiplies the encoded values (display only, clipped) to show dark detail.
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
SETS = {
    "scarab": {"tarsus": (8200, 1650), "setae": (6200, 1150), "claw": (800, 2450), "hindleg": (1700, 4650),
               "elytra": (4800, 2850), "tibia": (2500, 4550), "margin": (6600, 2500)},
    "wing": {"veins": (4600, 3000), "edge": (1500, 2500), "cells": (6800, 2000), "base": (8200, 4200)},
}
prefix, which, runs = sys.argv[1], sys.argv[2], sys.argv[3:]
gain = float(os.environ.get("CROPS_GAIN", "1"))
imgs = [tifffile.imread(f"{ROOT}/{r}/result.tiff", maxworkers=8) for r in runs]
W, H = 400, 300
for name, (x, y) in SETS[which].items():
    tiles = []
    for a in imgs:
        c = np.minimum(a[y:y + H, x:x + W].astype(np.float64) * gain, 65535) / 256
        tiles += [c.astype(np.uint8), np.full((H, 4, 3), 255, np.uint8)]
    Image.fromarray(np.concatenate(tiles[:-1], axis=1)).save(f"{prefix}-{name}.png")
print("ok", runs)

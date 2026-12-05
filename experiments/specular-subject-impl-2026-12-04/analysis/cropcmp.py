"""Side by side of saved master crops (crops.npz) between tags, same linear gain, sRGB.

usage: cropcmp.py <crop> <gain> <tag> <tag> [...]
"""
import sys

import numpy as np
from PIL import Image

G = "C:/strehl-scratch/ga-impl"
crop, gain, tags = sys.argv[1], float(sys.argv[2]), sys.argv[3:]


def srgb8(v):
    v = np.clip(v, 0, 1)
    s = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


tiles = []
for t in tags:
    a = np.load(f"{G}/out/{t}/crops.npz")[crop][150:450, 200:650]
    tiles += [srgb8(a * gain), np.full((a.shape[0], 6, 3), 255, np.uint8)]
out = f"{G}/view/crop-{crop}-g{gain:g}-" + "_".join(tags) + ".png"
Image.fromarray(np.concatenate(tiles[:-1], axis=1)).save(out)
print(out)

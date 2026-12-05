"""Overview (1/6) and native crops of a render's developed photograph (result.tiff, 16-bit sRGB), as written.

usage: photo.py <tag> [name=x,y,w,h ...]
"""
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image

G = "C:/strehl-scratch/ga-impl"
tag = sys.argv[1]
r = tifffile.memmap(f"{G}/out/{tag}/result.tiff")
H, W = r.shape[:2]
small = cv2.resize(np.asarray(r[:, :, :3]), (W // 6, H // 6), interpolation=cv2.INTER_AREA)
Image.fromarray((small >> 8).astype(np.uint8)).save(f"{G}/view/photo-{tag}.png")
crops = {"tarsus": (8000, 1500, 900, 600), "claw": (600, 2300, 900, 600), "setae": (6000, 1000, 900, 600),
         "elytra": (4600, 2700, 900, 600)}
for a in sys.argv[2:]:
    k, v = a.split("=")
    crops[k] = tuple(int(t) for t in v.split(","))
for k, (x, y, w, h) in crops.items():
    Image.fromarray((np.asarray(r[y:y + h, x:x + w, :3]) >> 8).astype(np.uint8)).save(f"{G}/view/photo-{tag}-{k}.png")
g = np.asarray(r[::8, ::8, :3])
print(f"{tag}: zero pixels {100 * (g == 0).all(axis=2).mean():.1f} %; 8-bit value 1..8 (near-black, not zero) {100 * (((g >> 8) > 0) & ((g >> 8) <= 8)).all(axis=2).mean():.2f} %")

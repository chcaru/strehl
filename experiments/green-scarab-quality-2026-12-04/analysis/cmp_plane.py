"""Compare masters that have different coverage scales, on a common grid of reference-plane pixels.

usage: cmp_plane.py <name> <plane_x> <plane_y> <w> <h> <gain> <zoom> <tag>...
tag "owner" = the owner's render (coverage 0.9815); other tags read bench/out/<tag>/master.tiff and its log.
Output grid: `zoom` output samples per plane px (2 = the master's own scale, near enough).
"""
import re
import sys
import cv2
import numpy as np
import tifffile
from PIL import Image
import tilelib as tl

name = sys.argv[1]
x, y, w, h = (float(a) for a in sys.argv[2:6])
gain, zoom = float(sys.argv[6]), float(sys.argv[7])
tags = sys.argv[8:]
CX, CY = 2376.0, 1584.0
tiles = []
for spec in tags:
    tag, _, off = spec.partition("@")
    ddx, ddy = (float(v) for v in off.split(",")) if off else (0.0, 0.0)
    if tag == "owner":
        path, cov = "C:/Users/chris/Pictures/Strehl/strehl-1796271674418-97020-0/master.tiff", 0.9815
    else:
        path = f"C:/strehl-scratch/gs-quality/bench/out/{tag}/master.tiff"
        log = open(f"C:/strehl-scratch/gs-quality/bench/out/{tag}/log.txt", encoding="utf-8", errors="replace").read()
        cov = float(re.search(r"field of view scaled to ([0-9.]+)", log).group(1))
    m = tifffile.memmap(path)
    # master px of plane px p: ((p - c) / cov + c) * 2
    mx0, my0 = ((x + ddx - CX) / cov + CX) * 2, ((y + ddy - CY) / cov + CY) * 2
    s = 2.0 / cov / zoom  # master px per output sample
    ow, oh = int(round(w * zoom)), int(round(h * zoom))
    x0, y0 = int(np.floor(mx0)) - 4, int(np.floor(my0)) - 4
    x1, y1 = int(np.ceil(mx0 + ow * s)) + 4, int(np.ceil(my0 + oh * s)) + 4
    src = np.asarray(m[max(y0, 0):y1, max(x0, 0):x1, :3]).astype(np.float32)
    M = np.array([[s, 0, mx0 - max(x0, 0)], [0, s, my0 - max(y0, 0)]], np.float32)
    out = cv2.warpAffine(src, M, (ow, oh), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    tiles.append(tl.lin_to_srgb8(out * gain))
    tiles.append(np.zeros((oh, 6, 3), np.uint8))
row = np.concatenate(tiles[:-1], axis=1)
out = f"C:/strehl-scratch/gs-quality/view/cmp-{name}-g{gain:g}-" + "_".join(t.split("@")[0] for t in tags) + ".png"
Image.fromarray(row).save(out)
print(out, row.shape)

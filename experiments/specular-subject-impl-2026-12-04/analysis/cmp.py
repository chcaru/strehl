"""Compare masters with different coverage on a common grid of reference-plane pixels, same display transform.

usage: cmp.py <name> <plane_x> <plane_y> <w> <h> <gain> <zoom> <tag>...
tag "owner" = the owner's render (coverage 0.9815); other tags read out/<tag>/master.tiff and its log.
"""
import re
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image

ROOT = "C:/strehl-scratch/ga-impl"
name = sys.argv[1]
x, y, w, h = (float(a) for a in sys.argv[2:6])
gain, zoom = float(sys.argv[6]), float(sys.argv[7])
tags = sys.argv[8:]
CX, CY = 2376.0, 1584.0


def srgb8(v):
    v = np.clip(v, 0, 1)
    s = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


def grab(tag, x, y, w, h, zoom):
    if tag == "owner":
        path, cov = "C:/Users/chris/Pictures/Strehl/strehl-1796271674418-97020-0/master.tiff", 0.9815
    else:
        path = f"{ROOT}/out/{tag}/master.tiff"
        log = open(f"{ROOT}/out/{tag}/log.txt", encoding="utf-8", errors="replace").read()
        cov = float(re.search(r"field of view scaled to ([0-9.]+)", log).group(1))
    m = tifffile.memmap(path)
    mx0, my0 = ((x - CX) / cov + CX) * 2, ((y - CY) / cov + CY) * 2
    s = 2.0 / cov / zoom
    ow, oh = int(round(w * zoom)), int(round(h * zoom))
    x0, y0 = int(np.floor(mx0)) - 4, int(np.floor(my0)) - 4
    x1, y1 = int(np.ceil(mx0 + ow * s)) + 4, int(np.ceil(my0 + oh * s)) + 4
    src = np.asarray(m[max(y0, 0):y1, max(x0, 0):x1, :3]).astype(np.float32)
    M = np.array([[s, 0, mx0 - max(x0, 0)], [0, s, my0 - max(y0, 0)]], np.float32)
    return cv2.warpAffine(src, M, (ow, oh), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


# Different maps place out-of-reference-focus content differently: find each tag's offset against the first
# (phase correlation on sqrt luminance of a window 64 plane px wider each side), then crop at it.
MARGIN = 64
anchor = grab(tags[0], x - MARGIN, y - MARGIN, w + 2 * MARGIN, h + 2 * MARGIN, 1.0)
def lum(a):
    return np.sqrt(np.clip(a.mean(axis=2), 0, None)).astype(np.float32)
offsets = {tags[0]: (0.0, 0.0)}
win = cv2.createHanningWindow((anchor.shape[1], anchor.shape[0]), cv2.CV_32F)
for tag in tags[1:]:
    other = grab(tag, x - MARGIN, y - MARGIN, w + 2 * MARGIN, h + 2 * MARGIN, 1.0)
    (dx, dy), resp = cv2.phaseCorrelate(lum(anchor), lum(other), win)
    offsets[tag] = (dx, dy)
    print(f"{tag}: offset against {tags[0]} {dx:+.2f},{dy:+.2f} plane px (response {resp:.2f})")
tiles = []
for tag in tags:
    ox_, oy_ = offsets[tag]
    out = grab(tag, x + ox_, y + oy_, w, h, zoom)
    tiles.append(srgb8(out * gain))
    tiles.append(np.full((int(round(h * zoom)), 6, 3), 255, np.uint8))
for tag in []:
    if tag == "owner":
        path, cov = "C:/Users/chris/Pictures/Strehl/strehl-1796271674418-97020-0/master.tiff", 0.9815
    else:
        path = f"{ROOT}/out/{tag}/master.tiff"
        log = open(f"{ROOT}/out/{tag}/log.txt", encoding="utf-8", errors="replace").read()
        cov = float(re.search(r"field of view scaled to ([0-9.]+)", log).group(1))
    m = tifffile.memmap(path)
    mx0, my0 = ((x - CX) / cov + CX) * 2, ((y - CY) / cov + CY) * 2
    s = 2.0 / cov / zoom
    ow, oh = int(round(w * zoom)), int(round(h * zoom))
    x0, y0 = int(np.floor(mx0)) - 4, int(np.floor(my0)) - 4
    x1, y1 = int(np.ceil(mx0 + ow * s)) + 4, int(np.ceil(my0 + oh * s)) + 4
    src = np.asarray(m[max(y0, 0):y1, max(x0, 0):x1, :3]).astype(np.float32)
    M = np.array([[s, 0, mx0 - max(x0, 0)], [0, s, my0 - max(y0, 0)]], np.float32)
    out = cv2.warpAffine(src, M, (ow, oh), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    tiles.append(srgb8(out * gain))
    tiles.append(np.full((oh, 6, 3), 255, np.uint8))
row = np.concatenate(tiles[:-1], axis=1)
out = f"{ROOT}/view/cmp-{name}-g{gain:g}-" + "_".join(tags) + ".png"
import os
os.makedirs(f"{ROOT}/view", exist_ok=True)
Image.fromarray(row).save(out)
print(out, row.shape)

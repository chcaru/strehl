"""GT1 prototype: ground removed by a key on the picture (not the outline), body placed, log shoulder, sRGB.

usage: gt1.py <tag> [target=0.12] [knee=0.30] [margin_stops=1.0] [radius=4]
Writes view/gt1-<tag>-overview.png (1/6 scale) and native crops; prints the measurements.
"""
import json
import re
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image

G = "C:/strehl-scratch/ga-impl"
tag = sys.argv[1]
target = float(sys.argv[2]) if len(sys.argv) > 2 else 0.12
knee = float(sys.argv[3]) if len(sys.argv) > 3 else 0.30
margin = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
radius = int(sys.argv[5]) if len(sys.argv) > 5 else 4
RUN = "D:/StrehlCaptures/stack-1795860804269-14989" if tag.startswith("wing") else "D:/StrehlCaptures/stack-1796268703331-23913"

m = tifffile.memmap(f"{G}/out/{tag}/master.tiff")
H, W = m.shape[:2]
# Work at half resolution for the statistics and the key; apply at full resolution in crops.
half = cv2.resize(np.asarray(m[:, :, :3], dtype=np.float32), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
lum = half @ np.array([0.2126, 0.7152, 0.0722], np.float32)

# Ground statistics without the outline: 32 px blocks (half scale), flat and dark, the largest
# connected region of them (as tone_subject::measure_ground does, simplified).
B = 32
hb, wb = lum.shape[0] // B, lum.shape[1] // B
blk = lum[: hb * B, : wb * B].reshape(hb, B, wb, B)
bmed = np.median(blk, axis=(1, 3))
bp90 = np.percentile(blk, 90, axis=(1, 3))
dark = bmed <= np.percentile(bmed, 30)
flat = (bp90 - bmed) <= 3 * np.median((bp90 - bmed)[dark])
cand = (dark & flat).astype(np.uint8)
n, lab = cv2.connectedComponents(cand, connectivity=4)
sizes = [(lab == k).sum() for k in range(1, n)]
ground_blocks = lab == (1 + int(np.argmax(sizes)))
gmask = np.kron(ground_blocks, np.ones((B, B), bool))
gmask = np.pad(gmask, ((0, lum.shape[0] - gmask.shape[0]), (0, lum.shape[1] - gmask.shape[1])))
ped = np.array([np.median(half[..., c][gmask]) for c in range(3)], np.float32)
print(f"ground: {ground_blocks.mean() * 100:.1f} % of blocks; pedestal per channel {ped}")

def key_light(rgb):
    """Placed-free light for the key: luma minus the pedestal, blurred sigma 1.5, then the max over a disc."""
    l = (rgb - ped) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    l = cv2.GaussianBlur(l, (0, 0), 1.5)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
    return cv2.dilate(l, k)

kl = key_light(half)
thr = float(np.percentile(kl[gmask], 99.9)) * 2 ** margin
print(f"key: max over r={radius} of blurred light; ground p99.9 {thr / 2 ** margin:.6f}; threshold {thr:.6f} (+{margin} stop)")

def membership(k):
    # 1 (ground) at or under thr, 0 at 2 thr and above, smoothstep in log2 between.
    t = np.clip(np.log2(np.maximum(k, 1e-12) / thr), 0, 1)
    s = t * t * (3 - 2 * t)
    return 1 - s

g = membership(kl)
subj = g < 0.5
print(f"matte: {100 * (g >= 1).mean():.1f} % exactly ground, {100 * ((g > 0) & (g < 1)).mean():.2f} % in the feather")

# Body: median luminance of the subject after setting aside highlights (> 8 x the 9x9-block p50 there).
sub = np.maximum(lum - ped @ np.array([0.2126, 0.7152, 0.0722], np.float32), 0)
body = float(np.median(sub[subj]))
print(f"body (subject median luminance, pedestal removed) {body:.5f}; target {target}; gain {target / body:.1f}")
gain = target / body

def tone(rgb, gm):
    v = np.maximum(rgb - ped, 0) * gain * (1 - gm)[..., None]
    mx = v.max(axis=2, keepdims=True)
    # log shoulder above knee on the max channel: c(m) = knee + (1-knee) * ln(1 + a (m-knee)) / ln(1 + a (top-knee))
    top = TOP
    a = 8.0 / max(top - knee, 1e-6)
    c = np.where(mx > knee, knee + (1 - knee) * np.log1p(a * (mx - knee)) / np.log1p(a * (top - knee)), mx)
    v = v * np.where(mx > 0, c / np.maximum(mx, 1e-12), 0)
    v = np.clip(v, 0, 1)
    s = np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)

TOP = float(np.percentile((np.maximum(half - ped, 0) * gain).max(axis=2)[subj], 99.99))
print(f"shoulder: knee {knee}, top (p99.99 of the subject's brightest channel, placed) {TOP:.2f} -> 1")
small = cv2.resize(half, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
gs = cv2.resize(g, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
Image.fromarray(tone(small, gs)).save(f"{G}/view/gt1-{tag}-overview.png")
ground_out = tone(half, g)[gmask]
print(f"ground samples in the output: {100 * (ground_out == 0).all(axis=1).mean():.2f} % exactly 0")

CROPS = {"tarsus": (8000, 1500, 900, 600), "hindleg": (1500, 4500, 900, 600), "claw": (600, 2300, 900, 600),
         "setae": (6000, 1000, 900, 600)} if not tag.startswith("wing") else {"edge": (3000, 1100, 900, 600), "cells": (5000, 3000, 900, 600)}
for name, (x, y, w, h) in CROPS.items():
    full = np.asarray(m[y - 16:y + h + 16, x - 16:x + w + 16, :3], dtype=np.float32)
    kf = key_light(full)  # full resolution: radius in full px is twice as tight; acceptable for the look
    gf = membership(kf)[16:-16, 16:-16]
    out = tone(full[16:-16, 16:-16], gf)
    Image.fromarray(out).save(f"{G}/view/gt1-{tag}-{name}.png")
print("crops:", ", ".join(CROPS))

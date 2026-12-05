"""Tone prototype at 1/6 scale: place the BODY, compress the glints above it, pin the ground to black with the subject outline.

usage: tone_proto.py <tag> [body=0.12] [knee=0.30]
Reads bench/out/<tag>/small.npy (master, BT.709 linear, base full scale near 1) and the capture's subject outline.
Left: the engine's own tone of the owner's render (result.tiff, same reduction). Right: the prototype.
"""
import json
import re
import sys
import cv2
import numpy as np
import tifffile
from PIL import Image
import tilelib as tl

tag = sys.argv[1]
BODY = float(sys.argv[2]) if len(sys.argv) > 2 else 0.12
KNEE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.30
m = np.load(f"C:/strehl-scratch/gs-quality/bench/out/{tag}/small.npy").astype(np.float32)
h, w = m.shape[:2]
log = open(f"C:/strehl-scratch/gs-quality/bench/out/{tag}/log.txt", encoding="utf-8", errors="replace").read()
cov = float(re.search(r"field of view scaled to ([0-9.]+)", log).group(1))
rings = json.load(open("D:/StrehlCaptures/stack-1796268703331-23913/manifest.json"))["plan"]["subject"]["rings"]
mask = np.zeros((h, w), np.uint8)
for ring in rings:
    p = np.array(ring, np.float64)
    # outline is in fractions of the reference frame; the master is that frame magnified by 1 / cov about its centre
    p = (p - 0.5) / cov + 0.5
    cv2.fillPoly(mask, [np.round(p * [w, h]).astype(np.int32)], 255)
inside = mask > 0
Y = 0.2126 * m[..., 0] + 0.7152 * m[..., 1] + 0.0722 * m[..., 2]
# ground pedestal: what the ground reads just outside the subject (veil), removed everywhere
ring_out = (cv2.dilate(mask, np.ones((41, 41), np.uint8)) > 0) & ~(cv2.dilate(mask, np.ones((9, 9), np.uint8)) > 0)
ped = np.median(m[ring_out], axis=0)
print("subject share", inside.mean().round(3), "ground pedestal RGB", ped.round(5), "body median Y", float(np.median(Y[inside])).__round__(5),
      "p99.9 Y", float(np.percentile(Y[inside], 99.9)).__round__(2), "max", float(Y.max()).__round__(1))
x = np.maximum(m - ped, 0)
Y = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
gain = BODY / np.median(Y[inside])
y = Y * gain
top = float(y.max())
# identity under the knee, logarithmic above it, the brightest sample lands on 1
s = 0.35
c = np.where(y <= KNEE, y, KNEE + (1 - KNEE) * np.log1p(np.maximum(y - KNEE, 0) / s) / np.log1p((top - KNEE) / s))
ratio = c / np.maximum(y, 1e-9)
out = x * gain * ratio[..., None]
# a glint keeps its hue while it has headroom, then moves toward white
over = np.clip((c - 0.7) / 0.3, 0, 1)[..., None]
out = out * (1 - 0.6 * over) + c[..., None] * 0.6 * over
matte = cv2.GaussianBlur((cv2.dilate(mask, np.ones((7, 7), np.uint8))).astype(np.float32) / 255.0, (0, 0), 4.0)
out = out * matte[..., None]
print("gain", round(float(gain), 2), "stops", round(float(np.log2(gain)), 2), "top before compression", round(top, 1))
right = tl.lin_to_srgb8(out)
r = tifffile.memmap("C:/Users/chris/Pictures/Strehl/strehl-1796271674418-97020-0/result.tiff")
left = np.asarray(r[::6, ::6, :3])
if left.dtype != np.uint8:
    left = (left.astype(np.float32) / (65535.0 if left.dtype == np.uint16 else 1.0) * 255).clip(0, 255).astype(np.uint8)
left = left[:h, :w]
gap = np.zeros((h, 8, 3), np.uint8)
Image.fromarray(np.concatenate([left, gap, right], axis=1)).save(f"C:/strehl-scratch/gs-quality/view/tone-proto-{tag}.jpg", quality=90)
Image.fromarray(right).save(f"C:/strehl-scratch/gs-quality/view/tone-proto-{tag}-only.jpg", quality=92)
print("saved", left.shape, right.shape)

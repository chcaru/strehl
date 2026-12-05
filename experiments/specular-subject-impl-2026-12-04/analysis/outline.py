"""Overlay the capture's subject outline (manifest plan.subject.rings, normalised active area) on a render's small view.

usage: outline.py <tag> [gain]
"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

G = "C:/strehl-scratch/ga-impl"
tag = sys.argv[1]
gain = float(sys.argv[2]) if len(sys.argv) > 2 else 24
RUN = "D:/StrehlCaptures/stack-1796268703331-23913" if not tag.startswith("wing") else "D:/StrehlCaptures/stack-1795860804269-14989"
m = json.load(open(f"{RUN}/manifest.json"))
rings = m["plan"]["subject"]["rings"]
print("rings", len(rings), "points", [len(r) for r in rings])
for k in ("source", "kind", "method", "auto"):
    if k in m["plan"]["subject"]:
        print(k, m["plan"]["subject"][k])
print("subject keys", list(m["plan"]["subject"].keys()))
sm = np.load(f"{G}/out/{tag}/small.npy")  # master[::6, ::6]
h, w = sm.shape[:2]
log = open(f"{G}/out/{tag}/log.txt", encoding="utf-8", errors="replace").read()
import re
cov = float(re.search(r"field of view scaled to ([0-9.]+)", log).group(1))
v = np.clip(sm * gain, 0, 1) ** (1 / 2.2)
img = Image.fromarray((v * 255).astype(np.uint8))
d = ImageDraw.Draw(img)
W, H = w * 6, h * 6  # master px
for ring in rings:
    # normalised active area -> master px, then the coverage zoom about the centre (output = (p - c)/cov + c)
    pts = []
    for x, y in ring:
        px, py = x * W, y * H
        px, py = (px - W / 2) / cov + W / 2, (py - H / 2) / cov + H / 2
        pts.append((px / 6, py / 6))
    d.line(pts + [pts[0]], fill=(255, 0, 255), width=2)
out = f"{G}/view/outline-{tag}.png"
img.save(out)
print(out, img.size)

"""isoshadow.py with the subject taken from the master, not from a level floor in one RAW.

The close-up's ground under the lamp reads about 19 e- a green photosite at 8 s, so a floor in one RAW
cannot separate the deepest subject tones from the ground. Here the subject is what the lane called it:
the master's green, smoothed over 9 px, at or over 3e-3 (the lane's specks.py ground test inverted),
taken per 16 x 16 master block (one 8 x 8 lattice block) and mapped to sensor blocks through the render's
coverage scale (sensor = c + (master - c) * COV). Levels are the RAW's own lattice-block means of member 1
of planes P, in electrons (GAIN), each block taken at the plane where its green is highest (its focus,
approximately; defocus conserves a block's flux to first order only). Percentiles 1, 5, 10, 50 per colour.

Usage: python isoshadow2.py RUN MASTER COV GAIN RN100 RN400 P [P ...]
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rawio_review as rio  # noqa: E402

run, master, cov, gain, rn1, rn4 = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
planes = [int(p) for p in sys.argv[7:]]
mm = tifffile.memmap(master)
H, W = mm.shape[:2]
G = np.array(mm[..., 1])
subj_px = ndimage.uniform_filter(G, 9) >= 3e-3
del G
bh, bw = H // 16, W // 16
subj_blk = subj_px[:bh * 16, :bw * 16].reshape(bh, 16, bw, 16).mean(axis=(1, 3)) > 0.99
print(f"master subject share (blocks wholly subject) {subj_blk.mean():.3f}")
# Sensor block for each master block centre.
cy, cx = H / 2.0, W / 2.0
yy, xx = np.meshgrid((np.arange(bh) + 0.5) * 16, (np.arange(bw) + 0.5) * 16, indexing="ij")
sy, sx = cy + (yy - cy) * cov, cx + (xx - cx) * cov
iy, ix = np.clip((sy // 16).astype(int), 0, bh - 1), np.clip((sx // 16).astype(int), 0, bw - 1)
idx = rio.frame_index(run)
best = {c: None for c in "RGB"}
for p in planes:
    name = [k for k, v in idx.items() if v["plane"] == p and v["member"] == 1 and v["tier"] == "base"][0]
    a, info = rio.read_straw(os.path.join(run, name + ".straw"))
    act, _ = rio.active(a, info)
    blk = float(np.mean(info["black"]))
    lat = {"R": act[0::2, 0::2], "G": act[0::2, 1::2], "B": act[1::2, 1::2]}
    m = {}
    for c, l in lat.items():
        h, w = (l.shape[0] // 8) * 8, (l.shape[1] // 8) * 8
        m[c] = ((l[:h, :w].astype(np.float32) - blk).reshape(h // 8, 8, w // 8, 8).mean(axis=(1, 3)) / gain)[iy, ix]
    if best["G"] is None:
        best = {c: m[c].copy() for c in "RGB"}
    else:
        take = m["G"] > best["G"]
        for c in "RGB":
            best[c][take] = m[c][take]
    print(f"plane {p} read")
for c in "RGB":
    v = best[c][subj_blk]
    line = []
    for q in (1, 5, 10, 50):
        S = max(np.percentile(v, q), 0.0)
        r = np.sqrt(S + rn1 ** 2) / np.sqrt(S + rn4 ** 2)
        line.append(f"p{q} {S:.0f} e- ({np.log2(r):.3f} stop)")
    print(f"{c} (subject blocks {v.size}): " + "; ".join(line))
g = best["G"][~subj_blk]
print(f"ground blocks: green median {np.median(g):.1f} e-")

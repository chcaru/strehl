"""Linearity and the clip point from a base frame and its highlight rung at the same plane.

Member 1 of the base group and of each rung group (same sensor position, seconds apart). Per colour,
8x8 blocks of the colour lattice; blocks whose base samples are all below a level L are binned by the
base block mean; in each bin the median of rung/base over the median ratio of mid-level bins. A linear
sensor reads 1.000 up to the clip. Then: the base samples' upper tail (counts near 15360 and 16383) and
the ratio for blocks whose maximum lies in 14848..15871 DN above black (between usable and container).

Usage: python linearity.py RUN PLANE
"""
import os
import sys

import numpy as np

import rawio

run, plane = sys.argv[1], int(sys.argv[2])
fi = rawio.frame_index(run)
fr = {(d["tier"], d["shutter_s"]): n for n, d in fi.items() if d["plane"] == plane and d["member"] == 1}
tmp = os.path.join(rawio.TMP, "lin-" + os.path.basename(run.rstrip("/\\")))
data = {}
for key, n in sorted(fr.items(), key=lambda kv: -kv[0][1]):
    p = rawio.restore(os.path.join(run, n + ".straw"), tmp)
    a, info = rawio.read_tiff(p)
    os.remove(p)
    act, _ = rawio.active(a, info)
    data[key] = act
keys = sorted(data, key=lambda k: -k[1])
base = keys[0]
print("frames:", {k: fr[k] for k in keys})
B = 8
for k in keys[1:]:
    nominal = k[1] / base[1]
    print(f"\nrung {k[1]} s against base {base[1]} s, nominal ratio {nominal:.4f}")
    for ci, (dy, dx) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        b = data[base][dy::2, dx::2].astype(np.float64) - 512
        r = data[k][dy::2, dx::2].astype(np.float64) - 512
        h, w = b.shape[0] // B * B, b.shape[1] // B * B
        bb = b[:h, :w].reshape(h // B, B, w // B, B)
        rb = r[:h, :w].reshape(h // B, B, w // B, B)
        bmean, bmax = bb.mean(axis=(1, 3)), bb.max(axis=(1, 3))
        rmean = rb.mean(axis=(1, 3))
        ok = rmean > 20 * 1.334 / np.sqrt(64)  # rung block well above its noise
        edges = [500, 1000, 2000, 4000, 8000, 12000, 14000, 14848, 15400, 15871, 16000]
        mid = ok & (bmax < 15871) & (bmean > 2000) & (bmean < 8000)
        ref = np.median(rmean[mid] / bmean[mid]) if mid.sum() > 50 else np.nan
        line = []
        for lo, hi in zip(edges[:-1], edges[1:]):
            sel = ok & (bmax >= lo) & (bmax < hi) & (bmax < 15871)
            if sel.sum() >= 30:
                line.append(f"{lo}-{hi}:{np.median(rmean[sel] / bmean[sel]) / ref:.4f}(n{sel.sum()})")
        pinned = ok & (bmax >= 15871)
        line.append(f"pinned:{np.median(rmean[pinned] / bmean[pinned]) / ref:.4f}(n{pinned.sum()})"
                    if pinned.sum() >= 30 else f"pinned n{pinned.sum()}")
        print(f"  {'R G1 G2 B'.split()[ci]}: measured/nominal {ref / nominal:.4f}; by block max of base: "
              + " ".join(line))
b = data[base].astype(np.int64)
print("\nbase upper tail (active):", {v: int((b == v).sum()) for v in (15359, 15360, 15361, 16382, 16383)},
      "share >= 15360:", float((b >= 15360).mean()), "in 15360..16382:", int(((b >= 15360) & (b < 16383)).sum()))

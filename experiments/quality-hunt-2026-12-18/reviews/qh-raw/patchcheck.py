"""Review of qh-raw entry 03: the pin counts at the violet patch, read again.

Member 1 of the base group and of every highlight group of the given planes; a W x W window of the
active area centred on (CX, CY) (the lane's centre). Per colour lattice: sites at the container maximum
(raw >= 16381, the engine's `CONTAINER_MAX_DN - 2`), the maximum raw value; and per 2 x 2 quad (one R, two
G, one B: the colours one assembled site sees, up to the members' offsets) the counts of quads with green
pinned and red and blue not (the violet case), all three pinned (white), and red or blue pinned with
green not.

Usage: python patchcheck.py RUN CX CY W PLANE [PLANE ...]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rawio_review as rio  # noqa: E402

run, cx, cy, W = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
planes = [int(p) for p in sys.argv[5:]]
idx = rio.frame_index(run)
PIN = 16381
print(f"{run}: window {W} px centred ({cx}, {cy}), active coordinates; pinned = raw >= {PIN}")
for p in planes:
    rows = sorted((v["ordinal"], v["shutter_s"], v["tier"], k) for k, v in idx.items()
                  if v["plane"] == p and v["member"] == 1)
    for o, sh, tier, name in rows:
        a, info = rio.read_straw(os.path.join(run, name + ".straw"))
        act, _ = rio.active(a, info)
        x0, y0 = (cx - W // 2) & ~1, (cy - W // 2) & ~1
        w = act[y0:y0 + W, x0:x0 + W].astype(np.int32)
        R, G1, G2, B = w[0::2, 0::2], w[0::2, 1::2], w[1::2, 0::2], w[1::2, 1::2]
        pr, pg1, pg2, pb = R >= PIN, G1 >= PIN, G2 >= PIN, B >= PIN
        pg = pg1 | pg2
        violet = int((pg & ~pr & ~pb).sum())
        white = int((pg & pr & pb).sum())
        other = int(((pr | pb) & ~pg).sum())
        print(f"  plane {p} {tier:9s} {sh:.4f} s: pinned R {int(pr.sum()):4d} G1 {int(pg1.sum()):4d} "
              f"G2 {int(pg2.sum()):4d} B {int(pb.sum()):4d}; max raw R {R.max()} G {max(G1.max(), G2.max())} "
              f"B {B.max()}; quads: green alone pinned {violet}, all three {white}, R or B without G {other}")

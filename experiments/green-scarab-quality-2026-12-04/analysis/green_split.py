"""Do the two green photosite types disagree on directional light? (G1 - G2) / (G1 + G2) by brightness class.

usage: green_split.py <tile> [plane ...]
Member 1 of the base group, raw CFA (RGGB). Quads are classed by local smoothness so that scene detail does not count:
only quads whose 5x5 quad neighbourhood has a low relative gradient are used.
"""
import sys
import numpy as np
from scipy import ndimage as ndi
import tilelib as tl

name = sys.argv[1]
planes = [int(a) for a in sys.argv[2:]] or list(range(0, 182, 20))
cube = tl.cube(name, "base")
for k in planes:
    c = np.asarray(cube[k]).astype(np.float32) - tl.BLACK
    g1, g2 = c[0::2, 1::2], c[1::2, 0::2]
    s = g1 + g2
    d = (g1 - g2) / np.maximum(s, 1.0)
    m = ndi.uniform_filter(s, 9)
    sd = np.sqrt(np.maximum(ndi.uniform_filter(s * s, 9) - m * m, 0))
    smooth = sd < 0.08 * m
    unp = (g1 < 0.8 * tl.PIN) & (g2 < 0.8 * tl.PIN)
    out = [f"plane {k:3d}"]
    for lo, hi in ((100, 400), (400, 1500), (1500, 6000), (6000, 24000)):
        sel = smooth & unp & (s >= lo) & (s < hi)
        if sel.sum() > 500:
            # local imbalance: mean of d over 16x16 quad blocks, then its spread over blocks (noise averages out, imbalance does not)
            num = ndi.uniform_filter(np.where(sel, d, 0.0), 16)
            den = ndi.uniform_filter(sel.astype(np.float32), 16)
            ok = den > 0.5
            blk = (num / np.maximum(den, 1e-6))[ok][::97]
            out.append(f"sum {lo}-{hi}: n {int(sel.sum())} median {np.median(d[sel]) * 100:+.2f}% block p5/p95 {np.percentile(blk, 5) * 100:+.2f}/{np.percentile(blk, 95) * 100:+.2f}%")
        else:
            out.append(f"sum {lo}-{hi}: n {int(sel.sum())}")
    print(" | ".join(out))

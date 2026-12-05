"""GS instruments on saved master crops (crops.npz, linear, same pixels for every tag of one stack).

usage: gsmeas.py <tag> [<tag> ...]
- elytra: green p99 and share of samples > 1.0 (glint concentration; plan GS0 row 3)
- haze: median green of the darkest 10 % of 32x32 blocks in the tarsus and hind-leg crops (dark ground near legs)
- flat noise: robust sd of the green Laplacian over the flattest 10 % of 16x16 blocks in the same crops
- detail: mean |Laplacian| of green over the brightest-structure blocks of the elytra crop, below the glint cap
"""
import sys

import numpy as np
from scipy import ndimage


def blocks(a, b):
    h, w = a.shape[0] // b * b, a.shape[1] // b * b
    return a[:h, :w].reshape(h // b, b, w // b, b).swapaxes(1, 2).reshape(-1, b, b)


for tag in sys.argv[1:]:
    d = np.load(f"C:/strehl-scratch/ga-impl/out/{tag}/crops.npz")
    out = [tag]
    if "elytra" in d.files:
        g = d["elytra"][..., 1]
        out.append(f"elytra p99 {np.percentile(g, 99):.3f} >1 {100 * (g > 1).mean():.2f} %")
        lap = ndimage.laplace(np.minimum(g, 0.5))
        bl = blocks(np.abs(lap), 16).mean(axis=(1, 2))
        out.append(f"elytra detail (top-quartile block |lap|, capped 0.5) {np.mean(np.sort(bl)[-len(bl) // 4:]):.4f}")
    hz, nz = [], []
    for k in ("tarsus", "hindleg", "edge", "cells"):
        if k not in d.files:
            continue
        g = d[k][..., 1]
        bm = np.median(blocks(g, 32), axis=(1, 2))
        hz.append(f"{k} {np.median(np.sort(bm)[: max(1, len(bm) // 10)]):.6f}")
        lap = ndimage.laplace(g)
        bb = blocks(g, 16)
        flat = np.argsort(bb.std(axis=(1, 2)))[: max(1, len(bb) // 10)]
        lb = blocks(lap, 16)[flat]
        nz.append(f"{k} {1.4826 * np.median(np.abs(lb - np.median(lb))):.6f}")
    out.append("haze " + ", ".join(hz))
    out.append("flat noise " + ", ".join(nz))
    print(" | ".join(out))

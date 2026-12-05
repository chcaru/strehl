"""GS instruments (as ../gsmeas.py) read straight from each run's linear master.

usage: gsmeas.py <run> [<run> ...]   (runs under $NEXT_ROOT/runs)
- elytra: green p99 and share of samples > 1.0 (glint concentration; plan GS0 row 3); detail: mean of the
  top quartile of 16 px block |Laplacian| of green capped at 0.5
- haze: median green of the darkest 10 % of 32 px blocks in the tarsus and hind-leg crops
- flat noise: robust sd of the green Laplacian over the flattest 10 % of 16 px blocks in the same crops
Crops (x, y, w, h) as analysis/bench.py: elytra (4600, 2700, 900, 600), tarsus (8000, 1700, 900, 600),
hindleg (1700, 4700, 900, 600).
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
CROPS = {"elytra": (4600, 2700, 900, 600), "tarsus": (8000, 1700, 900, 600), "hindleg": (1700, 4700, 900, 600)}


def blocks(a, b):
    h, w = a.shape[0] // b * b, a.shape[1] // b * b
    return a[:h, :w].reshape(h // b, b, w // b, b).swapaxes(1, 2).reshape(-1, b, b)


for run in sys.argv[1:]:
    m = tifffile.memmap(f"{ROOT}/{run}/master.tiff")
    d = {k: np.asarray(m[y:y + h, x:x + w, 1]).astype(np.float64) for k, (x, y, w, h) in CROPS.items()}
    g = d["elytra"]
    out = [run, f"elytra p99 {np.percentile(g, 99):.3f} >1 {100 * (g > 1).mean():.2f} %"]
    lap = ndimage.laplace(np.minimum(g, 0.5))
    bl = blocks(np.abs(lap), 16).mean(axis=(1, 2))
    out.append(f"detail {np.mean(np.sort(bl)[-len(bl) // 4:]):.4f}")
    hz, nz = [], []
    for k in ("tarsus", "hindleg"):
        g = d[k]
        bm = np.median(blocks(g, 32), axis=(1, 2))
        hz.append(f"{k} {np.median(np.sort(bm)[: max(1, len(bm) // 10)]):.6f}")
        lp = ndimage.laplace(g)
        bb = blocks(g, 16)
        flat = np.argsort(bb.std(axis=(1, 2)))[: max(1, len(bb) // 10)]
        lb = blocks(lp, 16)[flat]
        nz.append(f"{k} {1.4826 * np.median(np.abs(lb - np.median(lb))):.6f}")
    out.append("haze " + ", ".join(hz))
    out.append("flat noise " + ", ".join(nz))
    print(" | ".join(out))

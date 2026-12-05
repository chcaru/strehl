"""GR1 gates on linear masters: annulus outside glints, glint cores, ringing, change elsewhere.

usage: grgate.py <unrestored run> <run> [<run> ...]   (runs under $NEXT_ROOT/runs)
Glint cores: green of the unrestored master at or over CORE x its local body level (median of 32 px
blocks, largest of the 3 x 3 neighbourhood), and over a floor. Annulus: 3 to 8 px outside the cores.
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
CORE = 16.0
base_run, runs = sys.argv[1], sys.argv[2:]


def green(run):
    a = tifffile.imread(f"{ROOT}/{run}/master.tiff", maxworkers=8)
    return a[..., 1].astype(np.float64) if a.ndim == 3 else a.astype(np.float64)


g0 = green(base_run)
h, w = g0.shape
B = 32
bh, bw = h // B, w // B
med = np.median(g0[:bh * B, :bw * B].reshape(bh, B, bw, B).transpose(0, 2, 1, 3).reshape(bh, bw, -1), axis=2)
med = ndimage.maximum_filter(med, size=3, mode="nearest")
body = np.kron(med, np.ones((B, B)))
body = np.pad(body, ((0, h - body.shape[0]), (0, w - body.shape[1])), mode="edge")
floor = np.percentile(g0, 50)
core = (g0 >= CORE * np.maximum(body, floor)) & (g0 > 4 * floor)
d3 = ndimage.binary_dilation(core, iterations=3)
d8 = ndimage.binary_dilation(core, iterations=8)
ann = d8 & ~d3
rest = ~ndimage.binary_dilation(core, iterations=40)
print(f"base {base_run}: {w}x{h}, cores {core.mean() * 100:.4f} % of the frame, annulus {ann.mean() * 100:.3f} %")
print(f"  base annulus mean {g0[ann].mean():.6g}, core mean {g0[core].mean():.6g}")
# Detail: band-pass (DoG sigma 0.7 - 2 px) energy over the subject far from glints (subject: over
# twice the frame's median), as a ratio to the unrestored image's.
subj = rest & (g0 > 2 * floor)


def band(g):
    return ndimage.gaussian_filter(g, 0.7) - ndimage.gaussian_filter(g, 2.0)


e0 = np.mean(band(g0)[subj] ** 2)
print(f"  detail region {subj.mean() * 100:.1f} % of the frame")
for r in runs:
    g = green(r)
    print(f"{r}: detail (band energy far from glints) / unrestored {np.mean(band(g)[subj] ** 2) / e0:.4f}")
    ratio_ann = g[ann].mean() / g0[ann].mean()
    dark = float((g[ann] < 0.5 * g0[ann]).mean())
    core_change = float(np.median(np.abs(g[core] - g0[core]) / np.maximum(g0[core], 1e-12)))
    far = np.abs(g[rest] - g0[rest])
    print(f"{r}: annulus mean / base {ratio_ann:.4f}; annulus samples under half the base {dark * 100:.2f} %; "
          f"core median |change| {core_change * 100:.3f} %; far from glints mean |change| {far.mean():.4g} "
          f"(base mean {g0[rest].mean():.4g})")

"""GH2's premise: is there a noise ring around glints where highlight fusion replaced whole windows?

usage: ring.py <fusion-off run> <fusion-on run>   (runs under $NEXT_ROOT/runs; linear masters)
Cores: the fusion-off master's pinned plateaus (green at or over 0.9 of its 99.999th percentile).
Rings: 2 to 6 px outside the cores, and 12 to 20 px as the control. Noise proxy: median absolute
deviation of green minus its Gaussian blur (sigma 1 px), over the ring, divided by the square root
of the ring's median level (shot noise), per arm.
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
off_run, on_run = sys.argv[1:3]


def green(run):
    a = tifffile.imread(f"{ROOT}/{run}/master.tiff", maxworkers=8)
    return a[..., 1].astype(np.float64)


g_off, g_on = green(off_run), green(on_run)
top = np.percentile(g_off, 99.999)
core = g_off >= 0.9 * top
d = [ndimage.binary_dilation(core, iterations=k) for k in (2, 6, 12, 20)]
rings = {"2-6 px": d[1] & ~d[0], "12-20 px (control)": d[3] & ~d[2]}
print(f"cores: {core.mean() * 100:.4f} % of the frame at or over {0.9 * top:.5g} (fusion-off p99.999 {top:.5g})")
for name, g in (("fusion off", g_off), ("fusion on", g_on)):
    hp = g - ndimage.gaussian_filter(g, 1.0)
    for rn, m in rings.items():
        v = hp[m]
        mad = 1.4826 * np.median(np.abs(v - np.median(v)))
        level = np.median(g[m])
        print(f"{name:10s} ring {rn:18s}: level {level:.5g}, noise (MAD of high-pass) {mad:.5g}, "
              f"over sqrt(level) {mad / np.sqrt(max(level, 1e-12)):.4f}")

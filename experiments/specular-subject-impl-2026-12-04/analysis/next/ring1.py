"""GH2's premise on one plane: the noise fusion adds where it replaced samples that were not pinned.

usage: ring1.py <fusion-on run> <fusion-off run>   (one-plane renders, linear masters, $NEXT_ROOT/runs)
Replaced: green differs between the arms. Pinned: the off arm's green at or over 0.9 of its maximum
(the clipped plateau), grown 1 px. Ring: replaced and not pinned. The on-minus-off difference there is
the fused sample's noise plus the base sample's (texture cancels: one plane, same placement); the base
arm's own high-pass (sigma 1 px) in the same pixels bounds its noise from above (it holds texture too).
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
on_run, off_run = sys.argv[1:3]
g_on = tifffile.imread(f"{ROOT}/{on_run}/master.tiff", maxworkers=8)[..., 1].astype(np.float64)
g_off = tifffile.imread(f"{ROOT}/{off_run}/master.tiff", maxworkers=8)[..., 1].astype(np.float64)
sel = (g_off > 1e-4) & (g_off < 0.5)
scale = np.median(g_on[sel] / g_off[sel])
print(f"on/off global scale {scale:.6f} (median over 1e-4..0.5)")
g_on = g_on / scale
diff = g_on - g_off
replaced = (np.abs(diff) > 1e-5) & (np.abs(diff) > 0.005 * np.maximum(g_off, 1e-4))
pinned = ndimage.binary_dilation(g_off >= 0.9 * g_off.max(), iterations=1)
near = ndimage.binary_dilation(g_off >= 0.9 * g_off.max(), iterations=8)
ring = near & ~pinned
far = replaced & ~ndimage.binary_dilation(near, iterations=8)
hp_off = g_off - ndimage.gaussian_filter(g_off, 1.0)
hp_diff = diff - ndimage.gaussian_filter(diff, 1.0)


def mad(v):
    return 1.4826 * np.median(np.abs(v - np.median(v)))


print(f"replaced {replaced.sum()} px, pinned plateau {pinned.sum()} px, ring (replaced, not pinned) {ring.sum()} px")
for name, m in (("ring", ring), ("pinned", replaced & pinned), ("far", far)):
    lvl = np.median(g_off[m])
    print(f"{name:7s}: off level median {lvl:.5g}; on-off: median {np.median(diff[m]):+.4g}, "
          f"MAD {mad(diff[m]):.4g}, high-pass MAD {mad(hp_diff[m]):.4g}; off high-pass MAD {mad(hp_off[m]):.4g}; "
          f"ratio (diff hp / off hp) {mad(hp_diff[m]) / max(mad(hp_off[m]), 1e-12):.2f}")

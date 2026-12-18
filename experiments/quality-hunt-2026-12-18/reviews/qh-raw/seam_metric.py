"""The planted level steps of seam.py in display terms: CIE L* of the T1 display (sRGB-coded, D65) inside
the plane's share (hard weight over 0.8) against the unplanted crop, beside the crop's own fine texture
there (the standard deviation of L* after a Gaussian of 3 px is taken out). A step well under the local
texture is masked; a step under about 0.5 L* is under what an eye finds even on flat tone.

Usage: python seam_metric.py RUNDIR K OX OY
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage

sys.path.insert(0, "C:/strehl-scratch/impl/qh-atlas/scripts")
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import crop as atl  # noqa: E402
import seam_lib  # noqa: E402

run, K, ox, oy = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
S = 400


def lstar(rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    Y = lin @ np.array([0.2126, 0.7152, 0.0722])
    return np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)


kind, a = atl.read_region(run + "/master.tiff", ox, oy, S, S)
d, v = seam_lib.depth_px(run, ox, oy, S)
w = seam_lib.hard(d, v, K)
L0 = lstar(atl.show(kind, a, "T1"))
inside = w > 0.8
tex = float(np.std((L0 - ndimage.gaussian_filter(L0, 3))[inside]))
print(f"{run} plane index {K} window ({ox}, {oy}) {S} px: share {inside.mean():.2f}, L* inside median "
      f"{np.median(L0[inside]):.1f}, fine texture sd {tex:.2f} L*")
for s in (-0.01, -0.02, -0.05, -0.11):
    L1 = lstar(atl.show(kind, a * (1 + s * w)[..., None], "T1"))
    dl = float(np.median((L1 - L0)[inside]))
    print(f"  step {100 * s:+.0f} %: median dL* inside {dl:+.2f}, against texture sd {abs(dl) / tex:.2f}")

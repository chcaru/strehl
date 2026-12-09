"""Where an arm's dark ring pixels differ from the reference arm's (gather lane, fix round 2 of 2026-12-09).

  python holediff.py <subject> <ref arm> <arm>

Same definitions as arms.py (glint = ref green >= 0.5 x its 99.99th percentile; ring 1-3 px; dark = green
<= 0.25 x the ref's 9 x 9 median). Counts dark pixels in both / only the arm / only the ref, and for the
arm-only ones: their distance to the nearest glint pixel, the glint's peak over the ref's local median
(9 x 9 median at the dark pixel), and how much darker the arm is than the ref there (arm / ref).
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage

O = pathlib.Path('C:/strehl-scratch/sw/fix2-gather/out')
subj, ref, arm = sys.argv[1:4]
r = np.asarray(tifffile.memmap(O / f'{subj}-{ref}' / 'master.tiff')[:, :, 1], np.float32)
a = np.asarray(tifffile.memmap(O / f'{subj}-{arm}' / 'master.tiff')[:, :, 1], np.float32)
glint = r >= 0.5 * np.quantile(r, 0.9999)
ring = ndimage.binary_dilation(glint, iterations=3) & ~glint
med = ndimage.median_filter(r, size=9)
dr = ring & (r <= 0.25 * med)
da = ring & (a <= 0.25 * med)
print(f'{subj} {arm} vs {ref}: dark both {int((dr & da).sum())}, {arm} only {int((da & ~dr).sum())}, '
      f'{ref} only {int((dr & ~da).sum())}')
only = da & ~dr
dist, (iy, ix) = ndimage.distance_transform_edt(~glint, return_indices=True)
ys, xs = np.nonzero(only)
d = dist[ys, xs]
peak = ndimage.maximum_filter(r, size=7)[ys, xs] / np.maximum(med[ys, xs], 1e-12)
ratio = a[ys, xs] / np.maximum(r[ys, xs], 1e-12)
for lo, hi in ((0, 1.5), (1.5, 2.5), (2.5, 4)):
    m = (d >= lo) & (d < hi)
    print(f'  distance {lo}-{hi} px: {int(m.sum())}')
print('  local peak / median (7 x 7 max of ref over the 9 x 9 median): quartiles',
      np.round(np.percentile(peak, [25, 50, 75]), 1))
print('  arm / ref at those pixels: quartiles', np.round(np.percentile(ratio, [25, 50, 75]), 3))
print('  ref value / 9x9 median there: quartiles', np.round(np.percentile(r[ys, xs] / np.maximum(med[ys, xs], 1e-12), [25, 50, 75]), 3))

"""Dark ring pixels beside glints by depth (gather lane, fix round 2 of 2026-12-09).

  python ringdepth.py <subject> <ref arm> <arm> [<arm> ...]

arms.py's count (green <= 0.25 x the ref arm's 9 x 9 median, 1-3 px around glints >= 0.5 x the ref's
99.99th percentile) is a threshold count, so any sharper rendering moves pixels sitting just above 0.25
across it. This splits it by depth: <= 0.25, <= 0.15, <= 0.10, <= 0.05 of the local median and exactly
zero (a notch to black), plus the ring's summed deficit below 0.25 x median (sum of max(0, 0.25 med - g)
/ med: how much darkness, not how many pixels).
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage

O = pathlib.Path('C:/strehl-scratch/sw/fix2-gather/out')
subj, ref, arms = sys.argv[1], sys.argv[2], sys.argv[2:]
r = np.asarray(tifffile.memmap(O / f'{subj}-{ref}' / 'master.tiff')[:, :, 1], np.float32)
glint = r >= 0.5 * np.quantile(r, 0.9999)
ring = ndimage.binary_dilation(glint, iterations=3) & ~glint
med = ndimage.median_filter(r, size=9)[ring]
med = np.maximum(med, 1e-12)
print(f'{subj}: ring px {int(ring.sum())}; dark ring px by depth (fraction of the ref 9 x 9 median)')
print('  arm            <=0.25  <=0.15  <=0.10  <=0.05    zero   deficit')
for a in arms:
    g = r[ring] if a == ref else np.asarray(tifffile.memmap(O / f'{subj}-{a}' / 'master.tiff')[:, :, 1], np.float32)[ring]
    q = g / med
    print(f'  {a:12s} ' + ' '.join(f'{int((q <= t).sum()):7d}' for t in (0.25, 0.15, 0.10, 0.05))
          + f' {int((g == 0).sum()):7d} {np.maximum(0, 0.25 - q).sum():9.2f}')

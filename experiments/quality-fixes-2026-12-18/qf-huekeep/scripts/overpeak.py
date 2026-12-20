"""Lane qf-huekeep: decoded codes over the peak's PQ code, and black pixels lost or gained, off/on.

usage: python overpeak.py <off.avif> <on.avif> [peak nits]
"""
import sys

import numpy as np
from scipy import ndimage

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from decode import codes_of  # noqa: E402
from hk import pq  # noqa: E402

off, on = codes_of(sys.argv[1]), codes_of(sys.argv[2])
peak = float(sys.argv[3]) if len(sys.argv) > 3 else 1000.0
pc = pq(np.array([peak]))[0] * 1023
for lab, c in (('off', off), ('on', on)):
    over = (c > np.ceil(pc)).any(2)
    print(f'{lab}: pixels with a code over the peak code {pc:.1f} (ceil {np.ceil(pc):.0f}): {over.sum()}, '
          f'largest {c.max()}')
bo, bn = (off == 0).all(2), (on == 0).all(2)
lit = ~bo
d = ndimage.distance_transform_edt(bo)
lost = bo & ~bn
print(f'black off not black on: {lost.sum()} (largest code {on[lost].max() if lost.any() else 0}, '
      f'distance from lit p50/max {np.median(d[lost]) if lost.any() else 0:.1f}/{d[lost].max() if lost.any() else 0:.1f} px); '
      f'black on not black off: {(bn & ~bo).sum()}')

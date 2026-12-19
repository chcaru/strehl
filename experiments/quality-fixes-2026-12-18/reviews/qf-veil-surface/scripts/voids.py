"""Review qf-review-veil-surface: void count. A void pixel: the composite at level 1 falls under half of today's
there while today's is above the frame's 20th percentile (not ground): the hull would clamp a negative to black.
Components 8-connected. python -I voids.py <label> <npz> ..."""
import sys
import numpy as np
from scipy.ndimage import label
for lab, p in zip(sys.argv[1::2], sys.argv[2::2]):
    z = np.load(p); T = z['today1'].astype(np.float64); C = T + z['diff1'].astype(np.float64)
    v = (C < 0.5 * T) & (T > np.nanpercentile(T, 20))
    neg = (C <= 0) & (T > np.nanpercentile(T, 20))
    print('%-10s void px (under half of today) %6d in %4d components; composite <= 0: %6d px in %4d components'
          % (lab, v.sum(), label(v, np.ones((3, 3)))[1], neg.sum(), label(neg, np.ones((3, 3)))[1]))

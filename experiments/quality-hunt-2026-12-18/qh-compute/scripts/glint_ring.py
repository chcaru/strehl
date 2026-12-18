"""Lane qh-compute: the ring beside glints (restoration.md R3 reading 2, as restore-gear round 3 ran it).

    python -I glint_ring.py <unrestored> <y,x,size> <name=master> ...

Glint cores: green at least 16 x the local body (the median of green in a 31 px window). Annulus: samples
3 to 8 px outside the cores (distance transform). Reading: the share of annulus samples whose restored
green is under half the unrestored, and the median ratio restored / unrestored on the annulus.
"""
import sys

import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt, median_filter

off_p = sys.argv[1]
y, x, s = [int(v) for v in sys.argv[2].split(',')]
arms = [a.split('=', 1) for a in sys.argv[3:]]
off = np.asarray(tifffile.memmap(off_p)[y:y + s, x:x + s, 1], dtype=np.float64)
body = median_filter(off, size=31, mode='reflect')
core = off >= 16 * body
d = distance_transform_edt(~core)
ann = (d >= 3) & (d <= 8)
print('region', (y, x, s), 'glint core samples', int(core.sum()), 'annulus', int(ann.sum()))
for name, p in arms:
    r = np.asarray(tifffile.memmap(p)[y:y + s, x:x + s, 1], dtype=np.float64)
    ratio = r[ann] / np.maximum(off[ann], 1e-9)
    print('%-8s darkened below half: %.2f %%   median ratio %.3f   10th percentile %.3f' % (
        name, 100 * np.mean(ratio < 0.5), np.median(ratio), np.percentile(ratio, 10)))

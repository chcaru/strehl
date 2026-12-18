"""Review of qh-shadow, test 3: the eye's edge over the bright pronotum, profiled with a baseline far from the edge.

    python -I veil_profile.py <master> <x0> <x1> <y0> <y1> <out.json> [label]

Per row y0..y1 of a master, luminance smoothed 5 px along the row; the edge is the column of the largest rise
(dark eye on the left, bright pronotum on the right) in x0..x1; profile v(d) for d = -150..+20 px from the edge.
The baseline is the eye's own level 100-150 px into it (the lane's 40-60 px window would sit inside a veil that is
wider than 40 px). Readings: the median profile over rows (relative to each row's baseline), and the excess
v(d)/baseline - 1 at d = -8, -16, -24, -32, -48, -64, -80. A veil from the defocused pronotum decays smoothly from the
edge over its blur radius; the eye's own texture has no trend towards the edge.
"""
import json
import sys

import numpy as np
import tifffile
from scipy.ndimage import uniform_filter1d

mp, x0, x1, y0, y1, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), \
    sys.argv[6]
lab = sys.argv[7] if len(sys.argv) > 7 else mp
m = tifffile.memmap(mp)
Y = np.array([0.2126, 0.7152, 0.0722])
D = np.arange(-150, 21)
prof, edges = [], []
for y in range(y0, y1):
    row = np.asarray(m[y, x0 - 160:x1 + 30, :3], np.float64) @ Y
    s = uniform_filter1d(row, 5)
    g = s[8:] - s[:-8]
    lo, hi = 160, 160 + (x1 - x0)
    e = lo + int(np.argmax(g[lo:hi])) + 4
    base = row[e - 150:e - 100].mean()
    if base <= 0:
        continue
    prof.append(row[e + D] / base)
    edges.append(x0 - 160 + e)
prof = np.array(prof)
med = np.median(prof, 0)
q = {int(d): round(float(med[D == d][0] - 1), 3) for d in (-80, -64, -48, -32, -24, -16, -8, -4, 0, 8)}
res = dict(master=lab, rows=[y0, y1], edge_x_median=float(np.median(edges)), edge_x_p10_p90=np.percentile(edges, [10, 90]).tolist(),
           excess_over_baseline=q, profile_d=D.tolist(), profile_median=np.round(med, 4).tolist())
print(lab, 'edge x', res['edge_x_median'], 'excess', q, flush=True)
json.dump(res, open(outp, 'w'), indent=1)

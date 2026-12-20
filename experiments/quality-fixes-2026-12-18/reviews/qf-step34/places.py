"""Review of qf-step34: where a step-34 loss should show, chosen by rule from step 17's own data before
looking at any arm: 192 px squares (12 x 12 cells) holding the most cells that are at once fine (B0 power in
the top 20 % of glint-free subject cells), steep (depth gradient in the top 25 %) and midway (the step-17 map
puts them 0.75 plane or more from a step-34 plane). Non-overlapping, best five.

    python -I places.py <out.txt>
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

RUNS = 'C:/strehl-scratch/impl/qf-step34/runs'
z = np.load('C:/strehl-scratch/impl/qf-review-step34/cells/s17-giv.npz')
P, L, PK = z['P'], z['L'], z['PK']
d17 = tifffile.imread(RUNS + '/s17-def/result.depth.tif').astype(np.float64)
v, c = np.unique(d17[0][d17[1] > 0], return_counts=True)
fill = v[np.argmax(c)]
depth = d17[0]
meas = (d17[1] > 0) & (depth != fill) & (depth > 0.5) & (depth < 62.5)
grad = np.load('C:/strehl-scratch/impl/qf-review-step34/grad.npy')
subj = (L > 4 * np.percentile(L, 10)) & ~ndi.binary_dilation(PK > 0.8, iterations=1)
fine = subj & meas & (P[0] > np.percentile(P[0][subj], 80))
steep = meas & (grad >= np.nanpercentile(grad[meas & subj], 75))
mid = meas & (np.abs(depth - 2 * np.round(depth / 2)) >= 0.75)
hit = (fine & steep & mid).astype(float)
S = 12
score = ndi.uniform_filter(hit, S, mode='constant') * S * S
taken = np.zeros_like(hit, bool)
out = []
for n in range(5):
    s = np.where(taken, -1, score)
    cy, cx = np.unravel_index(np.argmax(s), s.shape)
    y0, x0 = max(0, cy - S // 2), max(0, cx - S // 2)
    sl = (slice(y0, y0 + S), slice(x0, x0 + S))
    out.append('place %d: origin x %d y %d (192 px); cells fine+steep+midway %d of 144; median depth %.1f; '
               'median gradient %.2f plane/cell' % (n + 1, x0 * 16, y0 * 16, int(hit[sl].sum()),
                                                    np.median(depth[sl][meas[sl]]), np.nanmedian(grad[sl][meas[sl]])))
    taken[max(0, y0 - S):y0 + 2 * S, max(0, x0 - S):x0 + 2 * S] = True
open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print('\n'.join(out))

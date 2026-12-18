"""Lane qh-shadow, test 3 first look: where does a nearer edge (hair, scale, antenna, leg) stand in front of a deeper
surface of the subject in the close-up?

    python look3.py <look1-maps.npy> <out dir>

From look1's maps (cell luminance, the depth map's focus index and contrast, the subject mask; cells of 16 master
px): a depth step is a confident subject cell whose 5 x 5 neighbourhood holds confident subject cells both 8 or more
planes nearer (higher frame index: larger lens units focus nearer) and 8 or more planes deeper. Reports the step
cells' count and the 400 px windows with the most of them, and writes an orientation overview.
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

import shadow as S

Lm, foc, con, subj, dark = np.load(sys.argv[1])
out = sys.argv[2]
subj = subj > 0
ok = subj & (con > 0)
BIG = 1e9
hi = ndi.maximum_filter(np.where(ok, foc, -BIG), size=5)
lo = ndi.minimum_filter(np.where(ok, foc, BIG), size=5)
step = ok & (hi - foc >= 8) & (foc - lo >= 0) | ok & (foc - lo >= 8) & (hi - foc >= 0)
step = ok & ((hi - lo) >= 8)
win = 25
cnt = ndi.uniform_filter(step.astype(float), size=win, mode='constant') * win * win
cand = []
c2 = cnt.copy()
for _ in range(10):
    i = np.unravel_index(np.argmax(c2), c2.shape)
    if c2[i] < 15:
        break
    cy, cx = i
    sl = (slice(max(cy - 12, 0), cy + 13), slice(max(cx - 12, 0), cx + 13))
    f = foc[sl][ok[sl]]
    cand.append(dict(y=int(max(cy - 12, 0) * 16), x=int(max(cx - 12, 0) * 16), step_cells=int(c2[i]),
                     depth_p10_p90=[round(float(np.percentile(f, 10)), 1), round(float(np.percentile(f, 90)), 1)]))
    c2[max(cy - win, 0):cy + win, max(cx - win, 0):cx + win] = 0
res = dict(step_cells=int(step.sum()), windows=cand)
print(json.dumps(res, indent=1))
json.dump(res, open(out + '/look3.json', 'w'), indent=1)
v = S.srgb_enc(np.clip(Lm / 0.3, 0, 1))
img = np.stack([v, v, v], -1)
d = np.clip(foc / 63.0, 0, 1)
img[ok] = 0.5 * img[ok] + 0.5 * np.stack([d[ok], 0.3 + 0 * d[ok], 1 - d[ok]], -1)
img[step] = [1, 1, 0]
S.save_png(img, out + '/look3-depth-steps-16x.png')

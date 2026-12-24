"""Can the stack itself carry the fine relief? Depth from the even planes against depth from the odd planes, on ever smaller cells.

    python relief.py      -> relief.json

Input: 131 placed planes of the newest beetle, 1,024 x 1,024 merge px (one merge px is 2 master px), from a dump another lane made (read only).
The two halves share no frame, so what they agree on is there and what they do not agree on is noise. A cell's depth: the centroid of its curve of focus round the peak.
Fine relief: the depth less its Gaussian mean over 80 merge px. Control: the odd half moved by 200 merge px, which must agree on nothing."""
import json

import numpy as np
from scipy import ndimage as nd

from relief_tools import curve, depth

PX = 1.85 * 16 / 2        # merge px of height a plane (1.85 cells of 16 master px, two master px a merge px)
SIZES = (2, 4, 8, 16)
C = curve(*SIZES)

out = {}
for s in SIZES:
    c, t = C[s], np.arange(131.)
    (a, ka), (b, kb) = depth(c[::2], t[::2]), depth(c[1::2], t[1::2])
    ok = (ka > 3) & (kb > 3) & (np.abs(a - b) < 6)
    fine = lambda z: z - nd.gaussian_filter(np.where(ok, z, 0), 80 / s) / np.maximum(nd.gaussian_filter(ok * 1., 80 / s), 1e-6)      # noqa: E731
    f, h = fine(a), fine(b)
    q = ok & (np.abs(f) < 4) & (np.abs(h) < 4)
    m = np.roll(h, 200 // s, 1)
    mq = q & np.roll(q, 200 // s, 1)
    r, r0 = np.corrcoef(f[q], h[q])[0, 1], np.corrcoef(f[mq], m[mq])[0, 1]
    noise = 1.4826 * np.median(np.abs((f - h)[q] - np.median((f - h)[q]))) / 2
    out[f'cell {s} merge px'] = dict(cells_that_can_answer=float(q.mean()), agreement=float(r), moved=float(r0), noise_planes=float(noise), noise_height_px=float(noise * PX),
                                     noise_as_slope_degrees=float(np.degrees(np.arctan(noise * PX * 2 ** .5 / (2 * s)))))
    print(s, {k: round(v, 3) for k, v in out[f'cell {s} merge px'].items()})
json.dump(out, open('relief.json', 'w'), indent=1)

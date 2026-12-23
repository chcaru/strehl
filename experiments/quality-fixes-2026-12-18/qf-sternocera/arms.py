"""Item 3 on the finished ten-plane stacks: noise of the dark wing case at 2.5 s, 10 s and 2.5 s again, all without the restoration.

    python arms.py T1 T2 T3 OUT.json OUT.png

Green, the 10 s arm divided by the measured ratio of light. Band as in finer.py (0.12 to 0.4 cycles a px). Each arm placed on T1 by the
correlation of 512 px tiles. The part of T1 that T3 does not share is noise: var(T1 - T3) / 2. For the 10 s arm: var(T2 - T1) - var(T1 - T3) / 2.
By the median absolute deviation of 64 px cells. Control: T3 rolled by 1 px must raise the figure.
"""
import json
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as nd

import finer as fp

a, b, c = (np.array(tifffile.memmap(f)[4096:5120, 768:2816]) for f in sys.argv[1:4])
r = np.median(b[..., 1]) / np.median(a[..., 1])
print('ratio of light %.3f' % r)
b = b / r


def on(ref, im):
    s = np.median([fp.shift(np.sqrt(np.abs(fp.band(ref[y:y + 512, x:x + 512, 1]))), np.sqrt(np.abs(fp.band(im[y:y + 512, x:x + 512, 1])))) for y in (0, 512) for x in range(0, 2048, 512)], 0)
    print('shift', s.round(3))
    return np.stack([nd.shift(im[..., k], -s, order=3, mode='nearest') for k in range(3)], -1)


b, c = on(a, b), on(a, c)
B = [fp.band(v[..., 1]) for v in (a, b, c, np.roll(c, 1, 1))]
cell = lambda v: v[64:-64, 64:-64].reshape(14, 64, 30, 64).swapaxes(1, 2).reshape(420, -1)      # noqa: E731
mad = lambda d: (1.4826 * np.median(np.abs(cell(d)), 1)) ** 2      # noqa: E731
v13, v12, vs, v23 = mad(B[0] - B[2]), mad(B[1] - B[0]), mad(B[0] - B[3]), mad(B[1] - B[2])
lv = np.median(cell(a[..., 1]), 1)
k = lv < np.percentile(lv, 60)
s1 = np.sqrt(np.median(v13[k]) / 2)
s2 = np.sqrt(max(np.median((v12[k] + v23[k]) / 2) - np.median(v13[k]) / 2, 0))
sig = np.sqrt(np.median(mad(B[0])[k]))
o = {'level, master units': float(np.median(lv[k])), 'noise 2.5 s': float(s1), 'noise 10 s, same scale': float(s2), 'gain': float(s1 / s2) if s2 else None,
     'gain if the 10 s arm had no noise at all, floor': float(np.sqrt(np.median((v12[k] + v23[k]) / 2)) / s1), 'slip control over noise 2.5 s': float(np.sqrt(np.median(vs[k]) / 2) / s1),
     'whole band 2.5 s over its noise': float(sig / s1)}
print(json.dumps(o, indent=1))
json.dump(o, open(sys.argv[4], 'w'), indent=1)
rows = []
for y, x in ((300, 900), (560, 300), (40, 1500)):
    p = [v[y:y + 300, x:x + 300] for v in (a, b, c)]
    w = np.percentile(p[0], 99.3)
    rows.append(np.hstack([np.pad((np.clip(v / w, 0, 1) ** (1 / 2.2) * 255 + .5).astype('u1'), ((0, 6), (0, 6), (0, 0)), constant_values=128) for v in p]))
Image.fromarray(np.vstack(rows)).save(sys.argv[5])

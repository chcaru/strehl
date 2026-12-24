"""Sheets for learn.py: held-out places, and the front of the head beyond the first plane. python learn-pictures.py [planes beyond the end]"""
import json
import sys

import cv2
import numpy as np

from common import W, label, marked, save, show
from learn import depth_at, disc

COL = np.float32([1.286e-4, 7.274e-5, 1.543e-4])
s = lambda u: show(np.maximum(u.astype(np.float32) / 4 - 64, 0) * COL, .2)                        # noqa: E731
a, k = np.load(W / 'learn-samples.npy'), json.load(open(W / 'learn-samples.json'))
rows = []
for off in (4, 8, 12):
    r = [(n, a[i]) for i, (n, o) in enumerate(k) if o == off][:3]
    rows.append(np.hstack([label(s(v[j]), t) for n, v in r for j, t in enumerate(('%d planes off' % off, 'learned, never seen', 'the truth'))]))
save('pictures/learn-held-out.png', np.vstack(rows))
z = np.load(W / 'learn-front.npz')
x, y = 8000, 1700
off = sys.argv[1] if len(sys.argv) > 1 else '6'
p0 = z['p0']
outs = {int(n[1:]): z[n] for n in z.files if n != 'p0'}
row = []
for cx, cy in ((8440, 2330), (8330, 3560)):
    r = np.s_[cy - y:cy - y + 400, cx - x:cx - x + 400]
    row.append(np.hstack([label(s(p0[r]), 'plane 0 (%d,%d)' % (cx, cy))] + [label(s(o[r]), 'learned, told %d planes' % n) for n, o in sorted(outs.items())]))
save('pictures/learn-front.png', np.vstack(row))
# `agree`: blur the drawn thing again by the lens's own disc and compare it with what plane 0 and plane 6 saw
for n, o in sorted(outs.items()):
    r = np.s_[2330 - y:2830 - y, 8440 - x:8840 - x]
    res = []
    for q, seen in ((0, p0),):
        u = cv2.filter2D(o[r] - 256, -1, disc(1.75 * (n + q)))[40:-40, 40:-40]
        v = (seen[r] - 256)[40:-40, 40:-40]
        lit = v.mean(2) > 120
        res.append(float(np.sqrt(np.mean((u - v)[lit] ** 2)) / v[lit].mean()))
    print('told %2d planes: blurred again it differs from plane 0 by %.1f %% of its light' % (n, 100 * res[0]))
D = depth_at(x, y, p0.shape[1], p0.shape[0])
print('front: share of cells at plane 1 or less %.2f' % (D <= 1).mean())

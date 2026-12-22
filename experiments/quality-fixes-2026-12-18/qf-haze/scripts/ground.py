"""The bare ground of the third crop in DN of the finished site planes, by arm, and where each arm lifts it.

    python ground.py <name> [...]        arms/r2-<name>.f32; the first is the reference
"""
import sys

import cv2
import numpy as np

import blocks as B
import fold as F

R = B.Rect(2)
_, _, w, h = F.RECTS[2]
on = B.K.animal(B.z['L'])[R.s]
g = ~cv2.dilate(on.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
g[:12] = g[-12:] = 0
g[:, :12] = g[:, -12:] = 0
px = np.repeat(np.repeat(g, 16, 0), 16, 1)
base = None
for n in sys.argv[1:]:
    a = np.fromfile('C:/strehl-scratch/impl/qf-haze/arms/r2-%s.f32' % n, np.float32).reshape(12, h, w)[:, :px.shape[0], :px.shape[1]]
    c = [a[F.SLOTS[k]].mean(0) for k in 'rgb']
    m = c[1]
    bm = np.where(g, m.reshape(g.shape[0], 16, g.shape[1], 16).mean((1, 3)), -9)
    base = bm if base is None else base
    i = np.argsort(-(bm - base), axis=None)[:3]
    print('%-14s RGB median %s | green 99 %% %.2f, 99.9 %% %.2f, most %.1f DN | at or under zero %.1f %% | blocks lifted most over the first arm: %s' % (
        n, ' '.join('%.3f' % np.median(v[px]) for v in c), *np.percentile(m[px], (99, 99.9, 100)), 100 * (m[px] <= 0).mean(),
        ' '.join('%d,%d +%.1f' % ((F.RECTS[2][0] + 16 * (j % g.shape[1])) * 2, (F.RECTS[2][1] + 16 * (j // g.shape[1])) * 2, (bm - base).flat[j]) for j in i)))

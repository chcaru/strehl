"""python relief.py : the size of the shapes (3 to 10 px, sd of L*) on the two wing cases, 100 to 900 px from the seam, rows 4500 to 7500, lit skin only (L* over 15 in C)"""
import cv2, numpy as np
from see import load
from where import D, W
from grade import g
m = np.load(D + 'alpha.npy')[4500:7500] > 127; Y, X = np.mgrid[4500:7500, 0:6336]; c = 3250 - 45 * (Y - 3400) / 4600; r = {}
def L(f): return cv2.cvtColor(np.asarray(load(W + f)[4500:7500]).astype(np.float32) / 65535, cv2.COLOR_RGB2Lab)
q = {n: L(f) for n, f in (('bar', 'bar/seen.tiff'), ('C', 'look/matched.tiff'), ('C finished', 'look/finished.tiff'))}; lit = g(q['C'][..., 0], 12) > 15
for n, v in q.items():
    l = v[..., 0]; b = g(l, 3) - g(l, 10); t = l - g(l, 1.5); C = np.hypot(v[..., 1], v[..., 2])
    for side, w in (('left', (c - X > 100) & (c - X < 900)), ('right', (X - c > 100) & (X - c < 900))): w = w & m & lit; print('%-11s %-5s L* %.1f  shapes %.2f  grain %.2f  chroma %.1f' % (n, side, l[w].mean(), b[w].std(), t[w].std(), np.median(C[w])))

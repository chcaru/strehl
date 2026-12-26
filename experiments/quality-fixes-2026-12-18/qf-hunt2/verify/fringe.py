"""h1-3, the violet line on the left of glints: does blue lie to the left in the single shots, and does it go with focus?   python fringe.py <subject>

Glints: the 400 strongest small peaks of green in the window, each in the plane where it is sharpest. At 0, 3, 6, 9 and 12 planes to either side: the middle point (of the light over the
edge of a 15 px box) of blue and of red less that of green, in x and y, median over the glints. If the offset grows with focus and turns its sign on the other side, the light goes through
one side of the lens only and the colours focus at different depths: optics, not a fault of the program. Fails on: noise (the spread is given), and a mirrored box (sign must turn).
"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2

mat.guard(2.4)
s = sys.argv[1]; H, W = mat.shape(s); E = np.array(mat.energy(s)); k0 = E.argmax(0); top = E.max(0)
G = np.array(mat._window(s).whole[..., 1]); D = G - cv2.GaussianBlur(G, (0, 0), 3); pk = (D == cv2.dilate(D, np.ones((25, 25)))) & (G > 300) & (G < 9000)
i, j = np.nonzero(pk); o = D[i, j].argsort()[::-1]; i, j = i[o], j[o]; ok = (i > 60) & (j > 60) & (i < H - 60) & (j < W - 60); i, j = i[ok][:400], j[ok][:400]
k = k0[np.minimum(i // 16, k0.shape[0] - 1), np.minimum(j // 16, k0.shape[1] - 1)]
best = np.full(len(i), -1.); kb = k.copy(); need = {}
R = np.full((len(i), mat.count(s), 4), np.nan, 'f4'); y, x = np.mgrid[-7:8, -7:8]
for q in range(mat.count(s)):
    a = np.flatnonzero(abs(k - q) <= 20)
    if not len(a): continue
    P = mat.plane(s, q)
    for t in a:
        b = np.array(P[i[t] - 7:i[t] + 8, j[t] - 7:j[t] + 8]).astype('f4'); edge = np.concatenate([b[0], b[-1], b[:, 0], b[:, -1]]); b = np.maximum(b - np.median(edge, 0), 0); n = b.sum((0, 1))
        if (n > 50).all():
            cx, cy = (b * x[..., None]).sum((0, 1)) / n, (b * y[..., None]).sum((0, 1)) / n; R[t, q] = cx[2] - cx[1], cy[2] - cy[1], cx[0] - cx[1], cy[0] - cy[1]
        v = b[..., 1].max()
        if abs(q - k[t]) <= 8 and v > best[t]: best[t], kb[t] = v, q
print(s, len(i), 'glints; blue less green in x, y; red less green in x, y (px, median, and the error of the median)')
for d in range(-12, 13, 3):
    q = kb + d; m = (q >= 0) & (q < mat.count(s)); v = R[np.flatnonzero(m), q[m]]; v = v[np.isfinite(v).all(1)]
    print('  %+3d planes: ' % d, np.median(v, 0).round(2), '+-', (1.25 * v.std(0) / len(v)**.5).round(2), len(v))

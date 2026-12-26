"""D over a window: a line of the merge with a second one beside it that NO placed plane has. python twinscan.py <subject>
Needs lines-<subject>.npy from allplanes.py (the strongest line over all planes at each px)."""
import sys

import lines as L
from lines import mat
from scan import tiles
import cv2
import numpy as np

mat.guard()
s = sys.argv[1]
top = np.load(mat.G / f'qf-hunt2/h4/lines-{s}.npy', mmap_mode='r')
H, W = mat.shape(s)
X, Y = mat.corner(s)
P = {}
for arm in ('today', 'today-no-layer'):
    F = mat.finished(s, arm)
    P[arm] = []
    for x, y, x0, y0, w, h, in_ in tiles(H, W):
        g = np.ascontiguousarray(L.codes(np.array(F[y0:y0 + h, x0:x0 + w, 1])))
        T = np.array(top[y0:y0 + h, x0:x0 + w], 'f4')
        A, th = L.ridges(g)
        c, n = np.cos(th).astype('f4'), np.sin(th).astype('f4')
        XX, YY = np.meshgrid(np.arange(w, dtype='f4'), np.arange(h, dtype='f4'))
        at = lambda M, t: cv2.remap(M, XX + t * c, YY + t * n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        near = lambda M, t: np.maximum.reduce([at(M, t + e) for e in (-1.5, -.75, 0, .75, 1.5)])
        ok0 = (A >= 6) & (A >= at(A, 1.)) & (A >= at(A, -1.)) & (near(T, 0.) >= .5 * A)
        c2, s2 = np.cos(2 * th).astype('f4'), np.sin(2 * th).astype('f4')
        z = np.zeros((h, w), 'f4')
        for t in (*range(3, 9), *range(-8, -2)):
            v = at(A, float(t))
            ok = ok0 & (v >= .5 * A) & (v >= at(A, t + 1.)) & (v >= at(A, t - 1.)) & (near(T, float(t)) < .35 * v)
            ok &= at(c2, float(t)) * c2 + at(s2, float(t)) * s2 >= np.cos(np.deg2rad(50))
            z = np.maximum(z, np.where(ok, v, 0))
        for p in L.places(z[in_], 3, 8):
            P[arm].append((p[0], p[1] + x + X, p[2] + y + Y, p[3], p[4] + x + X, p[5] + y + Y, *p[6:]))
    q = np.array(sorted(P[arm], reverse=True), 'f8')
    np.save(mat.G / f'qf-hunt2/h4/twins-{arm}-{s}-d.npy', q)
    print(s, arm, 'twins', len(q), 'px', int(q[:, 3].sum()) if len(q) else 0, [(int(v[1]), int(v[2]), int(v[3])) for v in q[:20]], flush=True)

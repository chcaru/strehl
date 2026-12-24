"""python rim.py : where the skin ends along the two rims whose outline is torn (upright master px). Each rim is laid straight along a plain curve through the old outline, in both masters, and the
edge is read row by row from the crossed one, whose rim throws no haze: there the skin's red light (R, a running median over 41 rows) falls half way to the ground's. Saves look/z/rim.npz and a picture."""
import cv2, numpy as np
from reg import warp
from where import W
al = np.load(W + 'm/floor/alpha.npy'); A = np.load(W + 'm/floor/up.npy', mmap_mode='r'); B = warp(np.load(W + 'm/crossed/up.npy')); out = {}; P = []
for side, y0, y1 in (('left', 5450, 6700), ('right', 5450, 6400)):
    ys = np.arange(y0, y1); X = []
    for y in ys:
        r = np.flatnonzero(al[y, 1700:3000] > 127) + 1700 if side == 'left' else np.flatnonzero(al[y, 3400:4500] > 127) + 3400
        X.append(r[0] if side == 'left' else r[-1])
    X = np.array(X, float); k = np.ones(len(X), bool)
    for _ in range(6): c = np.polyfit(ys[k] - y0, X[k], 5); d = X - np.polyval(c, ys - y0); k = np.abs(d) < 8
    x0 = np.polyval(c, ys - y0); s = -1 if side == 'left' else 1; u = np.arange(-60, 61); mx = (x0[:, None] + s * u[None]).astype(np.float32); my = np.repeat(ys[:, None], len(u), 1).astype(np.float32)
    f = lambda m: cv2.remap(np.asarray(m[y0 - 50:y1 + 50]).astype(np.float32) * 14848, mx, my - y0 + 50, cv2.INTER_LINEAR); a, b = f(A), f(B)
    r = b[..., 0]; rm = np.stack([np.median(r[max(i - 20, 0):i + 21], 0) for i in range(len(ys))]); ra = np.stack([np.median(a[..., 0][max(i - 20, 0):i + 21], 0) for i in range(len(ys))])
    for i in range(0, len(ys), 150): print(side, ys[i], 'crossed R', rm[i, 30:110:5].round(1), '| harsh R', ra[i, 30:110:5].round(1))
    out[side] = (ys, x0, rm, d); g = lambda v: (np.clip(v / (v + 14), 0, 1) * 255)[..., ::-1]; q = lambda m: cv2.resize(m, None, fx=4, fy=.8, interpolation=cv2.INTER_AREA); e = np.zeros_like(a); e[np.arange(len(ys)), np.clip(60 + s * d, 0, 120).astype(int)] = 255; P.append(np.hstack([q(g(a)), q(g(b)), q(g(np.repeat(rm[..., None], 3, 2))), q(e)])[:760])
np.savez(W + 'look/z/rim.npz', **{s + k: v for s, t in out.items() for k, v in zip(('ys', 'x0', 'rm', 'd'), t)}); cv2.imwrite(W + 'look/z/rim.png', np.vstack(P))

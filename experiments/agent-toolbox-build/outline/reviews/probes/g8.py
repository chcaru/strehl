from base import *
import json
R = json.load(open('g4.json')); m0, c = up(M0), mm(CH); k = np.float32([-1, 2, -1]) / 4; a = []; half = []
for x, y, ax, d in R['chosen']:
    f = lambda v: np.sqrt(np.maximum(v, 0)).mean(-1)
    A = f(np.asarray(m0[y+181-8:y+181+8, x-44-8:x-44+8], np.float32)); B = f((np.asarray(c[y-8:y+8, x-8:x+8], np.float32) / 65535) ** 2.2)
    if A.shape != (16, 16) or not np.isfinite(d): continue
    s = np.float32(1 - 2 * (np.arange(16) % 2)); s = s[None] if ax == 'columns' else s[:, None]; dep = lambda v: float(abs((cv2.filter2D(v, -1, k[None] if ax == 'columns' else k[:, None]) * s)[4:13, 4:13].mean()) / v.mean())
    a.append((dep(A), dep(B)))
a = np.array(a); print('px places', len(a), 'median depth merge, chosen', np.median(a, 0), 'chosen over merge, median', np.median(a[:, 1] / a[:, 0]))

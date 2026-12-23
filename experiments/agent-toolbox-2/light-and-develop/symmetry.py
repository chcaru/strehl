"""May one half of an insect stand in for the other? How fine does its left-right symmetry go?

    python symmetry.py OUT.json MASTER.tiff

The upright master is halved in size, folded over its midline, and compared with itself in blocks of 256 px (of the half-size picture), band by band. Each block of the left may slide by
up to 48 px to find its partner; the slide is chosen on the band one step coarser, so that a fine band cannot win by searching. Correlation of log light.
Controls: the same blocks against a wrong partner 512 px along the body with the same search (what the search alone gives), and each block against itself with a planted shift of 1/4 of the
band (what a perfect twin, slightly misplaced, would give)."""
import json
import sys

import cv2
import numpy as np
import tifffile

out, path = sys.argv[1:3]
m = tifffile.memmap(path)
y = np.empty((m.shape[0] // 2, m.shape[1] // 2), np.float32)
for i in range(0, m.shape[0], 512):
    a = np.array(m[i:i + 512, :, 1])
    y[i // 2:i // 2 + a.shape[0] // 2] = a.reshape(a.shape[0] // 2, 2, -1, 2).mean((1, 3))
y = np.rot90(y)
g = np.log2(np.maximum(y, 0) + 2e-3)
G = lambda s: cv2.GaussianBlur(g, (0, 0), s)      # noqa: E731
sig = [2, 4, 8, 16, 32, 64]
bands = [G(a) - G(b) for a, b in zip(sig, sig[1:])]
H, W = g.shape
# the midline: a straight line x = a + b y found on the coarsest band by the fold that agrees best
c = bands[-1]
best = None
for x0 in range(1560, 1760, 4):
    for x1 in range(1560, 1800, 8):
        rows = np.arange(1000, 4600, 40)
        mid = np.interp(rows, [1000, 4600], [x0, x1])
        o = np.arange(60, 1250, 20)
        A = c[rows[:, None], np.round(mid[:, None] - o).astype(int)]
        B = c[rows[:, None], np.round(mid[:, None] + o).astype(int).clip(0, W - 1)]
        q = np.corrcoef(A.ravel(), B.ravel())[0, 1]
        if best is None or q > best[0]:
            best = (q, x0, x1)
print('midline', best)
_, x0, x1 = best
yy, xx = np.mgrid[:H, :W].astype(np.float32)
mid = np.interp(np.arange(H), [1000, 4600], [x0, x1]).astype(np.float32) if False else (x0 + (np.arange(H) - 1000) * (x1 - x0) / 3600).astype(np.float32)
fold = [cv2.remap(b, 2 * mid[:, None] - xx, yy, cv2.INTER_LINEAR) for b in bands]
N, R = 128, 48
corr = lambda a, b: float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std() + 1e-9))      # noqa: E731
res = {}


def slide(a, ref, yb, xb, step):
    b = None
    for dy in range(-R, R + 1, step):
        for dx in range(-R, R + 1, step):
            v = corr(a, ref[yb + dy:yb + dy + 2 * N, xb + dx:xb + dx + 2 * N])
            if b is None or v > b[0]:
                b = (v, dy, dx)
    return b


for k in range(len(bands) - 1):
    t, w, p = [], [], []
    for yb in range(1100, 4500, 256):
        for xb in range(380, 1400, 256):
            if xb + 2 * N > mid[yb] - 20:
                continue
            a0, a = bands[k + 1][yb:yb + 2 * N, xb:xb + 2 * N], bands[k][yb:yb + 2 * N, xb:xb + 2 * N]
            st = max(2, sig[k + 1] // 2)
            _, dy, dx = slide(a0, fold[k + 1], yb, xb, st)
            t.append(corr(a, fold[k][yb + dy:yb + dy + 2 * N, xb + dx:xb + dx + 2 * N]))
            o = 512 if yb < 2800 else -512
            _, dy, dx = slide(a0, fold[k + 1], yb + o, xb, st)
            w.append(corr(a, fold[k][yb + o + dy:yb + o + dy + 2 * N, xb + dx:xb + dx + 2 * N]))
            q = max(1, sig[k] // 2)
            p.append(corr(a, bands[k][yb:yb + 2 * N, xb + q:xb + q + 2 * N]))
    name = '%d to %d px' % (2 * 2 * sig[k], 2 * 2 * sig[k + 1])
    se = lambda v: float(np.std(v) / np.sqrt(len(v)))      # noqa: E731
    res[name] = dict(partner=float(np.mean(t)), partner_se=se(t), wrong=float(np.mean(w)), wrong_se=se(w), planted=float(np.mean(p)), blocks=len(t))
    print('feature size about', name, {a: round(b, 3) for a, b in res[name].items()})
json.dump(dict(midline=best, bands=res), open(out, 'w'), indent=1)

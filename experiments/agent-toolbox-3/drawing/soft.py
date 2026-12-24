"""A patch of texture where no plane is sharp. The truth is known: the patch is sharp in the stack, and is shown to the arms only through
a plane 8 planes away.    out = light(the soft plane) * grain(the same shield near by).    python soft.py"""
import json

import cv2
import numpy as np

import quote as Q
from common import W, label, marked, save, show
from learn import depth_at, score, wiener

COL = np.float32([1.286e-4, 7.274e-5, 1.543e-4])
rx, ry = json.load(open(W / 'planes/planes.json'))['rects']['pronotum'][:2]
V = np.load(W / 'planes/pronotum.npy', mmap_mode='r')
OFF, N = 8, 900
rows = []
for cx, cy in ((4270, 4620), (3270, 3480), (4500, 3000)):
    x, y = cx - N // 2 - rx, cy - N // 2 - ry
    x, y = int(np.clip(x, 0, V.shape[2] - N)), int(np.clip(y, 0, V.shape[1] - N))
    d = depth_at(rx + x, ry + y, N, N)
    lo = int(d.min()) - 1
    v = np.array(V[lo:min(int(d.max()) + OFF + 3, 107), y:y + N, x:x + N], np.float32) / 4 - 64
    yy, xx = np.mgrid[0:N, 0:N]
    at = lambda z: v[np.clip(np.round(z).astype(int) - lo, 0, len(v) - 1), yy, xx]                   # noqa: E731
    T, soft = at(d) * COL, at(d + OFF) * COL
    m = np.zeros((N, N), np.uint8)
    cv2.ellipse(m, (N // 2, N // 2), (150, 110), 20, 0, 360, 1, -1)
    M = np.where(cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)[..., None] > .5, soft, T)          # the picture with a soft patch
    q, a, c = Q.quote(M, m, d, s=14)                                         # no witness for the light
    # the soft plane is the witness for the light: grain is laid on it and not on a guess across the hole
    old = Q.light
    Q.light = lambda P, mask, s: cv2.GaussianBlur(np.maximum(np.where(mask[..., None] > 0, soft, T), 0), (0, 0), s)
    q2, a, c = Q.quote(M, m, d, s=7)
    Q.light = old
    w = np.maximum(wiener(soft / COL + 64, 2.4 * OFF, .03) - 64, 0) * COL
    w = np.where(m[..., None] > 0, w, T)
    r = np.s_[N // 2 - 200:N // 2 + 200, N // 2 - 200:N // 2 + 200]
    inn = np.s_[N // 2 - 70:N // 2 + 70, N // 2 - 100:N // 2 + 100]
    g = lambda u: cv2.GaussianBlur(np.log(show(u, .2).astype(np.float32) @ Q.L + 6), (0, 0), 10)[inn]      # noqa: E731
    out = []
    for n, u in (('soft plane, 8 off', M), ('disc undone', w), ('grain, light guessed', q), ('grain on the soft light', q2)):
        s = score((u / COL * 4 + 256)[inn], (T / COL * 4 + 256)[inn])
        print('(%d,%d) %-26s likeness %.2f energy %.2f tone error %.3f' % (cx, cy, n, s[0], s[1], np.sqrt(np.mean((g(u) - g(T)) ** 2))))
        out.append(label(show(u, .2)[r], n))
    rows.append(np.hstack([label(show(T, .2)[r], 'the truth (%d,%d)' % (cx - 200, cy - 200))] + out + [label(marked(show(q2, .2), a)[r], 'amber = drawn')]))
save('pictures/soft-patch-trial.png', np.vstack(rows))

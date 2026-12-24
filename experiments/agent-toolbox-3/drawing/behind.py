"""`without`: the light of the shield behind the fibre, from the planes where the fibre is a wide soft veil. python behind.py

At the shield's own plane a fibre h planes nearer is spread over a disc of 1.75 h px, so it covers only a part of each light cone:
    seen = (1 - cover) * shield + veil        cover = matte * disc(h),  veil = (fibre light) * disc(h)
    shield = (seen - veil) / (1 - cover)
Everything on the right is captured or measured; where the cover is too great, or h too small, there is no answer and `quote` must draw."""
import json

import cv2
import numpy as np

from common import W, label, save, show
from learn import depth_at, disc
from quote import G, L

J = json.load(open(W / 'planes/planes.json')) if (W / 'planes/planes.json').exists() else {'rects': {'pronotum': (2600, 2200, 2400, 2700)}}
rx, ry = J['rects']['pronotum'][:2]
V = np.load(W / 'planes/pronotum.npy', mmap_mode='r')
COL = np.float32([1.286e-4, 7.274e-5, 1.543e-4])
f = np.load(W / 'fibre.npy') + (2500 - rx, 2200 - ry)                       # clean.py's line, in the rectangle's px
x0, y0, x1, y1 = [int(v) for v in (f[:, 0].min() - 90, f[:, 1].min() - 90, f[:, 0].max() + 90, f[:, 1].max() + 90)]
P = np.array(V[52:86, y0:y1, x0:x1], np.float32) / 4 - 64
P = np.maximum(P, 0)
f = f - (x0, y0)
H, Wd = P.shape[1:3]
lum = P @ np.float32([.3, .5, .2])
# where the fibre itself is sharp: its line stands highest over both sides, plane by plane
t = np.gradient(f, axis=0)
t /= np.hypot(*t.T)[:, None]
n = np.stack([-t[:, 1], t[:, 0]], 1)
pick = np.arange(0, len(f), 1)
take = lambda im, o: cv2.remap(im, (f[:, 0] + o * n[:, 0]).astype(np.float32)[None], (f[:, 1] + o * n[:, 1]).astype(np.float32)[None], cv2.INTER_LINEAR)[0]      # noqa: E731
ridge = np.array([np.mean([take(q, o) for o in (-1, 0, 1)], 0) - .5 * (take(q, 14) + take(q, -14)) for q in lum])
ridge = cv2.GaussianBlur(ridge.astype(np.float32), (61, 5), 0)
df = 52 + ridge.argmax(0)
D = depth_at(rx + x0, ry + y0, Wd, H)
side = np.maximum(np.stack([take(D.astype(np.float32), o) for o in (-44, 44)]), 0).max(0)
h = side - df
print('along the fibre, every 60 px: fibre plane', df[::60], 'shield plane', np.round(side[::60], 1), 'height', np.round(h[::60], 1))
# matte: the fibre in its own planes against the shield round it
yy, xx = np.mgrid[0:H, 0:Wd].astype(np.float32)
near = cv2.flann.Index(f.astype(np.float32), dict(algorithm=1, trees=1))
i, d2 = near.knnSearch(np.stack([xx.ravel(), yy.ravel()], 1), 1)
i, dist = i.reshape(H, Wd), np.sqrt(d2.reshape(H, Wd))
HALF = 6.0
matte = np.clip(HALF + .5 - dist, 0, 1)
gather = lambda pl: P[np.clip(np.round(pl).astype(int) - 52, 0, len(P) - 1), yy.astype(int), xx.astype(int)]      # noqa: E731
fib = gather(df[i]) * matte[..., None]
S = gather(side[i])                                                         # what the shield's own plane saw, fibre veil and all
cover, veil = np.zeros((H, Wd), np.float32), np.zeros((H, Wd, 3), np.float32)
hm = np.clip(h[i], 0, 14)
for k in range(0, 14):                                                      # the spread changes along the fibre: one disc per height, blended
    w = np.clip(1 - np.abs(hm - k), 0, 1)
    if w.max() == 0:
        continue
    q = disc(max(1.75 * k, .6))
    cover += w * cv2.filter2D(matte.astype(np.float32), -1, q)
    veil += w[..., None] * cv2.filter2D(fib.astype(np.float32), -1, q)
B = (S - veil) / np.maximum(1 - cover, .15)[..., None]
seen = (cover < .72) & (hm > 3.5)
band = dist < 12
print('of the fibre band, answered by the planes %.0f %%' % (100 * seen[band].mean()), ' median cover there %.2f' % np.median(cover[band & seen]))
np.savez(W / 'behind.npz', B=B.astype(np.float32), seen=seen, S=S, cover=cover, x0=rx + x0, y0=ry + y0)
v = lambda q: show(np.maximum(q, 0) * COL, .2)                                # noqa: E731
sharp = gather(np.minimum(D, 85))
m = v(B)
save(W / 'look/behind.png', np.vstack([np.hstack([label(v(sharp), 'gathered: the fibre on top'), label(v(S), "the shield's own plane, veil and all")]), np.hstack([label(m, 'veil taken off'), label((np.dstack([seen * band] * 3) * 200 + np.dstack([band * ~seen] * 3) * np.uint8([255, 90, 0])).astype(np.uint8), 'grey: answered, orange: not')])]))

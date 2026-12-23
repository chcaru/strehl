"""Edit by query over a census of parts: the pits of the beetle's thorax.

    python census.py OUT.json OUT.png MASTER.tiff

At half the master's size, upright. A part: a blob of light 24 to 110 px across in the master (difference of Gaussians, 5 scales), over 3 times the noise of the ground's own blobs, inside the animal's
outline from the depth map. The table holds place, size, light, colour and depth of each. The query: every pit on the thorax; each gets one gain that brings its light half-way (in stops) to the median of its
twelve neighbours, at most 2 stops, under a soft mask of its own size. Controls: the ground (no parts expected) and the smooth wing cases."""
import json
import sys
import time

import cv2
import numpy as np
import tifffile
from scipy import ndimage as nd
from scipy.spatial import cKDTree

from shape import SCALE, surface

out, pic, path = sys.argv[1:]
m = tifffile.memmap(path)
a = np.empty((m.shape[0] // 2, m.shape[1] // 2, 3), np.float32)
for i in range(0, m.shape[0], 512):
    b = np.array(m[i:i + 512])
    a[i // 2:i // 2 + b.shape[0] // 2] = b.reshape(b.shape[0] // 2, 2, -1, 2, 3).mean((1, 3))
a = np.ascontiguousarray(np.rot90(a))
s = surface(8)
t0 = time.time()
y = np.maximum(a @ np.array([.2126, .7152, .0722], np.float32), 0)
g = np.log2(y + 1e-3)
S = [6, 9, 13, 19, 27]
st = np.stack([cv2.GaussianBlur(g, (0, 0), q / 1.6 / 1.26) - cv2.GaussianBlur(g, (0, 0), q / 1.6 * 1.26) for q in S])
H, W = y.shape
up = lambda q: cv2.resize(q.astype(np.uint8), (W, H), interpolation=0) > 0      # noqa: E731
body, wing = up(s['body']), up(s['elytra'])
yy = np.arange(H)[:, None]
thorax = body & ~nd.binary_dilation(wing[::8, ::8], iterations=4).repeat(8, 0).repeat(8, 1)[:H, :W]
ground = np.zeros_like(body); ground[60:560, 1050:1700] = True
best = st.max(0)
floor = np.percentile(best[ground], 99.9)
pk = (best == cv2.dilate(best, np.ones((25, 25), np.uint8))) & (best > max(3 * np.std(best[ground]), .35))
rows = {}
for n, q in (('thorax', thorax), ('wing cases', wing), ('ground', ground)):
    v, u = np.nonzero(pk & q)
    rows[n] = (v, u)
    print(n, 'parts', len(v), 'per million px of the master %.1f' % (len(v) / q.sum() / 4 * 1e6))
v, u = rows['thorax']
r = np.array([S[k] for k in st[:, v, u].argmax(0)])
L = np.array([np.log2(np.mean(y[max(0, i - k):i + k + 1, max(0, j - k):j + k + 1]) + 1e-5) for i, j, k in zip(v, u, r)])
z = np.array([s['z'][min(i // 8, 593), min(j // 8, 395)] / SCALE for i, j in zip(v, u)])
t1 = time.time()
_, nb = cKDTree(np.c_[v, u]).query(np.c_[v, u], k=13)
gain = np.clip(.5 * (np.median(L[nb[:, 1:]], 1) - L), -2, 2)
G = np.zeros((H, W), np.float32); M = np.full((H, W), 1e-3, np.float32)
for i, j, k, q in zip(v, u, r, gain):
    R = 3 * k
    a0, a1, b0, b1 = max(0, i - R), min(H, i + R + 1), max(0, j - R), min(W, j + R + 1)
    gy, gx = np.mgrid[a0 - i:a1 - i, b0 - j:b1 - j]
    w = 1 / (1 + (np.hypot(gy, gx) / (1.25 * k)) ** 6)
    G[a0:a1, b0:b1] += w * q; M[a0:a1, b0:b1] = np.maximum(M[a0:a1, b0:b1], 0) + w
e = a * np.exp2(G / np.maximum(M, 1))[..., None]
t2 = time.time()
sp = lambda q: float(np.percentile(q, 84) - np.percentile(q, 16)) / 2      # noqa: E731
L2 = np.array([np.log2(np.mean(np.maximum(e[max(0, i - k):i + k + 1, max(0, j - k):j + k + 1] @ [.2126, .7152, .0722], 0)) + 1e-5) for i, j, k in zip(v, u, r)])
res = dict(parts={n: len(q[0]) for n, q in rows.items()}, find_s=t1 - t0, edit_s=t2 - t1, spread_before_stops=sp(L), spread_after_stops=sp(L2), local_before=float(np.median(np.abs(np.median(L[nb[:, 1:]], 1) - L))), local_after=float(np.median(np.abs(np.median(L2[nb[:, 1:]], 1) - L2))),
           touched=float((np.abs(G) > .05).mean()), table_head=[dict(x=int(2 * j), y=int(2 * i), px=int(4 * k), light=float(l), plane=float(q)) for i, j, k, l, q in list(zip(v, u, r, L, z))[:5]])
print(res)
c = np.s_[800:2060, 480:2860]
f = lambda q: np.clip(q[c] / .35, 0, 1) ** (1 / 2.2)      # noqa: E731
d = f(a).copy()
for i, j, k in zip(v, u, r):
    cv2.circle(d, (j - 480, i - 800), int(1.6 * k), (1, .55, 0), 2)
P = np.hstack([cv2.resize(q, None, fx=.35, fy=.35, interpolation=cv2.INTER_AREA) for q in (f(a), d, f(e))])
cv2.imwrite(pic, (P[..., ::-1] * 255).astype(np.uint8))
json.dump(res, open(out, 'w'), indent=1)

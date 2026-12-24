"""python matte.py : alpha.npy (uint8, full size), mask4.npy, body4.npy, quarter.npy without a ceiling, mask-proof.jpg.

The wide body is what mask.py found by structure. Along its rim and on every leg a pixel belongs to the animal by its own light:
more red than 3.6, more green than 4.2 or more blue than 7 DN after a blur of 1.1 px, which the ground never has beside this animal."""
import cv2, numpy as np
from where import D
from hand import FEMUR
from grade import disc, ss, g
DN = 14848.; cv2.setNumThreads(4)
import os; X = D.endswith('crossed/'); GR = (4.2, 5.2, 11.) if X else (3.6, 4.2, 7.)      # the crossed capture (5 s) has a lighter ground, and a grey glow; the harsh outline limits it
m = np.load(D + 'up.npy', mmap_mode='r'); H, W = m.shape[:2]
q = np.concatenate([(np.asarray(m[y:y + 528]) * DN).reshape(-1, 4, W // 4, 4, 3).mean((1, 3)) for y in range(0, H, 528)]).astype(np.float32); np.save(D + 'quarter.npy', q)
auto = np.load(D + 'auto4.npy').astype(np.uint8)
fem = np.zeros_like(auto)
for p in FEMUR: cv2.fillPoly(fem, [np.array(p, np.int32)], 1)
body = cv2.erode(cv2.morphologyEx(auto, cv2.MORPH_OPEN, disc(45)), disc(5)); near = cv2.dilate(auto | fem, disc(7))
U = lambda b, f=cv2.INTER_LINEAR: cv2.resize(b.astype(np.float32), (W, H), interpolation=f)
s = np.empty((H, W), np.float32); top = g(cv2.dilate(np.clip(q[..., :2].max(-1), 0, 4000), disc(3)), 4); glow = U(np.minimum(np.maximum(.02 * top - .5, 0), 25))   # what a bright rim or pad throws on the ground beside it
for y in range(0, H, 1056):
    a, b = max(y - 8, 0), min(y + 1064, H); raw = np.asarray(m[a:b]) * DN; c = np.clip(raw, -5, 60); c = cv2.GaussianBlur(c, (0, 0), 1.1)
    t = np.maximum(np.maximum(c[..., 0] - GR[0], c[..., 1] - GR[1]), .7 * (c[..., 2] - GR[2])); t = t - glow[a:b]; s[y:y + 1056] = t[y - a:y - a + 1056]
lit = (s > 1.8).astype(np.uint8) & (U(near) > .5).astype(np.uint8); sure = ((U(g(body.astype(np.float32), 1.5)) > .5) | (U(g(fem.astype(np.float32), 1.)) > .5)).astype(np.uint8)
lit = cv2.morphologyEx(lit | sure, cv2.MORPH_CLOSE, disc(3))
n, lab, st, _ = cv2.connectedComponentsWithStats(1 - lit, connectivity=4); k = st[:, 4] < 900; lit |= k[lab].astype(np.uint8)                    # pinholes in the skin
n, lab, st, _ = cv2.connectedComponentsWithStats(lit, connectivity=8); pk = np.zeros(n); idx = lab[::1, ::1]; np.maximum.at(pk, idx[lit > 0], s[lit > 0]); k = (st[:, 4] > 60) & (pk > 7); k[0] = False; lit = k[lab].astype(np.uint8)         # single hits on the ground
a = np.minimum(ss(cv2.GaussianBlur(lit.astype(np.float32), (0, 0), .8), .25, .75), 1)
a = np.maximum(a * np.maximum(ss(s, 1., 3.5), cv2.erode(lit, disc(3))), cv2.GaussianBlur(sure.astype(np.float32), (0, 0), 1.2))
if X: h = np.load(D.replace('crossed', 'floor') + 'alpha.npy'); a = a * cv2.GaussianBlur((cv2.dilate(h, disc(5)) > 100).astype(np.float32), (0, 0), 1.)
np.save(D + 'alpha.npy', (a * 255 + .5).astype(np.uint8))
f = cv2.resize(a.astype(np.float32), (W // 4, H // 4), interpolation=cv2.INTER_AREA); np.save(D + 'mask4.npy', (f > .5).astype(np.float32)); np.save(D + 'body4.npy', body)
ys, xs = np.flatnonzero((f > .5).any(1)) * 4, np.flatnonzero((f > .5).any(0)) * 4
print('animal %.2f %% of the frame, box x %d %d y %d %d' % (100 * (a > .5).mean(), xs[0], xs[-1] + 4, ys[0], ys[-1] + 4))

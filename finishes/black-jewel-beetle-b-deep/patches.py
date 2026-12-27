"""The merge's flat green patches on the shield, laid to the light and colour of the shell round them. Nothing is painted: a patch keeps its
own fine detail, only the smooth light under it is exchanged for the mean of the untouched shell near by. Toned, not drawn. On another
merge than the chosen one less is asked of a place that the chosen picture toned, and a patch is made darker only."""
import cv2, numpy as np
from place import D, kept
from hand import SHIELD_ALL, SHELL_NEAR
from grade import haze, norm, g, ss, disc
DN = 14848.
M = np.load(D + 'pink-off.npy', mmap_mode='r'); np.save(D + 'clean-deep.npy', M); m = np.load(D + 'clean-deep.npy', mmap_mode='r+')
s = np.zeros((2376, 1584), np.uint8); cv2.fillPoly(s, [np.array(SHIELD_ALL, np.int32)], 1)
ys, xs = np.nonzero(s); y0, y1, x0, x1 = ys.min() * 4, ys.max() * 4 + 4, xs.min() * 4, xs.max() * 4 + 4
s = cv2.resize(s[y0 // 4:y1 // 4, x0 // 4:x1 // 4], (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR).astype(np.float32); s = g(s, 6)
v = np.asarray(m[y0:y1, x0:x1]).astype(np.float32) * np.float32(DN); h = haze(v, np.float32(1.)); n = norm(h); l = np.log2(n + 3)
rough = g(np.abs(l - g(l, 2.5)), 5); r = np.stack([g(h[..., i], 2) for i in range(3)], -1)
p = (1 - ss(rough, .07, .16)) * ss(r[..., 1] / np.maximum(r[..., 0], 1.5), 1.5, 2.1) * ss(r[..., 1], 4, 9) * (n < 200) * s
LAID = kept('laid.png')                                                                                        # there on another merge than the one the hand looked at
was = (cv2.dilate((cv2.imread(LAID, 0)[y0:y1, x0:x1] > 0).astype(np.uint8), disc(3)) > 0) if LAID else np.zeros(p.shape, bool)      # where the chosen picture had a patch, less is asked of what is left of it
p = ((p > .4) | (was & ((p > .03) | (g((1 - ss(rough, .2, .4)) * ss(r[..., 1] / np.maximum(r[..., 0], 1.5), 1.5, 2.1) * ss(r[..., 1], 4, 9) * (n < 200) * s, 2) > .4)))).astype(np.uint8); p = cv2.morphologyEx(p, cv2.MORPH_OPEN, disc(3)); p = cv2.morphologyEx(p, cv2.MORPH_CLOSE, disc(4))
pits = (g(n, 6) > 90).astype(np.uint8)                                                                      # a pit is never shell to borrow from
a = np.clip(g(cv2.dilate(p, disc(5)).astype(np.float32), 3), 0, 1) * (1 - np.clip(g((g(n, 2) > 120).astype(np.float32), 2), 0, 1)); w = ((cv2.dilate(p, disc(12)) == 0) & (cv2.dilate(pits, disc(6)) == 0)).astype(np.float32) * s
def small(x): return cv2.resize(x, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
q, wq = small(np.minimum(v, 150) * w[..., None]), small(w); S = np.zeros_like(q); left = np.ones_like(wq)
for k in SHELL_NEAR:                                                                                         # near shell first, farther only where there is none
    d = g(wq, k); t = left * ss(d, .02, .15); S += t[..., None] * np.stack([g(q[..., i], k) for i in range(3)], -1) / np.maximum(d, 1e-4)[..., None]; left = left * (1 - ss(d, .02, .15))
S = cv2.resize(S, (v.shape[1], v.shape[0]), interpolation=cv2.INTER_LINEAR); a = a * (1 - cv2.resize(left, (v.shape[1], v.shape[0])))
f = np.maximum(p.astype(np.float32), 1e-3); low = np.stack([g(np.minimum(v[..., i], 90) * f, 6) for i in range(3)], -1) / g(f, 6)[..., None]
if LAID: a = a * (1 - ss(norm(S) / np.maximum(norm(low), .5), 1., 1.25))                                         # a patch is laid down, never up: where drawing has come back the mean of the shell is lighter, and the lay would draw a pale blot
out = np.maximum(v + (S - low) * a[..., None], 0); no, ns = norm(out), np.maximum(norm(S), .5)                # where only skin is left, the shell's own hue
k = (a * (1 - ss(no / ns, 1.4, 2.4)))[..., None]; out = out * (1 - k) + S * (np.maximum(no, .6 * ns) / ns)[..., None] * k
m[y0:y1, x0:x1] = out / np.float32(DN); m.flush()
L = np.zeros(m.shape[:2], np.uint8); L[y0:y1, x0:x1] = (a > .3) * 255; cv2.imwrite(D + 'laid.png', L); said = '%d px laid in full' % (L > 0).sum()
if LAID:
    s_ = cv2.connectedComponentsWithStats((L & (cv2.dilate((cv2.imread(LAID, 0) > 0).astype(np.uint8), disc(3)) == 0) * np.uint8(255)))[2]
    said += ', %d patches of 60 px or more among them where the chosen picture had none' % (s_[1:, 4] >= 60).sum()
L[y0:y1, x0:x1] = (a > 0) | (v < 0).any(-1); np.save(D + 'laid-patches.npy', L); print(said)          # what lay under black in the shape's box is black now: named, though nothing shows

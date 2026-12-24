"""The points of points.py that the rule halves: who is right, by the raws?   python -B points-raw.py <tag> <scan folder> <default> <rule> <arm> ...
Half-size green from the captured plane of most contrast (one plane for the patch: that of the point) against the master's green mix fitted on the default's mid-tones.
Per point, a patch of 9 x 9 half px: E = rms of (band of the master - band of the raws) over the raws' band; band 0.7 to 4 half px."""
import sys

import cv2
import numpy as np
import tifffile

tag, sc, *fs = sys.argv[1:]
H, W = 3168, 4752
G = lambda v, q: cv2.GaussianBlur(v, (0, 0), q)  # noqa: E731
r = np.load(sc + '/refc.npy', mmap_mode='r')
r = np.array(r if r.ndim == 2 else r[1], np.float32) * 15872
full, half, A = [], [], None
for f in fs:
    m = tifffile.memmap(f, mode='r')
    g = np.asarray(m[..., 1], np.float32) * 15872
    if not full:
        s = G(g, 4)
    if len(full) < 2:
        full.append(G(g, .7) - G(g, 4))
    v = np.empty((H, W, 3), np.float32)
    for y in range(0, H, 288):
        v[y:y + 288] = np.asarray(m[2 * y:2 * (y + 288), :, :3], np.float32).reshape(288, 2, W, 2, 3).mean((1, 3))
    if A is None:
        q, t = v[::8, ::8].reshape(-1, 3), r[::8, ::8].ravel() / 15872
        k = (t > .002) & (t < .3)
        A = np.linalg.lstsq(q[k] / t[k, None], np.ones(k.sum()), rcond=None)[0]
    half.append(v @ A.astype(np.float32) * 15872)
h, o = full
k = (h == cv2.dilate(h, np.ones((9, 9)))) & (h > 12 * np.sqrt(.202 * s.clip(0) + .9)) & (h > .15 * s) & (s > 0)
B = lambda v: G(v, .7) - G(v, 4)  # noqa: E731
br = B(r)
bx = lambda v: cv2.blur(v, (9, 9))  # noqa: E731
n = np.sqrt(bx(br * br)) + 1e-6
E = [np.sqrt(bx((B(v) - br) ** 2)) / n for v in half]
pk = [cv2.dilate(B(v), np.ones((3, 3))) / np.maximum(cv2.dilate(br, np.ones((3, 3))), 1e-3) for v in half]
for name, q in (('all points', k), ('halved by the rule', k & (o < .5 * h))):
    y, x = (v // 2 for v in np.nonzero(q))
    print('%s %-20s %6d | E median (default, rule, arms): %s | height over the raws\': %s | nearer the raws than the default by 0.1: %s; further: %s' % (
        tag, name, len(y), ' '.join('%.2f' % np.median(e[y, x]) for e in E), ' '.join('%.2f' % np.median(p[y, x]) for p in pk),
        ' '.join('%d' % (E[0][y, x] - e[y, x] > .1).sum() for e in E[1:]), ' '.join('%d' % (e[y, x] - E[0][y, x] > .1).sum() for e in E[1:])))

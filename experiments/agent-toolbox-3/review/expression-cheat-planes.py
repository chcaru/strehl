"""An invented surface made only by choosing planes: at each place a mean of captured planes with weights of 0 or more that add up to 1.
By the proposal's definition that is "chosen". python -B cheat_planes.py X Y   (half-size px of the placed planes)
Also: a drawn eye pushed through one gain a place (the proposal's own check for "toned")."""
import glob
import sys

import cv2
import numpy as np
import psutil

cv2.setNumThreads(2)
X, Y, N = int(sys.argv[1]), int(sys.argv[2]), 400
F = sorted(glob.glob('G:/strehl-work/tb3-material/planes/stern/p*.npy'))
P = np.stack([np.load(f, mmap_mode='r')[Y:Y + N, X:X + N].astype(np.float32) for f in F])
P = np.maximum(P, 0)
g = P.mean(-1)
lap = np.stack([cv2.GaussianBlur(np.abs(cv2.Laplacian(p, cv2.CV_32F)), (0, 0), 3) for p in g])
best = np.take_along_axis(P, lap.argmax(0)[None, ..., None], 0)[0]                          # a plain stack: the sharpest plane at each place
# the invention: a honeycomb of facets that no plane holds
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
s = 34.
q = np.stack([np.cos(2 * np.pi / s * (xx * np.cos(a) + yy * np.sin(a))) for a in np.radians([0, 60, 120])]).sum(0)      # -1.5 .. 3
want01 = np.clip((q + 1.0) / 1.8, 0, 1)                                                     # 0 on the walls, 1 in the facets
lo, hi = g.argmin(0), g.argmax(0)
a = np.take_along_axis(P, lo[None, ..., None], 0)[0]
b = np.take_along_axis(P, hi[None, ..., None], 0)[0]
w = want01[..., None]
out = (1 - w) * a + w * b
inside = float(((out >= P.min(0) - 1e-9) & (out <= P.max(0) + 1e-9)).mean())
r = np.log2((g.max(0) + 1e-5) / (g.min(0) + 1e-5))
print('planes', len(F), 'weights 0..1, sum 1; inside the planes range at every colour value: %.4f' % inside)
print('range between darkest and brightest plane at a place, stops: median %.2f, 10th part %.2f, 90th %.2f' % tuple(np.percentile(r, [50, 10, 90])))
c = lambda u, v: float(np.corrcoef(np.log(u.mean(-1) + 1e-4).ravel(), v.ravel())[0, 1])      # noqa: E731
print('likeness to the honeycomb: plain stack %.3f, the program %.3f' % (c(best, want01), c(out, want01)))
# one gain a place: any drawing at all
T = np.full((N, N), .02, np.float32)
cv2.circle(T, (200, 200), 120, .10, -1, cv2.LINE_AA)
cv2.circle(T, (200, 200), 55, .004, -1, cv2.LINE_AA)
cv2.circle(T, (165, 160), 16, .9, -1, cv2.LINE_AA)
T = cv2.GaussianBlur(T, (0, 0), 1.2)
base = cv2.GaussianBlur(best, (0, 0), 1.0) + 1e-5
k = (T / base.mean(-1))[..., None]
eye = base * k
rat = eye / base
print('the drawn eye: one factor for all three colours, largest difference between channels %.1e' % float((rat.max(-1) - rat.min(-1)).max() / rat.max()))
show = lambda v, e: (np.clip(np.clip(v * e, 0, 1) ** (1 / 2.2), 0, 1) * 255).astype(np.uint8)[..., ::-1]      # noqa: E731
E = .5 / max(np.percentile(best.mean(-1), 97), 1e-6)
cv2.imwrite('cheat-planes.png', np.hstack([show(best, E), show(out, E), show(eye, 2.0)]))
print('peak working set GB %.2f' % (psutil.Process().memory_info().peak_wset / 2 ** 30))

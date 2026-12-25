"""The third place by the plan's rule: on the beetle's kept window, in plane 99, the 64 px box with the most sites near a clipped sample that lie over 4 noises off the long exposure alone.
Prints its middle, upright; the engine's own count is then made there with join.py."""
import sys

import numpy as np

sys.argv = ['lines.py', 'wbeetle', '99']
import contextlib
import io
with contextlib.redirect_stdout(io.StringIO()):
    import lines as L

bad = np.zeros((L.H * 8, L.W * 2), np.int32)
for p, (dx, dy, c) in enumerate(L.SITES):
    near, a, b = L.strips('off', 'near', p, 'u1'), L.strips('off', 'joined', p), L.strips('off', 'base', p)
    bad[dy::2, dx::2] += (near % 2 == 1) & (a < b - 4 * np.sqrt(1.78 + .404 * np.maximum(b, 0)))
up = np.rot90(bad)[2560:2560 + 2592, 3072:3072 + 2592]
box = up[:2592 // 64 * 64, :2592 // 64 * 64].reshape(-1, 64, 2592 // 64, 64).sum((1, 3))
for k in np.argsort(-box.ravel())[:4]:
    r, c = np.unravel_index(k, box.shape)
    print('middle %d,%d: %d sites' % (3072 + 64 * c + 32, 2560 + 64 * r + 32, box[r, c]))

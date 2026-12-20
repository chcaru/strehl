"""qf-review-depthwin: the smoothest lit tenth of tiles (audit.py's definition) whose finest band rises most.

    python -I smoothtiles.py <audit tiles.npz> [n]
"""
import sys

import numpy as np

T = 64
z = np.load(sys.argv[1])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 15
mt, b1t, b1a = z['mt'], z['b1t'], z['b1a']
lit = mt > 0.01
rel = np.where(lit, b1t / np.maximum(mt, 1e-9), np.inf)
smooth = lit & (rel <= np.percentile(rel[lit], 10))
r1 = b1a / np.maximum(b1t, 1e-12)
v = np.where(smooth, r1, -1)
order = np.argsort(v, axis=None)[::-1]
print('smooth tiles %d; ratio over 1.5: %d, over 2: %d' % (smooth.sum(), int((v > 1.5).sum()), int((v > 2).sum())))
for o in order[:n]:
    y, x = np.unravel_index(o, v.shape)
    print('  (%d, %d): band-1 ratio %.2f, today mean %.4f, today band-1 rms %.5f' % (x * T, y * T, v[y, x], mt[y, x],
                                                                                  b1t[y, x]))

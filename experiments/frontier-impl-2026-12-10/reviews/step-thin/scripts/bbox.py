"""Subject bounding box of a review master (green over 2 % of its 99.5th percentile, 2 % of tiles), with a margin."""
import sys

import numpy as np

m = np.load(sys.argv[1], mmap_mode='r')
g = np.asarray(m[::16, ::16, 1], np.float32)
t = np.percentile(g, 99.5) * 0.02
ys, xs = np.nonzero(g > t)
y0, y1 = np.percentile(ys, [0.5, 99.5]) * 16
x0, x1 = np.percentile(xs, [0.5, 99.5]) * 16
pad = 256
H, W = m.shape[:2]
y0, x0 = max(0, int(y0) - pad) // 64 * 64, max(0, int(x0) - pad) // 64 * 64
y1, x1 = min(H, int(y1) + pad), min(W, int(x1) + pad)
print('%d,%d,%d,%d' % (y0, x0, y1 - y0, x1 - x0), 'of', H, W, 'fraction %.2f' % ((y1 - y0) * (x1 - x0) / (H * W)))

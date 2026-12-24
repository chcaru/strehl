"""Where does the probe's own fold of the close-up differ from the device's planes, and at what scale?

    python -B close-where.py <file written by front-probe's fifth argument> <w> <h>

Three candidates, each with its own sign: (a) the crop's edge (the device folded the whole picture, the probe replicates the crop's border): the error grows towards the edge and is smooth;
(b) other sums or another gate at some places: the error is local and rough; (c) rounding: it follows the light. Printed: the error by distance to the nearest edge, the share of its
energy that survives a blur of 64 merge px, and its correlation with the light."""
import sys

import numpy as np
from scipy.ndimage import uniform_filter

p, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
a, b = (np.fromfile(q, np.float32).reshape(4, h, w).astype(np.float64) for q in (p, p + '.dev'))
d = a - b
y, x = np.mgrid[:h, :w]
edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
print('site offsets (mean of d):', ' '.join('%.3f' % v.mean() for v in d))
for lo, hi in ((0, 32), (32, 64), (64, 128), (128, 192), (192, 256), (256, 320), (320, 384), (384, 448)):
    m = (edge >= lo) & (edge < hi)
    if m.any():
        e = np.abs(d[:, m])
        print('edge %3d to %3d: median %7.3f  99 %% %8.3f  most %8.2f DN   over 1 DN %6.2f %%' % (lo, hi, np.median(e), np.percentile(e, 99), e.max(), 100 * (e > 1).mean()))
i = np.s_[192:h - 192, 192:w - 192]
s = np.stack([uniform_filter(v, 65) for v in d])
print('inner part: energy left after a 65 px mean: %.3f' % ((s[(slice(None),) + i] ** 2).sum() / (d[(slice(None),) + i] ** 2).sum()))
print('correlation of |d| with light: %.3f' % np.corrcoef(np.abs(d[(slice(None),) + i]).ravel(), b[(slice(None),) + i].ravel())[0, 1])
print('coarse map of the mean error, 14 x 14 cells of %d px, DN (site 0):' % (w // 14))
g = d[0][:h // 14 * 14, :w // 14 * 14].reshape(14, h // 14, 14, w // 14).mean((1, 3))
for r in g:
    print(' '.join('%6.2f' % v for v in r))

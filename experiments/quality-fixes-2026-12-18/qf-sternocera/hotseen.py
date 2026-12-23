"""Item 4: what the hot-site switch changes in the finished picture, and whether the sites it missed show there.

    python hotseen.py BASE.tiff HOT.tiff OUT-PREFIX X,Y [X,Y ...]      X, Y: missed sites, as shot

Cells of 120 px, drawn three times as large; baseline above, switch below."""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as nd

B, G = (np.array(tifffile.memmap(f)) for f in sys.argv[1:3])
d = np.abs(B - G).max(-1)
rel = d / np.maximum(B.max(-1), .002)
q = (rel > .05) & (d > .001)
print('px changed by over 5 %% and 0.001: %d' % q.sum())
for n, (r0, r1, c0, c1) in {'left mirror': (1700, 2600, 3200, 4500), 'right mirror': (4300, 5150, 4100, 5100)}.items():
    w = d[r0:r1, c0:c1]
    i = w.argmax()
    print(n, 'changed px', int(q[r0:r1, c0:c1].sum()), 'largest change', (G - B)[r0:r1, c0:c1].reshape(-1, 3)[i].round(2), 'where the baseline has', B[r0:r1, c0:c1].reshape(-1, 3)[i].round(2))
lab, n = nd.label(nd.binary_dilation(q, iterations=3))
z = nd.sum(d * q, lab, range(1, n + 1))
o = np.argsort(-z)[:4]
at = [(int(x), int(y)) for y, x in nd.center_of_mass(q, lab, list(o + 1))]
print(n, 'pieces; the four largest at', at)


def pair(x, y, s=120):
    y0, x0 = max(0, y - s // 2), max(0, x - s // 2)
    p = [np.kron(v[y0:y0 + s, x0:x0 + s], np.ones((3, 3, 1))) for v in (B, G)]
    w = np.percentile(p[0], 99.2)
    return np.vstack([np.pad((np.clip(v / w, 0, 1) ** (1 / 2.2) * 255 + .5).astype('u1'), ((0, 6), (0, 6), (0, 0)), constant_values=128) for v in p])


Image.fromarray(np.hstack([pair(*a) for a in at])).save(sys.argv[3] + '-changed.png')
Image.fromarray(np.hstack([pair(*map(int, a.split(','))) for a in sys.argv[4:]])).save(sys.argv[3] + '-missed.png')

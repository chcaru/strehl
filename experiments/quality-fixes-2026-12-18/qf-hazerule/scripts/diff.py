"""Difference pictures of Stage 0b, for the eye: do lines follow the contours of M?   python -B diff.py <folder of run0b> <arm> [<exact arm>]

For each crop the two windows of 384 x 384 level-0 px (one is 2 x 2 picture px, no resampling) where the arm is furthest from the exact rule in held dark
blocks. Panels: exact, arm, their difference. The first two share one transform (square root, white at the window's 99.5 % in the exact rule). The
difference is in units of the default's noise there: grey is none, black and white are 2 sigma. A file per window, places in the name (picture px).
"""
import pathlib
import sys

import cv2
import numpy as np

out, name = pathlib.Path(sys.argv[1]), sys.argv[2]
exact = sys.argv[3] if len(sys.argv) > 3 else 'exact ' + ('2-4' if '2-4' in name else '2-base')
load = lambda r, n: np.load(out / ('r%d-%s.npy' % (r, n.replace(' ', '_').replace(',', ''))))  # noqa: E731
for r in (0, 1, 2):
    f = out / ('r%d-main.npz' % r)
    z = np.load(f if f.exists() else out / ('r%d-all.npz' % r))
    a, b = load(r, exact), load(r, name)
    q = np.where(z['held'], z['d ' + name] / np.maximum(z['sig'], 1e-6), 0)
    n = min(24, *q.shape)
    c = cv2.boxFilter(np.minimum(q, 5).astype(np.float64), -1, (n, n), anchor=(0, 0), normalize=False, borderType=cv2.BORDER_CONSTANT)[:q.shape[0] - n + 1, :q.shape[1] - n + 1]
    for i in range(2):
        y, x = np.unravel_index(np.argmax(c), c.shape)
        if c[y, x] <= 0:
            break
        s = np.s_[16 * y:16 * (y + n), 16 * x:16 * (x + n)]
        top = np.percentile(a[s], 99.5)
        sig = np.repeat(np.repeat(np.maximum(z['sig'][y:y + n, x:x + n], 1e-6), 16, 0), 16, 1)
        p = [255 * np.sqrt(np.clip(v[s] / top, 0, 1)) for v in (a, b)] + [np.clip(127.5 + 63.75 * (b[s] - a[s]) / sig, 0, 255)]
        t = out / ('diff_%s_r%d_x%d_y%d.png' % (name.replace(' ', '_').replace(',', ''), r, z['bx'][y, x], z['by'][y, x]))
        cv2.imwrite(str(t), np.hstack([np.pad(v, ((0, 0), (0, 8)), constant_values=255) for v in p]).astype(np.uint8))
        print(t.name, 'blocks over half the noise in the window: %d of %d held' % ((q[y:y + n, x:x + n] > .5).sum(), z['held'][y:y + n, x:x + n].sum()))
        c[max(0, y - n):y + n, max(0, x - n):x + n] = 0

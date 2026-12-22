"""Native crops of the fold's own result, arms side by side, one display transform for all.

    python show.py <rect> <x> <y> <w> <h> <gain> <out png> <name=file.f32> [...]      (picture px)
A file holds the twelve finished site planes of the rectangle: each colour has a value at all four sites, so they are the full-size picture before the
restoration. One 3 x 3 matrix takes them to the master's colours, fitted on the default finish against the default master in this rectangle. Then the
hunt's view (view.py): light in units of 203 nits x gain, bent above one half, sRGB curve. No arm has its own scale.
"""
import pathlib
import sys

import numpy as np
import tifffile

import blocks as B  # noqa: F401  (its path to the hunt's view.py)
import fold as F
import view as V

r = int(sys.argv[1])
x, y, w, h = (int(v) for v in sys.argv[2:6])
gain, out = float(sys.argv[6]), pathlib.Path(sys.argv[7])
rx, ry, rw, rh = F.RECTS[r]


def full(p):
    a = np.fromfile(p, np.float32).reshape(12, rh, rw)
    o = np.zeros((2 * rh, 2 * rw, 3), np.float32)
    for c, n in enumerate('rgb'):
        for s, (dx, dy) in zip(F.SLOTS[n], ((0, 0), (1, 0), (0, 1), (1, 1))):
            o[dy::2, dx::2, c] = a[s]
    return o


m = tifffile.memmap(B.K.MAS, mode='r')
dev = full(F.D / ('finish%d-r%d.f32' % (F.last()[1], r)))
M = np.asarray(m[2 * ry:2 * (ry + rh), 2 * rx:2 * (rx + rw), :3], np.float32)
half = lambda v: v.reshape(rh, 2, rw, 2, 3).mean((1, 3)).reshape(-1, 3)  # noqa: E731
a, b = half(dev), half(M)
ok = (a.max(1) < 4000) & (a.min(1) > 5)
A = np.linalg.lstsq(a[ok][::7], b[ok][::7], rcond=None)[0]
e = a[ok][::7] @ A - b[ok][::7]
print('matrix fit: median error %.1f %% of the light' % (100 * np.median(np.abs(e).max(1) / np.maximum(b[ok][::7].max(1), 1e-6))))
t = []
for q in sys.argv[8:]:
    n, p = q.split('=')
    v = full(p)[y - 2 * ry:y - 2 * ry + h, x - 2 * rx:x - 2 * rx + w] @ A
    print('%-24s light median %.5f, 1 %% %.5f, at or under zero %d px' % (n, np.median(v[..., 1]), np.percentile(v[..., 1], 1), (v[..., 1] <= 0).sum()))
    t.append(np.pad(V.show(v * 203, gain), ((0, 0), (0, 6), (0, 0)), constant_values=110))
out.parent.mkdir(parents=True, exist_ok=True)
V.save(np.concatenate(t, 1)[:, :-6], out)
print(out)

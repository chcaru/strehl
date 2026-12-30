"""Where the first try missed its lines. It reads and judges nothing: no line, mask or picture is changed by it.

    python -B where-it-missed.py PLACE.npz W-2.npy scarab-S1.tif"""
import inspect
import sys

import numpy as np
import tifffile

import checks as c

p = c.Place('scarab', sys.argv[1])
x, y, w, h = p.box
X = x + c.FRAME['scarab']
W = np.array(np.load(sys.argv[2], mmap_mode='r')[y:y + h, x:x + w])
got, f = tifffile.imread(sys.argv[3])[y:y + h, X:X + w], p.sixteen['final'].astype(float)
page = np.where(p.A[..., None], np.rint(f + p.R[..., None] * (W - f)), f).astype(np.uint16)
by = np.abs(np.int64(got) - page).max(-1) / 257
print('px off final + R * (W - final), by R:', {float(r): f'{int(((by > 0) & p.A & (p.R == r)).sum())} of {int((p.A & (p.R == r)).sum())}' for r in np.unique(p.R[p.A])}, '; the most', round(float(by.max()), 1), 'steps; over 1:', int((by > 1).sum()), '; over 10:', int((by > 10).sum()))
steps = lambda v, a, b, k: round(c.high(np.float32(v) / 257, a, b, k), 1)       # noqa: E731
for a, b, k in c.small_lights(p):
    print('line 2:', a + X, b + y, 'rgb'[k], 'R', float(p.R[b, a]), 'height in O, W, S1, the final:', [steps(v, a, b, k) for v in (p.sixteen['open'], W, got, p.sixteen['final'])])
box = c._box(p)
oy, ox = box[0].start, box[1].start
exec(inspect.getsource(c.failing_5).replace('return int(size.max(initial=0)), len(s)', 'return left, int(size.max(initial=0))'), c.__dict__)      # the same function, giving back the sides that it counts
v = np.float32(got) / 257
left, longest = c.failing_5(p, v)
print('line 5: sides that are not excused', len(left), ', the longest chain', longest, ', x, y, R, E:', [(int(j + ox + X), int(i + oy + y), float(p.R[i + oy, j + ox]), round(float(p.E[i + oy, j + ox]), 2)) for i, j, _ in left])
new, old, one, two = (np.uint8(np.clip(q[box], 0, 255) + .5) for q in (v, p.final, p.one, p.two))
mine, was = ([s for refs in ([one], [one, two]) for s in c._search(np.float32(q), np.float32(one), [np.float32(r) for r in refs], p.A[box])] for q in (new, old))
for s, step in mine:
    i, j, _ = s[step.argmax()]
    near = [len(q) for q, _ in was if np.hypot(q[:, 0] - i, q[:, 1] - j).min() <= 2]
    if not any(len(s) <= n for n in near):
        print('line 4, more than the final:', int(j + ox + X), int(i + oy + y), len(s), 'sides, R', float(p.R[i + oy, j + ox]), 'E', round(float(p.E[i + oy, j + ox]), 2), '; the final has there', near)

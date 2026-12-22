"""False colour at bright things: parts of deep blue or magenta, 4 picture px or more, that the captured sharp planes do not show within 2 px.

    python colour.py <name> [...]        arms/r<0|1>-<name>.f32; `default` for today's count
Colours are the master's, by show.py's matrix (one fit a crop, on the default). Deep blue: B over 0.01 of white and over 2.5 times R and G. Magenta: R and B over 0.01
and over 2 times G. This is this lane's rule, not the depth-window review's, so its counts do not compare with theirs. `new` counts parts not in the default either.
Can be fooled: a captured plane is chosen by block, so a true colour from another depth in the block counts as false, in the default as well.
"""
import sys

import cv2
import numpy as np
import tifffile

import blocks as B
import fold as F

A = 'C:/strehl-scratch/impl/qf-haze/arms/'
m = tifffile.memmap(B.K.MAS, mode='r')


def full(p, w, h):
    a = np.memmap(p, np.float32, 'r', shape=(12, h, w))
    o = np.zeros((2 * h, 2 * w, 3), np.float32)
    for c, n in enumerate('rgb'):
        for s, (dx, dy) in zip(F.SLOTS[n], ((0, 0), (1, 0), (0, 1), (1, 1))):
            o[dy::2, dx::2, c] = a[s]
    return o


def flags(v):
    r, g, b = v[..., 0], v[..., 1], v[..., 2]
    return {'blue': (b > .01) & (b > 2.5 * r) & (b > 2.5 * g), 'magenta': (r > .01) & (b > .01) & (r > 2 * g) & (b > 2 * g)}


def parts(k):
    k = k.copy()
    k[:384 if CUT else 0] = 0
    k[-384:], k[:, :384], k[:, -384:] = 0, 0, 0
    n, _, st, ce = cv2.connectedComponentsWithStats(k.astype(np.uint8), connectivity=8)
    a = st[1:, 4]
    i = int(a.argmax()) if len(a) else -1
    return int((a >= 4).sum()), (int(a[i]), tuple(int(q) for q in ce[1 + i])) if len(a) else (0, None)


ell = np.ones((5, 5), np.uint8)
grow = lambda k: cv2.dilate(k.astype(np.uint8), ell) > 0  # noqa: E731
for r in (0, 1):
    x, y, w, h = F.RECTS[r]
    CUT = y > 0
    d = full(A + 'r%d-default.f32' % r, w, h)
    half = lambda v: v.reshape(h, 2, w, 2, 3).mean((1, 3)).reshape(-1, 3)  # noqa: E731
    a, b = half(d), half(np.asarray(m[2 * y:2 * (y + h), 2 * x:2 * (x + w), :3], np.float32))
    ok = (a.max(1) < 4000) & (a.min(1) > 5)
    M = np.linalg.lstsq(a[ok][::7], b[ok][::7], rcond=None)[0].astype(np.float32)
    cap = {k: grow(v) for k, v in flags(full(A + 'r%d-sharp.f32' % r, w, h) @ M).items()}
    base = flags(d @ M)
    for n in sys.argv[1:]:
        f = flags(full(A + 'r%d-%s.f32' % (r, n), w, h) @ M)
        o = []
        for k in ('blue', 'magenta'):
            t = f[k] & ~cap[k]
            c, (big, at) = parts(t)
            nc, (nb, nat) = parts(t & ~grow(base[k]))
            o.append('%s false %3d (largest %3d), new %3d (largest %3d at %s)' % (k, c, big, nc, nb, None if nat is None else (2 * x + nat[0], 2 * y + nat[1])))
        print('r%d %-12s %s' % (r, n, ' | '.join(o)), flush=True)

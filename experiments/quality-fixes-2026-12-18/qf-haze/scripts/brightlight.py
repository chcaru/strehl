"""Light of bright things (default green over 2000 DN, on the animal) over the captured sharp planes' there, r0 and r1:  python brightlight.py <name> [...]"""
import sys

import numpy as np

import fold as F

A = 'C:/strehl-scratch/impl/qf-haze/arms/r%d-%s.f32'


def green(r, n):
    _, _, w, h = F.RECTS[r]
    m = np.memmap(A % (r, n), np.float32, 'r', shape=(12, h, w))
    return (sum(np.array(m[i]) for i in F.SLOTS['g']) / 4)[192:-192, 192:-192] if r == 0 else (sum(np.array(m[i]) for i in F.SLOTS['g']) / 4)[:-192, 192:-192]


for r in (0, 1):
    c = green(r, 'sharp')
    k = green(r, 'default') > 2000
    print('r%d %d px: %s' % (r, k.sum(), '  '.join('%s %.3f' % (n, green(r, n)[k].sum() / c[k].sum()) for n in sys.argv[1:])))

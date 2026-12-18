"""Colour profile across both edges of a thin bright structure, in a linear master (BT.709, float TIFF).

  python -I edgeprof.py <master.tiff> <x0> <x1> <y0> <y1>

Averages rows y0..y1 over x0..x1 and prints R, G, B and R/G, B/G per column, then for each edge (the first
rising and the last falling crossing of half the peak green) the per-channel light at 1-3 px and 4-8 px outside
over the light at 1-3 px inside, relative to green. Axial colour makes both edges' spill excess the same sign;
lateral colour (a channel displaced across the structure) makes them opposite; a 1 px chroma smoothing
(colour carry, sigma 1 px) cannot reach 4-8 px (a Gaussian of sigma 1 holds 3e-5 of its weight beyond 4 px).
"""
import sys

import numpy as np
import tifffile

p = sys.argv[1]
x0, x1, y0, y1 = (int(v) for v in sys.argv[2:6])
a = np.asarray(tifffile.memmap(p)[y0:y1, x0:x1]).astype(np.float64).mean(axis=0)
g = a[:, 1]
half = g.max() / 2
above = np.nonzero(g > half)[0]
left, right = int(above[0]), int(above[-1])
print('columns %d..%d, rows %d..%d; green peak %.4f; edges at x=%d and x=%d' % (x0, x1, y0, y1, g.max(),
                                                                                 x0 + left, x0 + right))
for i in range(len(g)):
    r, gg, b = a[i]
    print('x %5d  R %.4f G %.4f B %.4f  R/G %.2f B/G %.2f' % (x0 + i, r, gg, b, r / max(gg, 1e-9), b / max(gg, 1e-9)))


def spill(inside, outside):
    i = a[inside].mean(axis=0)
    o = a[outside].mean(axis=0)
    rr = o / np.maximum(i, 1e-12)
    return rr[0] / rr[1], rr[2] / rr[1]


for name, edge, sign in (('left edge (faces -x)', left, -1), ('right edge (faces +x)', right, +1)):
    ins = [edge - sign * k for k in (1, 2, 3)]
    near = [edge + sign * k for k in (1, 2, 3)]
    far = [edge + sign * k for k in range(4, 9)]
    if min(ins + near + far) < 0 or max(ins + near + far) >= len(g):
        print(name, 'too close to the crop border')
        continue
    print('%s: 1-3 px outside red/green %.2f blue/green %.2f; 4-8 px outside red/green %.2f blue/green %.2f' % (
        (name,) + spill(ins, near) + spill(ins, far)))

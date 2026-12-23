"""Item 3, second reading: band rms (finer.py's band, green, by the median absolute deviation) of the finished ten-plane stacks where there is no structure.

    python armsflat.py T1 T2 T3 BODY.npy

Ground: 64 px cells outside the outline. Skin: cells of the lower wing case, sorted by their band rms in the ten-second arm: the flattest tenth, and the next.
The ten-second arm is divided by the ratio of light. Chosen by the ten-second arm, so the choice favours it; the same choice by the third arm is the control."""
import sys

import numpy as np
import tifffile

import finer as fp

m = [np.array(tifffile.memmap(f)[..., 1]) for f in sys.argv[1:4]]
r = np.median(m[1][4096:5120, 768:2816]) / np.median(m[0][4096:5120, 768:2816])
m[1] = m[1] / r
b = np.load(sys.argv[4])
H, V = 99, 148
cell = lambda v: v[:H * 64, :V * 64].reshape(H, 64, V, 64).swapaxes(1, 2).reshape(H * V, -1)      # noqa: E731
q = [1.4826 * np.median(np.abs(cell(fp.band(v))), 1) for v in m]
lv = np.median(cell(m[0]), 1)
ins = cell(np.kron(b, np.ones((8, 8), bool))).mean(1)
g = ins == 0
yy, xx = np.divmod(np.arange(H * V), V)
skin = (ins == 1) & (yy * 64 > 3700) & (xx * 64 < 4000)
print('ratio of light %.3f' % r)
f = lambda k: ['%.3g' % np.median(v[k]) for v in q] + ['2.5 s over 10 s: %.2f' % (np.median((q[0] + q[2])[k] / 2 / q[1][k])), 'level %.3g' % np.median(lv[k])]      # noqa: E731
print('ground', g.sum(), f(g))
for name, by in (('chosen by the 10 s arm', q[1]), ('chosen by the third arm', q[2])):
    t = np.where(skin)[0]
    t = t[np.argsort(by[t])]
    for a, z in ((0, .1), (.1, .3), (.3, .6), (.6, 1)):
        k = t[int(a * len(t)):int(z * len(t))]
        print('skin', name, '%.1f to %.1f' % (a, z), len(k), f(k))

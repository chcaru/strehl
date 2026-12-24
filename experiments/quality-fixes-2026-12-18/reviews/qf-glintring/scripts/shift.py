"""Which way each of the four shots of a pixel-shift group is moved, from the pictures themselves.
A scene point seen at sensor (y, x) in shot 1 is seen at (y + dy, x + dx) in shot k. Found by the least green residual on G sites after the shift."""
import json
import pathlib
import sys

import numpy as np

import truth as T

cap = pathlib.Path(sys.argv[1])
first = int(sys.argv[2])
f = [T.mosaic(next(cap.glob('frame-%06d.ARW*' % (first + k)))) for k in range(4)]
print([round(float(a.mean()), 1) for a in f])
g0 = f[0]
s = np.s_[2000:4000, 3000:6000]
yy, xx = np.mgrid[2000:4000, 3000:6000]
green = (yy + xx) % 2 == 1
for k in range(4):
    r = {}
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            b = np.roll(f[k], (-dy, -dx), (0, 1))[s]
            # the colour that shot k has at the scene point: same colour as shot 1 where the parity agrees
            same = green if (dy + dx) % 2 == 0 else None
            if (dy + dx) % 2 == 0:
                w = green
                r[dy, dx] = float(np.median(np.abs(b - g0[s])[w] / np.sqrt(np.maximum(g0[s][w], 1) + 10)))
            else:
                # green of k falls on red or blue of shot 1: compare with shot 1's mean of the four green neighbours there
                w = ~green
                n = (np.roll(g0, 1, 0) + np.roll(g0, -1, 0) + np.roll(g0, 1, 1) + np.roll(g0, -1, 1))[s] / 4
                r[dy, dx] = float(np.median(np.abs(b - n)[w] / np.sqrt(np.maximum(n[w], 1) + 10)))
    print(k + 1, sorted((round(v, 3), d) for d, v in r.items())[:5])

"""The sheet of the square glints for the owner: a row a glint, columns: default, glint layer off, one plane alone. Same develop, native scale; beside each cell its middle
50 px four times as large.   python squares.py OUT.png DEFAULT.tif OFF.tif X,Y=PLANE.tif [X,Y=PLANE.tif ...]      X, Y: the glint's middle, upright"""
import sys

import numpy as np
import tifffile
from PIL import Image

t = {f: tifffile.memmap(f) for f in sys.argv[2:4] + [a.split('=')[1] for a in sys.argv[4:]]}
rows = []
for a in sys.argv[4:]:
    xy, one = a.split('=')
    x, y = map(int, xy.split(','))
    r = []
    for f in (sys.argv[2], sys.argv[3], one):
        q = lambda h: (np.array(t[f][y - h:y + h, x - h:x + h]) / 257 + .5).astype('u1')      # noqa: E731
        for c in (q(100), np.kron(q(25), np.ones((4, 4, 1), 'u1'))):
            r.append(np.pad(c, ((0, 6), (0, 6), (0, 0)), constant_values=128))
    rows.append(np.hstack(r))
Image.fromarray(np.vstack(rows)).save(sys.argv[1])

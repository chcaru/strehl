"""Raw planes against the finish at a place: one row a place, native half-size pixels doubled, one fixed scale a row.

    python planes.py <raw folder> <out png> <x,y:plane,plane,...> ...
Columns: the planes asked for, the darkest of all planes at each pixel, the finish divided by the colour factors of what.py.
Display: square root of light over the row's 99.5 % point of the finish times 1.5; the same for every column of the row.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image

R = pathlib.Path(sys.argv[1])
z = np.load(R / 'crops.npz')
C, planes, places = z['base'], z['planes'], z['places']
o = np.argsort(planes)
m = tifffile.memmap('C:/strehl-scratch/impl/qf-javanicafinish/runs/p1/master.tiff', mode='r')
r = np.array([1.286e-4, 7.274e-5, 1.543e-4], np.float32)
rows = []
for a in sys.argv[3:]:
    p, q = a.split(':')
    x, y = (int(v) for v in p.split(','))
    i = int(np.argmin(np.abs(places - (x, y)).sum(1)))
    x, y = places[i]
    x0, y0 = min(max(x // 2 - 64, 0), 4752 - 128), min(max(y // 2 - 64, 0), 3168 - 128)
    A = C[o][:, :, i].astype(np.float32).mean(1)
    M = np.asarray(m[2 * y0:2 * y0 + 256, 2 * x0:2 * x0 + 256, :3], np.float32).reshape(128, 2, 128, 2, 3).mean((1, 3)) / r
    cols = [A[int(k)] for k in q.split(',')] + [A.min(0), M]
    top = np.percentile(M, 99.5) * 1.5
    w = np.array([1.75, 1, 2.1], np.float32)
    v = [np.sqrt(np.clip(c * w / (top * 1.3), 0, 1)) for c in cols]
    v = [np.pad(np.repeat(np.repeat((c * 255).astype(np.uint8), 2, 0), 2, 1), ((3, 3), (3, 3), (0, 0)), constant_values=110) for c in v]
    rows.append(np.concatenate(v, 1))
    print(a, 'place', x, y, 'origin', 2 * x0, 2 * y0, 'white at DN', round(float(top), 1))
W = max(r.shape[1] for r in rows)
Image.fromarray(np.concatenate([np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0)), constant_values=110) for r in rows])).save(sys.argv[2])

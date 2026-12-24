"""The two small arrays every probe here reads, from one kept render (read only).

    python prep.py RENDER-DIR        writes depth.npy and m8.npy to shape.S"""
import sys

import numpy as np
import tifffile

from shape import S

p = sys.argv[1] + '/'
np.save(S + 'depth.npy', tifffile.imread(p + 'result.depth.tif'))
m = tifffile.memmap(p + 'master.tiff')
h, w = m.shape[0] // 8, m.shape[1] // 8
o = np.empty((h, w, 3), np.float32)
for y in range(0, h * 8, 512):
    a = np.array(m[y:y + 512])
    o[y // 8:y // 8 + a.shape[0] // 8] = a.reshape(-1, 8, w, 8, 3).mean((1, 3))
np.save(S + 'm8.npy', o)

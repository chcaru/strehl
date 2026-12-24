"""Small copies of a render for every probe here. One thread, about 0.5 GB of memory, a few seconds.

    python prep.py NAME MASTER.tiff DEPTH.tif [ROT]

NAME-m4.npy   the scene-linear master averaged 4 x 4 (float32, BT.709)
NAME-m2.npy   the same averaged 2 x 2
NAME-d.npy    the engine's depth page and contrast page (cells of 16 master px)
ROT           quarter turns to the left that put the animal upright (kept in NAME.json with the master's name)."""
import json
import sys

import numpy as np
import tifffile

from kit import DATA

name, master, depth = sys.argv[1:4]
rot = int(sys.argv[4]) if len(sys.argv) > 4 else 0
m = tifffile.memmap(master, mode='r')
h, w = m.shape[0] // 2, m.shape[1] // 2
o = np.empty((h, w, 3), np.float32)
for y in range(0, h, 256):
    a = np.asarray(m[2 * y:2 * min(y + 256, h)])
    o[y:y + a.shape[0] // 2] = a.reshape(-1, 2, w, 2, 3).mean((1, 3))
np.save(f'{DATA}/{name}-m2.npy', o)
np.save(f'{DATA}/{name}-m4.npy', o.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)))
np.save(f'{DATA}/{name}-d.npy', tifffile.imread(depth))
json.dump(dict(master=master, depth=depth, rot=rot), open(f'{DATA}/{name}.json', 'w'), indent=1)
print(name, o.shape, 'median', float(np.median(o[::4, ::4, 1])), 'max', float(o.max()))

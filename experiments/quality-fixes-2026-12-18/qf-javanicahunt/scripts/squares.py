"""Contact sheet of stepped edges on the animal (steps2.py's list, 8 px or more), 48 px native round each, shown x4, light x1: for counting by eye.

    python squares.py <steps.json> <out png>        order: left to right, top to bottom, as printed
"""
import json
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

a = np.load(V.W / 'work' / 'hdr.npy', mmap_mode='r')
p = [q for q in json.load(open(sys.argv[1]))['export run'] if q[2] >= 8]
t = []
for i, (x, y, n, top) in enumerate(p):
    c = np.zeros((48, 48, 3), np.float32)
    b = np.asarray(a[max(y - 24, 0):y + 24, max(x - 24, 0):x + 24])
    c[:b.shape[0], :b.shape[1]] = b
    t.append(np.pad(np.repeat(np.repeat(V.show(c, 1), 4, 0), 4, 1), ((3, 3), (3, 3), (0, 0)), constant_values=110))
    print(i, x, y, n, top)
while len(t) % 8:
    t.append(np.zeros_like(t[0]))
V.save(np.concatenate([np.concatenate(t[i:i + 8], 1) for i in range(0, len(t), 8)]), sys.argv[2])

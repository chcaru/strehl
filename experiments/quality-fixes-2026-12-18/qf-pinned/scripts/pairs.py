"""qf-pinned: native crops side by side, one display transform for every panel (rv.py's T1..T4).

    python -I pairs.py <out.png> <T> <x> <y> <s> <z> <panel> [<panel> ...]
    panel = <file.npy|master.tiff>[@dx,dy]   (the panel's origin moved by dx, dy: the ladder capture's framing)
"""
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
import rv  # noqa: E402

out, t = sys.argv[1], sys.argv[2]
x, y, s, z = (int(v) for v in sys.argv[3:7])
parts = []
for spec in sys.argv[7:]:
    path, dx, dy = spec, 0, 0
    if '@' in spec:
        path, off = spec.rsplit('@', 1)
        dx, dy = (int(v) for v in off.split(','))
    d = rv.show709(rv.region(path, x + dx, y + dy, s), t)
    if z > 1:
        d = d.repeat(z, 0).repeat(z, 1)
    parts += [d, np.full((d.shape[0], 4, 3), 255, np.uint8)]
Image.fromarray(np.concatenate(parts[:-1], axis=1)).save(out)
print(out, t, 'origin', x, y, 'size', s, 'zoom', z, sys.argv[7:])

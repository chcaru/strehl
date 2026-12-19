"""qf-restack: native crop pairs (published beside fresh) and orientation overviews, through the review's fixed
display transforms (rv.py: T1 PQ to nits over 203, Rec.2020 to Rec.709, knee at 0.8, sRGB; T2 +4 stops; T3 -2
stops; T4 +2 stops). Every panel of one file uses the same transform. Crops are s x s native pixels at origin
(x, y), enlarged by an integer nearest-neighbour factor z; panels left to right in the order given.

    python -I pairs.py <spec file> <out dir>

Spec lines: `crop <name> <T> <x> <y> <s> <z> <a.npy> <b.npy> [...]` or `over <name> <T> <f> <a.npy> <b.npy>`
(box-downscaled by f, side by side: orientation only).
"""
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv import M2020_TO_709, pq_to_rel, region, show709  # noqa: E402

out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
GAP = 6


def overview(p, t, f):
    a = np.load(p, mmap_mode='r')
    h, w = a.shape[0] // f * f, a.shape[1] // f * f
    rows = []
    for y0 in range(0, h, f * 64):
        blk = pq_to_rel(np.asarray(a[y0:min(y0 + f * 64, h), :w])) @ M2020_TO_709.T
        rows.append(blk.reshape(blk.shape[0] // f, f, w // f, f, 3).mean((1, 3)))
    return show709(np.concatenate(rows), t)


for line in open(sys.argv[1], encoding='utf-8'):
    line = line.split('#', 1)[0].strip()
    if not line:
        continue
    w = line.split()
    if w[0] == 'crop':
        name, t = w[1], w[2]
        x, y, s, z = (int(v) for v in w[3:7])
        files = w[7:]
        panels = []
        for p in files:
            d = show709(region(p, x, y, s), t)
            if z > 1:
                d = d.repeat(z, 0).repeat(z, 1)
            panels += [d, np.full((d.shape[0], GAP, 3), 255, np.uint8)]
        fn = '%s-%d-%d-%d-%sz%d.png' % (name, x, y, s, t, z)
    else:
        name, t, f = w[1], w[2], int(w[3])
        files = w[4:]
        panels = []
        for p in files:
            d = overview(p, t, f)
            panels += [d, np.full((d.shape[0], GAP, 3), 255, np.uint8)]
        fn = '%s-overview-orientation-only-%s-div%d.png' % (name, t, f)
    Image.fromarray(np.concatenate(panels[:-1], axis=1)).save(out / fn, optimize=True)
    print(fn, files, flush=True)

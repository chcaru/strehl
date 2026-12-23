"""Question 4: is the hard straight edge of a square glint the edge of the layer's own dilated core?   python coreedge.py DUMP_PREFIX DEFAULT.tiff OFF.tiff FILLED.json OUT.json

The dump gives `core` on the plane grid (one sample = 2 px). kcore = the core grown by one sample each way with a SQUARE brush (max_filter);
its weight runs from 0 to 1, so an edge of it is a change between the classes 0, under a half, over a half and 1. A hard edge: between two neighbouring px the default's green falls by a
quarter or more while the layer-off picture's does not (its step under half as large). Share of the hard edges within 24 px of a glint that lie on the edge of kcore; null: the same edges against kcore moved by 3 px and 5 px."""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

pre, a, b, fl, out = sys.argv[1:]
j = json.load(open(pre + '.json'))
core = np.fromfile(pre + '-core.f32', np.float32).reshape(j['h'], j['w'])
print('core values', np.unique(core)[:6], 'share', (core > 0).mean())
g = nd.maximum_filter(core, 3)          # as max_filter(core, 1)
k = np.kron(np.digitize(g, [1e-3, .5, 1]), np.ones((2, 2), np.int8))          # the weight's edge: a class change between neighbours
A, B = (np.maximum(np.array(tifffile.memmap(p)[..., 1]), 0) + 2e-3 for p in (a, b))
hits = json.load(open(fl))
known = [(4177, 1795), (9503 - 5264, 4784), (9503 - 5136, 2722)]


def edges(v, ax):
    d = np.log(np.take(v, range(1, v.shape[ax]), ax)) - np.log(np.take(v, range(v.shape[ax] - 1), ax))
    return d


def read(sites):
    n = np.zeros(4)
    tot = 0
    for x, y in sites:
        s = np.s_[y - 24:y + 24, x - 24:x + 24]
        if y < 40 or x < 40 or y > A.shape[0] - 40 or x > A.shape[1] - 40:
            continue
        for ax in (0, 1):
            da, db = edges(A[s], ax), edges(B[s], ax)
            h = (np.abs(da) > -np.log(.75)) & (np.abs(db) < np.abs(da) / 2)
            tot += h.sum()
            for i, (p, q) in enumerate(((0, 0), (3, 3), (5, 0), (0, 5))):
                c = k[y - 24 + p:y + 24 + p, x - 24 + q:x + 24 + q]
                e = np.take(c, range(1, 48), ax) != np.take(c, range(47), ax)
                n[i] += (h & e).sum()
    return {'sites': len(sites), 'hard edges, px': int(tot), 'on the edge of kcore': round(n[0] / max(tot, 1), 3), 'null, kcore moved by (3,3) (0,5) (5,0) px': (n[1:] / max(tot, 1)).round(3).tolist()}


off = {tuple(h[:2]) for h in hits['off']['list']}
d = [tuple(h[:2]) for h in hits['default']['list']]
only = [h for h in d if not any(abs(h[0] - o[0]) < 9 and abs(h[1] - o[1]) < 9 for o in off)]
rng = np.random.default_rng(2)
ys, xs = np.nonzero(nd.maximum_filter(core, 3) * (core > 0))
i = rng.choice(len(ys), 2000, replace=False)
res = {'the three of the author\'s sheet': read(known), 'squares found by filled.py in the default and not with the layer off': read(only), '2,000 core samples drawn at random': read([(int(xs[q]) * 2, int(ys[q]) * 2) for q in i])}
print(json.dumps(res, indent=1))
json.dump(res, open(out, 'w'), indent=1)

"""Single crops in an order by lot, native px doubled: the two pits and eight flat faults of the scarab's twelve, each as sharp plane, today and the form. The eye says of each crop alone whether its middle is flat.
python blind.py <folder for the sheets>     the key goes to blind-key.json there, to be opened after the answers are written down"""
import json
import os
import secrets
import sys

import cv2
import numpy as np

os.environ.setdefault('WIN', 'beetle')
os.environ.setdefault('NP', '131')
import replay as r                                                              # noqa: E402
import twelve_pick as t                                                         # noqa: E402
from bench.detail import picture                                                # noqa: E402

PLACES = {'beetle': {(4945, 3577): 84, (4587, 3807): 95},
          'scarab': {(4276, 4444): 134, (3950, 3940): 142, (4484, 5320): 124, (4371, 4937): 131, (3990, 4785): 144, (4190, 5240): 138, (4290, 4640): 134, (4500, 4720): 126}}
H, TINT, crops = 40, np.array([2, 1, 1.6]), []
for name, places in PLACES.items():
    w = r.bench.Window(r.HOME / 'store' / name).wide
    x0, y0 = w.where(0, 0)
    arms = {n: np.load(r.HOME / f'run/{name}/out/{f}.npy', mmap_mode='r') for n, f in (('today', 'my-rule'), ('form', os.environ.get('FORM', 'v-Q3')))}
    for (x, y), k in places.items():
        v = {'plane': t.cut(w.planes[k], x, y, H, x0, y0) * TINT} | {n: np.asarray(t.cut(a, x, y, H, x0, y0)) * TINT for n, a in arms.items()}
        white = float(np.clip(5 * np.median(v['today'][..., 1]), 150, 6000))
        crops += [((name, x, y, n), picture(a, 0, white).repeat(4, 0).repeat(4, 1)) for n, a in v.items()]
secrets.SystemRandom().shuffle(crops)
out, key = sys.argv[1], []
for s in range(0, len(crops), 10):
    cells = []
    for i, (what, a) in enumerate(crops[s:s + 10], s + 1):
        a = np.pad(a, ((4, 4), (4, 4), (0, 0)), constant_values=90).copy()
        cv2.putText(a, '%d' % i, (10, 28), 0, .7, (255, 255, 255), 2, cv2.LINE_AA)
        cells.append(a)
        key.append([i, *what])
    cv2.imwrite(f'{out}/blind-{s // 10 + 1}.png', np.concatenate([np.concatenate(cells[:5], 1), np.concatenate(cells[5:], 1)])[..., ::-1])
json.dump(key, open(f'{out}/blind-key.json', 'w'))

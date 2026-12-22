"""Second commissioning, for what the first left unseen: a turned colour at a lit place, a 5 % step, a 2 x 2 dot, a 0.3 nit ground dot, and the
1 % step again through view.steps(). Places are drawn at random and written to work/plant2.json, read only after the reading."""
import json
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

P = V.W / 'work'
g = np.random.default_rng(int(sys.argv[1]))
a = np.load('C:/strehl-scratch/impl/qf-javanicafinish/work/p1-HDR.npy', mmap_mode='c')
R, C = 2, 12
put = lambda r, c, s: (int(g.integers(c * 400 + 30, c * 400 + 770 - s)), int(g.integers(r * 400 + 30, r * 400 + 770 - s)))  # noqa: E731
key = []
while True:
    x, y = put(R, C, 24)
    q = np.array(a[y:y + 24, x:x + 24])
    if np.median(q @ V.LUM) > 2 and np.median(q[..., 0]) > 1.5 * np.median(q[..., 1]):
        break
a[y:y + 24, x:x + 24] = q[..., [1, 0, 2]]
key.append(dict(kind='red and green exchanged, 24 px', x=x, y=y))
x, y = put(R, C, 100)
a[y:y + 100, x + 50:x + 100] *= 1.05
key.append(dict(kind='5 % step in the picture, 50 px wide', x=x + 50, y=y))
x, y = put(R, C, 2)
a[y:y + 2, x:x + 2] = 40
key.append(dict(kind='2 x 2 dot, 40 nits', x=x, y=y))
V.save(V.sheet(a, R, C, (1, 8)), P / 'plant2-animal.png')
x, y = put(14, 20, 1)
a[y, x] = .3
key.append(dict(kind='ground dot 0.3 nits', x=x, y=y))
x2, y2 = put(14, 21, 1)
a[y2:y2 + 2, x2:x2 + 2, 0] = .1
key.append(dict(kind='ground dot 2 x 2 red 0.1', x=x2, y=y2))
V.save(np.hstack([V.sheet(a, 14, 20, (64,))]), P / 'plant2-ground.png')
G = np.full((400, 400, 3), 50., np.float32) * np.linspace(.7, 1.4, 400, dtype=np.float32)[None, :, None]
x3 = int(g.integers(60, 340))
G[:, x3:] *= 1.01
G *= 1 + .01 * g.standard_normal((400, 400, 1)).astype(np.float32)
key.append(dict(kind='1 % step on a ramp with 1 % noise, steps view', x=x3))
V.save(np.hstack([V.show(G), V.steps(G)]), P / 'plant2-steps.png')
json.dump(key, open(P / 'plant2.json', 'w'))

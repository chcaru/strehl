"""Inputs that must make kept.py fail: at three clean places the finish is replaced by a blurred copy, by the least light, by a neighbour's texture.

    python keptplant.py <raw folder>
"""
import sys

import cv2
import numpy as np
import tifffile

RAW = sys.argv[1]
sys.argv = ['kept.py', '-']
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import kept as K  # noqa: E402

z = np.load(RAW + '/crops.npz')
C, places, o = z['base'], z['places'], np.argsort(z['planes'])
m = tifffile.memmap(K.MAS, mode='r')
for q in ((5000, 2600), (3400, 3700), (700, 1500)):
    i = int(np.argmin(np.abs(places - q).sum(1)))
    x0, y0 = q[0] // 2 - 64, q[1] // 2 - 64
    M = np.asarray(m[2 * y0:2 * y0 + 256, 2 * x0:2 * x0 + 256, 1], np.float32).reshape(128, 2, 128, 2).mean((1, 3)) / K.PER
    X = C[o][:, :, i, ..., 1].astype(np.float32)
    least = np.stack([cv2.GaussianBlur(v.mean(0), (0, 0), 1) for v in X]).min(0)
    for n, f in (('as it is', M), ('blurred 1 px', cv2.GaussianBlur(M, (0, 0), 1)), ('blurred 3 px', cv2.GaussianBlur(M, (0, 0), 3)),
                 ('least light', least), ('moved 20 px', np.roll(M, 20, 1))):
        r = [K.pq(v[0], v[1], K.det(f)) for v in X]
        k, p, kept, tex = K.judge(np.stack([v[0] for v in r]), np.stack([v[1] for v in r]))
        print(q, '%-13s median %.2f, 5 %% %.2f, 95 %% %.2f, share under 0.3: %.0f %%' % (n, *np.percentile(kept[tex], (50, 5, 95)), 100 * (kept[tex] < .3).mean()))

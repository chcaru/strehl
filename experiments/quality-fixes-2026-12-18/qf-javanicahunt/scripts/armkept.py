"""The haze places in the three masters: how much of the sharp plane's texture each holds (kept.py's measure; places in picture px).

    python armkept.py <kept folder> <arm folder> [<arm folder> ...]
"""
import pathlib
import sys

import numpy as np

K = pathlib.Path(sys.argv[1])
A = [np.load(pathlib.Path(p) / 'keptarm.npz') for p in sys.argv[2:]]
use, d = A[0]['use'], A[0]['default']
V = [d] + [a['unclamped'] for a in A]
L = np.load(K / 'kept.npz')['L']
P = {'flakes, field north (3072,4576) 352x512': (3072, 4576, 352, 512), 'flakes, field south (3232,4960) 288x384': (3232, 4960, 288, 384), 'flakes figure (3262,4722) 256': (3262, 4722, 256, 256),
     'rim (2030,1050) 400': (2030, 1050, 400, 400), 'rim, right (2112,1024) 256x96': (2112, 1024, 256, 96), 'rim, right (2240,1280) 192x320': (2240, 1280, 192, 320), 'crumb (1240,2900) 400': (1240, 2900, 400, 400),
     'crumb (3545,4115) 400': (3545, 4115, 400, 400), '(1984,4256) 288x128': (1984, 4256, 288, 128), 'clean (4900,2500) 256': (4900, 2500, 256, 256), 'clean (3300,3600) 256': (3300, 3600, 256, 256)}
print('place | blocks | for each master: median kept, share under 0.3, share under 0.6')
row = lambda n, w: print(n, '|', int(w.sum()), '|', ' | '.join('%.2f, %.1f %%, %.1f %%' % (np.median(v[w]), 100 * (v[w] < .3).mean(), 100 * (v[w] < .6).mean()) for v in V))  # noqa: E731
for n, (x, y, w, h) in P.items():
    m = np.zeros_like(use)
    m[y // 32:-(-(y + h) // 32), x // 32:-(-(x + w) // 32)] = 1
    row(n, m & use)
row('all textured blocks', use)
row('all dark ones (under 60 DN)', use & (L < 60))
row('blocks gone by default', use & (d < .3))

"""Native crops of the cures side by side, the owner's develop above and three stops up below.

    python crops.py <subject> <x> <y> <size> <out.png> <arm> [<arm> ...]     arms: none today pieces guard outline averaged
"""
import sys

import numpy as np

import arms as A
import common as K
import look as L

s, x, y, n, out = sys.argv[1], *map(int, sys.argv[2:5]), sys.argv[5]
w = {'none': None}
need = set(sys.argv[6:]) - {'none'}
t = np.load(K.S / 'prep' / (s + '-m.npy')).astype(np.float32)
for a in need:
    p = K.S / 'prep' / ('%s-%s.npy' % (s, a))
    if a == 'today':
        m = t
    elif p.exists():
        m = np.load(p, mmap_mode='r')
    elif a == 'pieces':
        m = A.pieces(s, t)
        np.save(p, m.astype(np.float16))
    elif a == 'outline':
        m = A.outline(s)
        np.save(p, m.astype(np.float16))
    else:
        raise SystemExit(a)
    w[a] = np.asarray(m[y:y + n, x:x + n], np.float32)
L.sheet([[('%s, %s' % ('no key' if a == 'none' else a, '+3' if e else 'owner'), L.crop(s, w[a], x, y, n, n, e)) for a in sys.argv[6:]] for e in (0, 3)], out)

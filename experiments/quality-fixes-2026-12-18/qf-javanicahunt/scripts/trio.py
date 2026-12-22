"""The default, unclamped and per-level exports side by side: native pixels, one light for all three.

    python trio.py <name> <x> <y> <w> <h> <gain> [web]      -> crops/<name>_x.._default-unclamped-perlevel_x<gain>.png; web: the Web exports
"""
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

name, x, y, w, h, g = sys.argv[1], *(int(v) for v in sys.argv[2:6]), sys.argv[6]
web = len(sys.argv) > 7
f = 'web.npy' if web else 'hdr.npy'
A = [V.W / 'work' / f] + [p for p in (V.W / 'arm' / f, V.W / 'arm2' / f) if p.exists()]
if web:
    x, y, w, h = (round(v * 2546 / 9504) for v in (x, y, w, h))
t = []
for p in A:
    a = np.load(p, mmap_mode='r')
    c = np.asarray(a[y:y + h, x:x + w])
    l = c @ V.LUM
    print(p.parent.name, 'nits: 1 %% %.4f median %.4f 99 %% %.2f, exact black %d px' % (*np.percentile(l, (1, 50, 99)), (l <= 0).sum()))
    t.append(np.pad(V.show(c, float(g)), ((0, 0), (0, 6), (0, 0)), constant_values=110))
o = pathlib.Path(__file__).parents[1] / 'crops' / ('%s%s_x%d_y%d_%dx%d_%s_x%s.png' % (name, '_web' if web else '', x, y, w, h, '-'.join(['default', 'unclamped', 'perlevel'][:len(A)]), g))
V.save(np.concatenate(t, 1)[:, :-6], o)
print(o)

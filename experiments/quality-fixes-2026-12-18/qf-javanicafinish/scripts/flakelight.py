"""The light of places in the raws against the masters: does the picture with the highlight groups hold the light the shots hold?

    python -I flakelight.py <warp map> <coverage> <master with groups> <master without> <x,y> [...]

Per place, the mean green over a disc of 3 px in every 6 s and 0.6 s group of the same planes (black removed). Printed for the planes
where the 0.6 s green is greatest: the 6 s green, how many of its sites are pinned, and ten times the 0.6 s green, all over
the pin (15,872 DN over black). Then the same disc of each master, green.
"""
import pathlib
import sys

import numpy as np
import tifffile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import trace as T  # noqa: E402

w, cover = T.placements(sys.argv[1]), float(sys.argv[2])
M = [tifffile.memmap(f) for f in sys.argv[3:5]]
pts = [tuple(int(v) for v in a.split(',')) for a in sys.argv[5:]]
g = T.groups(T.C)
base = {o: f for o, t, f in g if t == 'base'}
hl = [(o, f) for o, t, f in g if t != 'base']


def green(a, x, y):
    x0, y0 = int(round(x)) - 4, int(round(y)) - 4
    b = a[y0:y0 + 9, x0:x0 + 9]
    yy, xx = np.mgrid[y0:y0 + 9, x0:x0 + 9]
    k = (np.hypot(yy - y, xx - x) <= 3) & ((yy + xx) % 2 == 1)
    return b[k]


rows = {p: [] for p in pts}
for o, names in hl:
    A = [T.raw(T.C, n) for n in names]
    B = [T.raw(T.C, n) for n in base[o]]
    for p in pts:
        s = np.concatenate([green(a, *T.to_sensor(p, w[o], cover)) for a in A])
        b = np.concatenate([green(a, *T.to_sensor(p, w[o], cover)) for a in B])
        rows[p].append((float(s.mean()) * 10 / 15872, float(b.mean()) / 15872, float((b >= 15860).mean()), o))
for p in pts:
    top = sorted(rows[p], reverse=True)[:4]
    q = [np.array(m[p[1] - 3:p[1] + 4, p[0] - 3:p[0] + 4, 1]).mean() for m in M]
    print(p, '; '.join('plane %d: 0.6 s x10 %.3f, 6 s %.3f (%.0f %% pinned)' % (r[3], r[0], r[1], 100 * r[2]) for r in top),
          '| master green with groups %.3f, without %.3f' % tuple(q))

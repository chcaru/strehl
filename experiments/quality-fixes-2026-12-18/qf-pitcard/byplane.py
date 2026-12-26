"""Which planes give the bare ground its coarse light, today and with the haze rule: a numpy merge (bench/replay.py) of a piece round it.
    python -B mine.py byplane scarab"""
from common import *
from bench.replay import differences, lifted
name = sys.argv[1]
x, y = {'scarab': (4798, 5299), 'beetle': (5310, 2913)}[name]
w = Piece(opened(name), x, y, 600)
ms = {}
for a, r in (('today', {}), ('haze', HAZE)):
    R.Merge.merged = lambda self: []                                            # the choice of planes alone
    m = R.Merge(w, r)
    n, bands = m.n, m.bands
    ms[a] = [None] * 3 + [v.copy() for v in m.weights[3:]], [None] * 3 + list(m.chosen[3:])
    del m
X, Y, gw, gh = w.about['rect']
lx, ly = (w._size[0] - 1 - y) // 2 - X, x // 2 - Y
print(name, 'piece', gw, gh, 'planes', n, 'ground at', lx, ly)
of = [[i for i, t in enumerate(w.about['sites']) if t[2] == c] for c in range(3)]
levels, own = [], []
for q in range(n):
    p = w._read(q)[:-1]
    g = R.gaussian(np.array([p[o].mean(0) for o in of]), bands)                 # a colour is folded as the mean of its sites
    levels.append([None if k < 3 else g[k] - R.expand(g[k + 1], g[k].shape[-2:]) for k in range(bands)] + [g[bands]])
    own.append([float(p[o][:, ly - 45:ly + 45, lx - 27:lx + 27].mean()) for o in of])
own = np.array(own)
for c, colour in enumerate(('red', 'green', 'blue')):
    total = {}
    for a, m in ms.items():
        print(colour, a)
        for k in range(3, bands + 1):
            r, v = ly >> k, lx >> k
            ww = np.array([float(m[0][k][q][r, v]) for q in range(n)])
            lv = np.array([float(levels[q][k][c][r, v]) for q in range(n)])
            b = 1. if m[1][k] is None else float(np.asarray(m[1][k])[r, v])
            share = (1 - b) / n + b * (ww / ww.sum() if ww.sum() else ww * 0 + 1 / n)
            top = np.argsort(-share)[:3]
            total[a, k] = (share * lv).sum()
            print('  %4d px: %+8.3f DN; the planes %+.2f to %+.2f, mean %+.2f; most from planes %s' % (2 << k, total[a, k], lv.min(), lv.max(), lv.mean(), ', '.join('%d (%.0f %%, %+.2f)' % (w.numbers[q], 100 * share[q], lv[q]) for q in top)))
    print(colour, 'haze over today by size:', ', '.join('%d px %+.3f' % (2 << k, total['haze', k] - total['today', k]) for k in range(3, bands + 1)))
    print(colour, 'of the ground in the planes: least %.2f (plane %d), middle %.2f, most %.2f' % (own[:, c].min(), w.numbers[own[:, c].argmin()], np.median(own[:, c]), own[:, c].max()))

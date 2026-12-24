"""Does a stack's own firm places tell, for its other places, whether the contrast floor helps?
python vote.py <g-*.txt ...>   One half of a region votes, the other half is judged; then blocks of
128 places vote for the four blocks beside them, never for themselves."""
import sys, numpy as np
for p in sys.argv[1:]:
    r = np.loadtxt(p)
    x, y, d = r[:, 0], r[:, 1], r[:, 2] - r[:, 3]
    line = [f'{p}: net {d.sum():.0f} DN x blocks']
    for name, c in (('left/right', x), ('top/bottom', y)):
        a = c < np.median(c)
        line.append(f'{name} halves {d[a].sum():.0f} / {d[~a].sum():.0f}')
    k = {}
    for i, q in enumerate(zip((x // 128).astype(int), (y // 128).astype(int))):
        k.setdefault(q, []).append(i)
    net = {q: d[i].sum() for q, i in k.items()}
    kept = np.zeros(len(d), bool)
    for (a, b), i in k.items():
        v = sum(net.get(n, 0.0) for n in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)))
        kept[i] = v > 0
    h, m = d > 0, d < 0
    line.append(f'neighbours vote: keeps {100 * d[h & kept].sum() / d[h].sum():.0f} % of the help, '
                f'takes away {100 - 100 * d[m & kept].sum() / d[m].sum():.0f} % of the harm, net {d[kept].sum():.0f}')
    print('; '.join(line))

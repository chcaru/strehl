"""The counts and the places from what false.py wrote.   python -B count.py <subject> [least F]"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import sys
from false import *

s = sys.argv[1]
low = float(sys.argv[2]) if len(sys.argv) > 2 else TF
X, Y = mat.corner(s)
H, W = mat.shape(s)
EDGE = 300


def found(name, arm=None, edge=EDGE, low=low, key='F'):
    z = np.load(OUT / f'{s}-{name}.npz')
    on, score = np.zeros((H, W), bool), np.zeros((H, W), 'f4')
    f = z[key].copy()
    lone = f > 900
    f[lone] = 0
    ok = f >= low
    on[z['i'][ok], z['j'][ok]] = True
    score[z['i'][ok], z['j'][ok]] = np.minimum(z['D'], f)[ok]
    shown = mat.seen(s, arm or 'today') if name not in ('clean', 'planted') else None
    c = near_light(np.array(shown)) if shown is not None else None
    p = places(on, score)
    if edge:
        p = [q for q in p if edge <= q[1] < W - edge and edge <= q[2] < H - edge]
    return p, ([bool(c[q[2], q[1]]) for q in p] if c is not None else None), int(ok.sum()), int(lone.sum()), len(f)


if __name__ == '__main__':
    mat.guard(1.6)
    lit = (light(DEC[np.array(mat.seen(s))]) > .013).sum()
    print(s, 'window px shown at L 0.25 or more: %d of %d' % (lit, H * W))
    for v, arm in (('today', None), ('clean', None), ('planted', None), ('red1', 'today'), ('red2', 'today'), ('today-no-layer', 'today-no-layer'), ('rule-no-layer', 'rule-no-layer')):
        p, c, px, lone, n = found(v, arm, edge=0)
        q, d, *_ = found(v, arm)
        a = found(v, arm, edge=0, key='A')[0]
        print('%-15s odd px %6d, false %5d, without an owner %4d | places %4d (%s in class), 300 px inside %4d (%s) | held by no plane %4d' % (v, n, px, lone, len(p), sum(c) if c else '-', len(q), sum(d) if d else '-', len(a)))
        if v == 'planted':
            t = np.load(OUT / f'{s}-planted.npy')
            for size in (1.5, 3, 5):
                for m, kind in enumerate(('red', 'violet', 'green')):
                    r = t[(t[:, 2] == size) & (t[:, 3] == m)]
                    hit = [any(np.hypot(x - b[1], y - b[2]) <= 3 for b in p) for x, y, *_ in r]
                    print('    %-6s %.1f px: %d of %d found' % (kind, size, sum(hit), len(hit)))

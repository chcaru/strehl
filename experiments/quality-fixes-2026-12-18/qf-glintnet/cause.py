"""Which step writes the net.     python cause.py <window> <x> <y> [r]

The bench's numpy merge over a cut of a kept window (it is first held against the program's own merge there), then arms that change ONE thing. A colour's four sites are folded as their
mean (LL) and three differences (LH, HL, HH), each split into eight sizes, each size with its own planes. The arms:

    today            the merge as it stands; and without its last clamp
    lift off         the four sites folded as they are
    own size         KILL TEST: the three differences are not split into sizes: each plane's whole difference, by the weights of the finest size. LL, the clamp and every weight are today's.
                     If the net comes from differences whose sizes are taken from different planes, it goes; if it comes from LL, from its slope or from the clamp, it stays.
    drop k           the differences without what size k and the coarser ones hold (k = 1, 2, 3): how deep the net sits
    only LL's slope  the differences left out altogether: what the slope of LL alone gives
"""
from common import *
import bench
replay = sys.modules['bench.replay']                                           # the module: `bench.replay` is the call

SITES = [s for c in replay.SLOTS for s in c[1:]]


def whole_details(m, weight=None):
    """The three differences of each colour, each plane's whole, by the weights of the finest size."""
    num = np.zeros((12, *m.shapes[0]), 'f8'); mean = np.zeros_like(num); den = np.zeros(m.shapes[0], 'f8')
    for q in range(m.n):
        d = replay.lifted(m.w._read(q)[:-1]); v = (m.weights[0][q] if weight is None else weight(q)).astype('f8'); den += v
        for s in SITES: num[s] += v * d[s]; mean[s] += d[s]
    mean /= m.n; b = m.chosen[0]
    return np.where(den > 0, mean + b * (num / np.maximum(den, 1e-300) - mean), mean).astype('f4')


def arms(m):
    t = m.total(m.levels); yield 'today', t
    for k in (1, 2, 3):
        lv = [a.copy() for a in m.levels]
        for j in range(k, len(lv)): lv[j][SITES] = 0
        yield 'drop %d' % k, m.total(lv)
    lv = [a.copy() for a in m.levels]
    for a in lv: a[SITES] = 0
    yield "only LL's slope", m.total(lv)
    d = whole_details(m); lv = [a.copy() for a in m.levels]
    for a in lv: a[SITES] = 0
    lv[0][SITES] = d[SITES]
    yield 'own size', m.total(lv)


def middle(w, x, y, r):
    X, Y = w.where(0, 0); return np.s_[max(y - Y - 2 * r, 0):y - Y + 2 * r, max(x - X - 2 * r, 0):x - X + 2 * r]


if __name__ == '__main__':
    name, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); r = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    W = opened(name); w = Cut.round(W, x, y, r); print('cut', w._at, 'upright from', w.where(0, 0), w.shape)
    m = replay.Merge(w, W.recipe); c = middle(w, x, y, r)
    X, Y = W.where(0, 0); a, b = w.where(0, 0); own = W.whole[b - Y:b - Y + w.shape[0], a - X:a - X + w.shape[1]][c]
    clamp = lambda t: np.minimum(np.maximum(t, m.low), m.high)
    keep = {'program': own}
    print(said("the program's own", *nets(own, name)))
    for n, t in arms(m):
        for q, v in ((n, clamp(t)), (n + ', no clamp', t)):
            p = m.shown(w, v)[c]; keep[q] = p.astype('f4')
            print(said(q, *nets(p, name)), '| DN from today: middle %.2f, 99 %% %.1f' % tuple(np.percentile(np.abs(p - keep['today']), (50, 99))), flush=True)
    d = np.abs(keep['today'] - own); print('numpy against the program, clamped: 99 %% within %.3f DN, at most %.2f' % (np.percentile(d, 99), d.max()))
    np.savez(OUT / f'cause-{name}-{x}-{y}.npz', **{k.replace(' ', '_'): v for k, v in keep.items()}, corner=w.where(c[0].start, c[1].start))

"""Question 2, the positive control, and the first look at question 3. The merge of bench/replay.py on a piece round the wing: with all
planes, and with the planes in focus only.   python -B q2.py [half]"""
from common import *

x, y = WING
half = int(sys.argv[1]) if len(sys.argv) > 1 else 900
w = opened('dragonfly')
ref = Piece(w, x, y, 100, {102}).planes[0]
small = Piece(w, x, y, 100, {102})
out = {}


def report(name, p, a):
    a = np.array(cut(p, a, *middle, 100))
    out[name] = a
    s = [measured(small_at, a, x, yy, cut(small, ref, *middle, 100)) for yy in (3570, 3576)]
    print('  %-46s fine %5.1f share %.2f slope %.2f alike %.2f | at 3576 share %.2f slope %.2f alike %.2f' % (name, *s[0], *s[1][1:]), flush=True)


class At:                                                                       # an array of 200 px round the middle
    where = staticmethod(lambda i, j: (middle[0] - 100 + j, middle[1] - 100 + i))


small_at, middle = At(), (x, y)
sets = {'planes 99 to 108': range(99, 109), 'planes 90 to 115': range(90, 116), 'planes 80 to 125': range(80, 126), 'planes 60 to 150': range(60, 151), 'planes 0 to 115': range(0, 116),
        'all planes': range(151)}
for name, planes in sets.items():
    p = Piece(w, x, y, half, set(planes))
    m = R.Merge(p, {})
    total = m.shown(p, m.total(m.levels))
    low, high = m.shown(p, m.low), m.shown(p, m.high)
    light = np.clip(total, low, high)
    print(name, p.shape, 'of the 200 px round the place the clamp lifts %.2f of the greens, lowers %.2f' % (
        (cut(p, total, x, y, 100) < cut(p, low, x, y, 100))[..., 1].mean(), (cut(p, total, x, y, 100) > cut(p, high, x, y, 100))[..., 1].mean()))
    report(name + ', sum before the clamp', p, total)
    report(name + ', merge', p, light)
    print('     green, middle: sum %.0f, merge %.0f, darkest plane %.0f, plane 102 %.0f' % tuple(np.median(v[..., 1]) for v in (cut(p, total, x, y, 100), cut(p, light, x, y, 100), cut(p, low, x, y, 100), cut(small, ref, x, y, 100))))
    if name == 'all planes':
        d = np.abs(cut(p, light, x, y, 100) - cut(p, p.whole, x, y, 100))
        print('     this merge against the whole render\'s: 99 %% within %.3f DN, most %.2f' % (np.percentile(d, 99), d.max()))
np.savez(G / 'out/q2.npz', ref=cut(small, ref, x, y, 100), **out)

"""Question 4, the flat dark squares again: is what an arm adds there grain or drawing?   python -B flat.py <subject> <arm> ...
The 40 squares of arms.py. What an arm adds = its detail of 1 to 4 px less today's. Drawing stands in two planes that follow one another, grain
in one only. RULE, fixed before the first run: for every square the plane most like what was added; DRAWING if the likeness with it is 0.5 or
more and with one of its two neighbours at least 0.7 of that; GRAIN if with it 0.5 or more and with both neighbours under 0.7 of that; the rest is
mixed. Only squares that gain over 1.2 times today are asked. Must-fail: a plane's own detail less its neighbours' mean must read as grain."""
import places as P
from common import *
from folds import folder, slug
name, *arms = sys.argv[1:]
f, q = folder(name), P.Squares(name)
z, m = np.load(f / 'squares.npz'), np.load(f / 'arms.npz')
OFF = 256


def full(a):
    out = np.zeros((q.H, q.W), 'f4')
    out[OFF:-OFF, OFF:-OFF] = np.load(f / (slug(a) + '.npy'), mmap_mode='r')[..., 1]
    return out


today = full('today')
dark = z['inside'] & (np.median(q.cells(today), -1) < 60)
ij = np.unravel_index(np.argsort(np.where(dark, z['top'], np.inf).ravel())[:40], dark.shape)
pick = lambda g: q.cells(P.wide_band(np.ascontiguousarray(g)))[ij]
planes = np.array([pick(q.green(k)) for k in range(len(q.w.frames))])                 # plane, square, px
t = pick(today)
one = np.median(P.scale(planes), 0)


def ask(added):
    c = np.array([P.like(p, added) for p in planes])
    k = c.argmax(0)
    top = np.take_along_axis(c, k[None], 0)[0]
    near = np.maximum(*(np.take_along_axis(c, np.clip(k + d, 0, len(c) - 1)[None], 0)[0] * ((k + d >= 0) & (k + d < len(c))) for d in (-1, 1)))
    return np.where(top < .5, 'mixed', np.where(near >= .7 * top, 'drawing', 'grain')), top, near, k


count = lambda kind, s: ', '.join('%s %d' % (n, (kind[s] == n).sum()) for n in ('drawing', 'grain', 'mixed'))
kind, *_ = ask(planes[40] - (planes[39] + planes[41]) / 2)
print(name, 'must be grain:', count(kind, np.ones(40, bool)), '; a middle plane\'s own scale %.2f DN, today\'s %.2f' % (np.median(one), np.median(P.scale(t))))
for a in arms:
    b = pick(full(a))
    r = P.scale(b) / P.scale(t)
    kind, top, near, k = ask(b - t)
    s = r > 1.2
    print('  %-12s %.2f DN, %.2f of one plane; squares over 1.2 of today %d: %s | the worst: %s' % (a, np.median(P.scale(b)), np.median(P.scale(b) / one), s.sum(), count(kind, s), ' '.join('%d,%d x%.1f %s %.2f/%.2f plane %d' % (q.x[ij][o], q.y[ij][o], r[o], kind[o], top[o], near[o], q.w.numbers[k[o]]) for o in np.argsort(-r)[:3])))

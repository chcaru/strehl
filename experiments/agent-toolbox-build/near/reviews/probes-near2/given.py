"""The 65 lights that `fold` gives back on the scarab's mends, one by one: what lines 3a and 3b of the fourth round would say of four rules. python -B given.py
Distances to the light's own plane within 5 px, and levels, both in steps of the root of light. Level: the brightest mean of 3 x 3 px within 1 px, as rule C has it, and the brightest px."""
import sys
from base import COL, IN, R, cv2, load, np, root
from bench import near
rows = []
for which in ('one', 'two', 'three'):
    w, v, _, _ = load(which)
    with np.load(IN / f'mends-{which}-chosen.npz') as z:
        new, laid = z['light'], z['laid'] if 'laid' in z.files else None
    if laid is None:
        laid = np.float32(np.abs(new - v).max(2) > 0)
    sure, *_ = near._took(w, v, new, laid)
    (x0, y0) = w.where(0, 0)
    for s in sorted(sure, key=lambda s: s.plane):
        p = w.planes[w.numbers.index(s.plane)]
        i, j, c = s.y - y0, s.x - x0, COL.index(s.colour)
        q = np.s_[i - 6:i + 7, j - 6:j + 7, c]
        three = [root(u[q]) for u in (v, new, p)]
        far = [float(np.sqrt(((u - three[2])[R <= 5] ** 2).mean())) for u in three[:2]]
        mean = [float(cv2.blur(u, (3, 3))[5:8, 5:8].max()) for u in three]
        top = [float(u[5:8, 5:8].max()) for u in three]
        ring = [float(np.median(u[(R > 2.8) & (R < 5.6)])) for u in three]
        rows.append((which, *far, *mean, *top, *ring))
a = np.array([r[1:] for r in rows])
name = np.array([r[0] for r in rows])
light = lambda r: np.maximum(r * r - 4.5, 0)
d0, d1, m0, m1, ms, t0, t1, ts, r0, r1, rs = a.T
harm = d1 < d0
print(len(a), 'lights; the mended nearer at', int(harm.sum()), '; the two distances within .05 of each other at', int((abs(d0 - d1) < .05).sum()), ', within a tenth of the larger at', int((abs(d0 - d1) < .1 * np.maximum(d0, d1)).sum()))
print('the difference where the mended is nearer, sorted:', np.round(np.sort((d0 - d1)[harm]), 2).tolist())
print('the difference where the old is nearer, sorted:   ', np.round(np.sort((d1 - d0)[~harm]), 2).tolist())
hts = lambda t, r: t - r
rules = {
    'all, as main': np.ones(len(a), bool),
    'none': np.zeros(len(a), bool),
    'C in the root': (m1 < .8 * m0) & (m1 < .8 * ms),
    'C in light': (light(m1) < .8 * light(m0)) & (light(m1) < .8 * light(ms)),
    'B and the shot, px, light': (light(t1) < .8 * light(t0)) & (light(t1) < .8 * light(ts)),
    'height over the ring, px, old and shot': (hts(t1, r1) < .8 * hts(t0, r0)) & (hts(t1, r1) < .8 * hts(ts, rs)),
    'level 9 in 10, in light': (light(m1) < .9 * light(m0)) & (light(m1) < .9 * light(ms)),
    'the nearer of the two levels': abs(m0 - ms) < abs(m1 - ms),
    'the nearer distance itself': ~harm,
}
print('sum of the distances over the 65, and how many are given back; harm = the mended was nearer; good = the old was')
for n, g in rules.items():
    print(f'{n:42s} sum {np.where(g, d0, d1).sum():6.2f}  given back {int(g.sum()):2d}: harm {int((g & harm).sum()):2d} of {int(harm.sum())}, good {int((g & ~harm).sum()):2d} of {int((~harm).sum())}  by window',
          {k: round(float(np.where(g, d0, d1)[name == k].sum()), 2) for k in ('one', 'two', 'three')})
big = np.argsort(d1 - d0)[::-1][:6]
print('the six where the old is nearer by most: window, old, mended:', [(str(name[k]), round(float(d0[k]), 2), round(float(d1[k]), 2), 'level old, mended, shot', *np.round([m0[k], m1[k], ms[k]], 1).tolist()) for k in big])
clear, much = harm & (d0 - d1 >= .25), ~harm & (d1 - d0 >= .25)
print('clear cases, .25 steps and more: mended nearer', int(clear.sum()), ', old nearer', int(much.sum()), '; old nearer by over 1 step', int((d1 - d0 > 1).sum()), '; the largest single light holds', round(float((d1 - d0).max()), 1), 'of', round(float((d1 - d0)[~harm].sum()), 1))
for n, g in rules.items():
    print(f'{n:42s} of the clear harm {int((g & clear).sum()):2d}, of the clear good {int((g & much).sum()):2d}, of those over 1 step {int((g & (d1 - d0 > 1)).sum())}; sum without the largest {np.delete(np.where(g, d0, d1), (d1 - d0).argmax()).sum():.2f}')

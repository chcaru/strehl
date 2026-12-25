"""Which step of the joining writes the faults: the plane made again with one step left out at a time.
    python -B rivals.py <folder> <plane>"""
import sys

from made_again import *

P = Plane(sys.argv[1], int(sys.argv[2]))
again = P.joined()
d = np.abs(again - P.today)
print('made again against the engine: same %.4f, most %.3f DN' % ((d < .01).mean(), d.max()))
still = Plane(sys.argv[1], int(sys.argv[2]), moved=False)
w = P.weight()
print('near %d, replaced in whole %d, in part %d' % (P.near.sum(), (P.near & (w >= 1)).sum(), (P.near & (w > 0) & (w < 1)).sum()))


def say(name, v):
    a, b = P.faults(v)
    c = v[P.near]
    print('%-46s under %4d  over %4d  black %4d' % (name, a.sum(), b.sum(), (c <= 0).sum()))


say('today', P.today)
say('without the short exposure', P.alone)
say('shifts of the four shots not put right', still.joined())
near = lambda k, light: np.stack([light[c][np.floor(P.at[k][1][p] + .5).astype(int), np.floor(P.at[k][0][p] + .5).astype(int)] for p, (_, _, c) in enumerate(P.sites)])
say('nearest sample in place of the cubic pull', P.alone * (1 - w) + w * P.ratio * near(1, P.short.light))
say('both of these', P.alone * (1 - w) + w * P.ratio * near(1, still.short.light))
v = P.ratio * P.pulled(1, P.short.light) * w + P.pulled(0, P.base.light) * (1 - w)
say('no whole steps, no floor at black', v)
say('replaced only where the pull itself is clipped', P.joined(widen=0))
for r in (1, 0, -1):
    pass

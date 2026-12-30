"""Why the null of the second measures failed: looked at after it, for no line. python -B why-null.py"""
import beside as B
import numpy as np
t, shut = B.lights(), np.load(B.OUT / 'guard.npy')
one, two, nxt = (np.array(t[n]) for n in range(3))
for name, a, b, c in (('the first against the second and the next', one, two, nxt), ('the second against the first and the next, which lie on both sides of it', two, one, nxt)):
    p = B.Pair(b, c, B.DN, shut)
    d = B.two(a, B.DN) - p.mid
    out = np.maximum(np.maximum(d - p.high, p.low - d), 0)
    print(name, '| green, hue: the middle of the difference', np.median(d, (1, 2)).round(3).tolist(), '| its size at 50, 90, 99 in 100', np.percentile(np.abs(d), (50, 90, 99), axis=(1, 2)).round(3).T.tolist(),
          '| share of px beyond both by a tenth', (out > .1).mean((1, 2)).round(4).tolist(), '| pieces with an edge', B.edged(p.pieces(a)))

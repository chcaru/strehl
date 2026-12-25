"""What tears the rims: torn px by kind, colour, and place. python why.py <window> <name> ..."""
import sys, os, numpy as np
W = sys.argv[1]; NM = sys.argv[2:]; sys.argv = ['x', W]
from pairlines import *
from pair import *
P = Pair(W); s = P.s; up = lambda a: s.upright(a[None].expand(12, *a.shape).contiguous())[..., 1]
def kinds(p):
    out = []
    for c in range(3): x = np.ascontiguousarray(p[..., c]).astype(np.float32); m = nd.median_filter(x, 5); m1 = np.maximum(m, 20); out.append(((x < .5 * m1 - 10) & k, (x > 2 * m1 + 10) & k))
    return out
for n in NM:
    p = A if n == 'today' else np.load(OUT / W / f'v-{n}.npy'); K = kinds(p); d = np.any([a for a, _ in K], 0); b = np.any([a for _, a in K], 0); g = K[1][0] | K[1][1]; y, x = np.mgrid[:A.shape[0], :A.shape[1]]
    only = sum(a.astype(int) + q for a, q in K) == 1; rb = (K[0][0] | K[0][1] | K[2][0] | K[2][1]) & ~g
    print('%-8s dark %.2f bright %.2f | red %.2f green %.2f blue %.2f, not in green %.2f | one colour only %.2f' % (n, *(100 * m.sum() / k.sum() for m in (d, b, K[0][0] | K[0][1], g, K[2][0] | K[2][1], rb, only))), flush=True)

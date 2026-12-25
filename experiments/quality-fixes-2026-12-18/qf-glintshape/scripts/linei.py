"""Line I: green of the sum before the last clamp, over 6 noise spreads under the least of all planes, where that least is over 40 DN.  python linei.py <window> <name> ...  (sum-<name>.npy, v-<name>.npy, m-<name>.npy)
Beside it, for pictures whose sum is not kept (round 4's), the share of px that equal the least plane: what the last clamp wrote."""
import sys, numpy as np
from common import OUT, REF, EDGE, window
W = sys.argv[1]; D = OUT / W; w = window(W); import bench; X, Y = w.where(0, 0); U = lambda a: w._stand(bench._picture(w, np.load(D / a)))[..., 1]; grid = lambda m: np.rot90(m).repeat(2, 0).repeat(2, 1)
lo = U('low.npy'); e = np.zeros(lo.shape, bool); h = 684 if W == 'dragonfly' else 300; e[h:-h, h:-h] = True; lit = e & (lo > 40); bound = lo - 6 * np.sqrt(1.8 + .4 * np.maximum(lo, 0)); S = {'today': (U('sum0.npy'), np.load(D / 'today.npy')[..., 1])}
for n in sys.argv[2:]: S[n] = np.load(D / f'sum-{n}.npy'), np.load(D / f'v-{n}.npy')[..., 1]
S['round 4'] = None, np.load(REF / f'{W}-q3-r4.npy')[..., 1]; r4 = grid(np.load(REF / f'{W}-q3-r4-mask.npy')) > .5
sets = {'where %s acts' % n: grid(np.load(D / f'm-{n}.npy')) > .5 for n in sys.argv[2:]} | {'where round 4 acts': r4, 'the window': np.ones_like(e)}
if W == 'scarab': sets |= {'%d,%d' % p: (lambda z: (z.__setitem__(np.s_[p[1] - Y - 12:p[1] - Y + 12, max(p[0] - X - 12, 0):p[0] - X + 12], True), z)[1])(np.zeros_like(e)) for p in ((3950, 3940), (4500, 4720))}
for word, m in sets.items():
    k = m & (lit if ',' not in word else lo > 0); a = m & e; print('%-9s %-22s %8d px (%.3f of the window) | sum under all planes: %s | as stillout counts it, over all px there: %s | written by the clamp: %s' % (W, word, k.sum(), k.sum() / e.sum(), ', '.join('%s %.3f' % (n, (s[0] < bound)[k].mean()) for n, s in S.items() if s[0] is not None), ', '.join('%s %.3f' % (n, ((s[0] < bound) & (lo > 40))[a].mean()) for n, s in S.items() if s[0] is not None), ', '.join('%s %.3f' % (n, (np.abs(s[1] - lo) < 1e-3)[k].mean()) for n, s in S.items())), flush=True)

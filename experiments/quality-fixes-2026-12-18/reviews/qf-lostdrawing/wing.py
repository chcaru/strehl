"""A. The engine's own folds with some planes only, at the wing: drawing kept in 40 px cells round 2960,3570 against the pair 102 and 103, and the px at the least of all planes."""
from lib import *
n = 'dragonfly'; x0, y0, *_ = frame(n); gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); band = lambda g: gb(g, .8) - gb(g, 2.5); a, b = (plane(n, numbers(n).index(k), (1,))[..., 0] for k in (102, 103)); A, B_ = band(a), band(b); low = np.load(L / n / 'low.npy', mmap_mode='r')[..., 1]
P = [(X, Y) for X in range(2700, 3101, 80) for Y in range(3330, 3691, 40)]; at = lambda X, Y, o: np.s_[Y - y0 - o - 20:Y - y0 - o + 20, X - x0 - o - 20:X - x0 - o + 20]; pr = lambda c: (A[c] * B_[c]).sum()
P = [p for p in P if pr(at(*p, 0)) / np.sqrt((A[at(*p, 0)] ** 2).sum() * (B_[at(*p, 0)] ** 2).sum()) > .8]; P0 = P
print(len(P), 'cells with drawing that planes 102 and 103 share')
F_ = {'today, 151 planes': arm(n, 'today'), 'planes 60 to 150': np.load(OUT / n / 'fold-wide.npy', mmap_mode='r'), 'planes 90 to 115': np.load(OUT / n / 'fold-near.npy', mmap_mode='r'), 'today without the clamp': arm(n, 'no clamp'), 'haze': arm(n, 'haze'), 'two reads': arm(n, 'pits')}
for k, v in F_.items():
    g = np.ascontiguousarray(v[..., 1]); d = band(g); s = lambda p: (d[at(*p, OFF)] * (A + B_)[at(*p, 0)]).sum() / 2 / pr(at(*p, 0)); q = [s(p) for p in P]; w = at(2960, 3570, OFF)
    print('%-24s wing 2960,3570 kept %.2f, middle light %.0f DN, at the least of all 151 planes %.0f %% of px | %d cells: middle %.2f, under half %d' % (k, s((2960, 3570)), np.median(g[w]), 100 * (g[w] <= low[w]).mean(), len(P), np.median(q), sum(v < .5 for v in q)))
near = np.array([(band(np.ascontiguousarray(F_['planes 90 to 115'][..., 1]))[at(*p, OFF)] * (A + B_)[at(*p, 0)]).sum() / 2 / pr(at(*p, 0)) for p in P]) >= .8
print('of them the near planes alone hold %d at 0.8 or more; of those under half with:' % near.sum())
for k, v in F_.items(): d = band(np.ascontiguousarray(v[..., 1])); q = np.array([(d[at(*p, OFF)] * (A + B_)[at(*p, 0)]).sum() / 2 / pr(at(*p, 0)) for p in P]); print('   %-24s %d, at 0.8 or more %d, middle %.2f' % (k, (q[near] < .5).sum(), (q[near] >= .8).sum(), np.median(q[near])))

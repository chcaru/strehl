"""(d) One table of the wing in both measures, on the merge and after the finish.   python -B reconcile.py
The lane's: 32 px square round 2960,3570, green, blur 1 less blur 4 px; share = its spread over plane 102's; likeness = correlation with it.
Mine: 40 px square, blur 0.8 less blur 2.5 px; slope on the mean of planes 102 and 103 over what the two share. Then the 35 cells of wing.py, the same for both pictures."""
from lib import *
n = 'dragonfly'; x0, y0, *_ = frame(n); gb = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s); mine = lambda g: gb(g, .8) - gb(g, 2.5); lane = lambda g: gb(g, 1.) - gb(g, 4.)
a, b = (plane(n, numbers(n).index(k), (1,))[..., 0] for k in (102, 103)); A, B, A4 = mine(a), mine(b), lane(a); at = lambda X, Y, o, h=20: np.s_[Y - y0 - o - h:Y - y0 - o + h, X - x0 - o - h:X - x0 - o + h]; pr = lambda c: (A[c] * B[c]).sum()
P = [(X, Y) for X in range(2700, 3101, 80) for Y in range(3330, 3691, 40)]; P = [p for p in P if pr(at(*p, 0)) / np.sqrt((A[at(*p, 0)] ** 2).sum() * (B[at(*p, 0)] ** 2).sum()) > .8]
s = lambda d, p, o: (d[at(*p, o)] * (A + B)[at(*p, 0)]).sum() / 2 / pr(at(*p, 0)); near = [p for p in P if s(mine(np.load('G:/strehl-work/qf-review-pitcard/py/out/dragonfly/fold-near.npy', mmap_mode='r')[..., 1]), p, OFF) >= .8]; w = 2960, 3570; BACK = np.linalg.inv(matrix(n).astype('f8')).astype('f4')
print(len(P), 'cells share, of them the near planes hold', len(near))
for name, v in [(f'{k}, {u}', f(n, k)) for k in ('today', 'card') for u, f in (('merge', arm), ('finished', fin))]:
    g = (np.asarray(v) @ BACK)[..., 1] if 'finished' in name else np.asarray(v[..., 1]); m, l = mine(g), lane(g); c, r = l[at(*w, OFF, 16)], A4[at(*w, 0, 16)]; q = np.array([s(m, p, OFF) for p in near])
    print('%-16s lane: share %.2f, likeness %.2f | mine: kept %.2f | %d cells: at 0.8 or more %d, under half %d, middle %.2f' % (name, c.std() / r.std(), np.corrcoef(c.ravel(), r.ravel())[0, 1], s(m, w, OFF), len(q), (q >= .8).sum(), (q < .5).sum(), np.median(q)))

"""The rule for unsure cells on made planes: where wrong cells bear each other out, and where right cells do not. No engine."""
import sys, importlib.util, numpy as np
S = 'C:/strehl-scratch/impl/wt/tb-review-s1b/scripts/'; sys.path.insert(0, S); sp = importlib.util.spec_from_file_location('t', S + 'test-bench-measure.py'); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T)
import bench; from bench.detail import blur; D = T.SIDE; crisp = blur(np.random.default_rng(6).standard_normal((D, D)), 1); crisp /= crisp.std()
def two(side, n=20):
    a = np.zeros((D, D)); a[96:96 + side, 96:96 + side] = 1; T.N = n
    try: return T.Stack(lambda q: a * (60 * crisp if q in (15, 16) else 2000 + 1000 * crisp if q in (2, 3) else 0))
    finally: T.N = 14
for side in (24, 48, 72, 120):
    w = two(side); good = w.planes[T.SHARP]; t = bench.texture(w, good); q = slice(4, 4 + side // 24)
    print('a dim glint (planes 55, 56) and a bright one over %d cells, picture = the true sharp plane 46 everywhere: %d named wrongly, counted as weak %d;' % ((side // 24) ** 2, (t.plane[q, q] >= 55).sum(), (t.weak & t.unsure).sum()), 'with plane=46 weak:', bench.texture(w, good, plane=46).weak.sum())
class Slope(T.Stack):
    def __init__(self, step, glint=True):
        lot = np.random.default_rng(5); n = 8 + 9 * step; self.numbers = [40 + k for k in range(n)]; r = lot.standard_normal((D, D)); self.skin = 200 + 40 * blur(r, 1) / blur(r, 1).std(); soft = [self.skin] + [blur(self.skin, 1.2 * d) for d in range(1, 9)]
        own = 3 + step * (np.arange(D) // 24); self.right = 40 + own[12::24]; self.planes = []
        for k in range(n):
            p = np.stack(soft)[np.minimum(np.abs(k - own), 8)[None, :], np.arange(D)[:, None], np.arange(D)[None, :]] + (2000 + 1000 * crisp if glint and k in (n - 3, n - 2) else 0) + 2 * lot.standard_normal((D, D)); self.planes.append(np.repeat(p[..., None], 3, 2).astype('f4'))
for step in (0, 2, 5, 6, 8):
    w = Slope(step); flat = T.colour(blur(w.skin, 4)); t = bench.texture(w, flat)
    print('a slope of %d planes a cell under a bright glint, all of it flat: 100 weak cells, plane right within 1 at %d; the print counts %d sure, %d not sure' % (step, (np.abs(t.plane - w.right) <= 1).sum(), (t.weak & t.sure).sum(), (t.weak & t.unsure).sum()))
# a change of cell= moves the line
w = Slope(4); flat = T.colour(blur(w.skin, 4))
for c in (12, 24, 48): t = bench.texture(w, flat, cell=c); print('a slope of 4 planes a 24 px, cell=%d: %d cells, counted sure %d, not sure %d' % (c, t.weak.size, (t.weak & t.sure).sum(), (t.weak & t.unsure).sum()))

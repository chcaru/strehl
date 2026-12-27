"""What the cure costs, by the bench's own calls: price, drawing and texture of two folds.     python price.py <window> <before> <after> [fine]   (with `fine` only the last figure)
And one figure of my own, `fine`: over cells of 24 px whose sharp plane two neighbours bear out, how like the sharp plane's detail of 2 to 3 px the merge's is, before and after
(the share of that plane's detail that is in it, and the correlation), for cells with and without light over white within 48 px."""
from common import *
import bench
from report import got, hot

if __name__ == '__main__':
    name, before, after = sys.argv[1:4]; w = opened(name); a, b = np.array(got(name, before)), np.array(got(name, after))
    if 'fine' not in sys.argv:
        p = bench.price(w, a, b); print(p, flush=True); p.save(str(OUT / f'price-{name}-{after}.png'))
        for n, v in ((before, a), (after, b)): print('drawing', n, bench.drawing(w, v), flush=True)
        print('texture', after, bench.texture(w, b), flush=True)
    ta = bench.texture(w, a); print('texture', before, ta, flush=True)
    d = hot(name); n = 24; H, W = (q // n for q in d.shape); K = np.asarray(ta.plane)[:H, :W]; sure = np.asarray(ta.sure)[:H, :W]
    hp = lambda v: v - cv2.GaussianBlur(v, (0, 0), .9)
    cell = lambda v: v[:H * n, :W * n].reshape(H, n, W, n).transpose(0, 2, 1, 3).reshape(H, W, n * n)
    A, B = cell(hp(a[..., 1])), cell(hp(b[..., 1])); r = np.full((2, 2, H, W), np.nan); index = {v: i for i, v in enumerate(w.numbers)}
    lim = cell(d).min(-1)
    for k in np.unique(K[sure]):
        i = index[int(k)]; P, V = w._both(i); m = sure & (K == k); s = cell(hp(P[..., 1]))[m]; v = cell(np.array(V))[m].mean(-1)
        ok = (s**2).mean(-1) > 6 * v
        for q, M in enumerate((A, B)):
            u = M[m]; c = (u * s).sum(-1); r[q, 0][m] = np.where(ok, c / (s**2).sum(-1), np.nan); r[q, 1][m] = np.where(ok, c / np.sqrt((s**2).sum(-1) * (u**2).sum(-1)), np.nan)
    for what, m in (('under 48 px from light over white', lim < 48), ('further off', lim >= 48)):
        g = m & np.isfinite(r).all((0, 1)); print('fine, %s, %d cells: share %.4f -> %.4f, alike %.4f -> %.4f; cells whose likeness fell by over 0.02: %d, rose: %d' % (
            what, g.sum(), np.median(r[0, 0][g]), np.median(r[1, 0][g]), np.median(r[0, 1][g]), np.median(r[1, 1][g]), (r[1, 1][g] < r[0, 1][g] - .02).sum(), (r[1, 1][g] > r[0, 1][g] + .02).sum()))
    f = np.nan_to_num(r[1, 1] - r[0, 1]); X, Y = w.where(0, 0)
    for what, o in (('fell most', f.ravel().argsort()[:8]), ('rose most', f.ravel().argsort()[::-1][:4])):
        print(what + ':', '; '.join('%d,%d (%.2f to %.2f, plane %d)' % (X + (q % W) * n + 12, Y + (q // W) * n + 12, r[0, 1].flat[q], r[1, 1].flat[q], K.flat[q]) for q in o))

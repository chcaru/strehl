"""One picture against today's: texture at every block, the ground in rings, foreign light, kept grain in cells of 48 px. For a window of any size.
WIN=.. python evaluate.py <name> ..."""
import sys, numpy as np, cv2, replay as r, blocks as b
from scipy import ndimage as nd
G = b.Gs; band = b.fine; K = 48
def cut(v): h, w = v.shape[0] // K, v.shape[1] // K; return v[:h * K, :w * K].reshape(h, K, w, K).mean((1, 3), dtype=np.float64)
def big(m, shape): o = np.zeros(shape, m.dtype); q = np.kron(m, np.ones((K, K), m.dtype)); o[:q.shape[0], :q.shape[1]] = q; return o
def prepare():
    """The lane's (and the pitfloor review's) count of foreign light and of kept grain, its numbers, written for any window."""
    w = r.window(); n = len(w.frames); today = np.load(r.G / 'out/my-rule.npy')[..., 1]; F = b.Lazy(w) if r.W == 'dragonfly' else np.load(r.G / 'out/fine.npy', mmap_mode='r'); sh = today.shape; best = pair = None; far = np.zeros(sh, np.float32); last = None
    for k in range(n):
        d = np.asarray(F[k]); far = np.maximum(far, G(np.ascontiguousarray(w.planes[k][..., 1]), 1.5))
        if last is not None:
            c = cut(d * last) - cut(d) * cut(last)
            if best is None: best, pair = np.full(c.shape, -1e9), np.zeros(c.shape, int)
            m = c > best; best[m], pair[m] = c[m], k - 1
        last = d
    P = big(pair, sh); top = np.zeros(sh, np.float32); A, B = top.copy(), top.copy()
    for k in range(n):
        near = np.abs(P - k) <= 8
        if near.any(): v = np.ascontiguousarray(w.planes[k][..., 1]); A[P == k], B[P == k - 1] = v[P == k], v[P == k - 1]; g = G(v, 1.5); top[near] = np.maximum(top[near], g[near])
    a, bb = band(A), band(B); cv = lambda p, q: cut(p * q) - cut(p) * cut(q); rr = cv(a, bb) / np.sqrt(np.maximum(cv(a, a) * cv(bb, bb), 1e-12)); ok = (rr >= .5) & (cut(A) > 5) & (pair > 1) & (pair < n - 3); e = 15 if r.W == 'dragonfly' else 4; ok[:e], ok[-e:], ok[:, :e], ok[:, -e:] = [False] * 4
    lab, k_ = nd.label(nd.gaussian_filter(today.astype(float), 6) < 8); sizes = nd.sum(np.ones(sh), lab, range(1, k_ + 1)) if k_ else [0]; ground = lab == 1 + int(np.argmax(sizes)) if k_ else np.zeros(sh, bool)
    skin = ~ground & (far > 5); e = 684 if r.W == 'dragonfly' else 32; skin[:e], skin[-e:], skin[:, :e], skin[:, -e:] = [False] * 4; np.savez(r.G / 'out/ev.npz', A=A, B=B, top=top, ok=ok, pair=pair, skin=skin, ground=ground)
z = None
def get():
    global z
    if not (r.G / 'out/ev.npz').exists(): prepare()
    z = z or dict(np.load(r.G / 'out/ev.npz')); return z
def foreign(v): g = v[..., 1].astype(np.float32); f = G(g, 1.5) > np.maximum(1.2 * get()['top'], z['top'] + 3); return 100 * f[z['skin']].mean(), 100 * f[big(z['ok'], g.shape)].mean()
def kept(v):
    A, B = get()['A'], z['B']; al, bl = band(A) / np.maximum(G(A, 3), 1), band(B) / np.maximum(G(B, 3), 1); cov = lambda p, q: cut(p * q) - cut(p) * cut(q); g = v[..., 1].astype(np.float32); x = band(g) / np.maximum(G(g, 3), 1); return (cov(x, al) + cov(x, bl)) / 2 / np.maximum(cov(al, bl), 1e-12)
def rings(v, base):
    g = get()['ground']; d = nd.distance_transform_edt(g); out = []
    for a, e in ((0, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 9999)):
        m = g & (d > a) & (d <= e); out.append((v[m].astype(float) - base[m]).mean(0) if m.any() else np.zeros(3))
    return np.array(out)
def report(names):
    base = np.load(r.G / 'out/my-rule.npy'); q = np.load(r.G / 'out/blocks.npz'); ok = b.usable(q) & (np.abs(q['s1'] - q['s2']) <= 5); s0, a0 = b.judge(base); good0 = (s0 >= .5) & (a0 >= .5); flat = ok & ~good0 & (q['clamp'] > .5); k0 = kept(base); f0 = foreign(base)
    print('today: %d blocks judged, %d fail, %d flat; foreign light %.3f %.3f %%; ground %d px; %d cells of 48' % (ok.sum(), (ok & ~good0).sum(), flat.sum(), *f0, z['ground'].sum(), z['ok'].sum()))
    for n in names:
        v = np.load(r.G / f'out/{n}.npy'); s, a = b.judge(v); good = (s >= .5) & (a >= .5); k = kept(v); R = rings(v, base); f = foreign(v); d = np.abs(v - base); oo = z['ok']
        two = ''
        if r.W == 'beetle':
            import measure as M
            two = 'P1 %.2f %.2f P2 %.2f %.2f | ' % sum((M.score(v[..., 1][M.at(bx, 0)].astype(float), np.load(r.G / f'out/place-{p}.npz')['ref'], np.load(r.G / f'out/place-{p}.npz')['m']) for p, bx in M.BOX.items()), ())
        print('%-10s %sflat blocks mended %.2f, blocks that pass today and now fail %d (%.2f %%) | ground worst ring %.3f DN | foreign %.3f %.3f %% | kept grain over 0.1: up %d down %d | changed by over 0.5 DN %.1f %%, over 5 DN %.1f %%'
              % (n, two, good[flat].mean() if flat.any() else np.nan, (ok & good0 & ~good).sum(), 100 * (~good)[ok & good0].mean(), np.abs(R).max(), *f, (k - k0 > .1)[oo].sum(), (k - k0 < -.1)[oo].sum(), 100 * (d > .5).mean(), 100 * (d > 5).mean()), flush=True)
if __name__ == '__main__': report(sys.argv[1:])

"""Every block of 24 px of a window: its sharp plane by two picks, how a picture holds that plane's grain there, and what the cause needs to know.
WIN=.. python blocks.py prepare      keeps out/blocks.npz (from the planes and today's merge alone)"""
import sys, numpy as np, cv2, replay as r
C = 24; Gs = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE); fine = lambda v: Gs(v, .8) - Gs(v, 3)
def shape(a): return a.shape[0] // C, a.shape[1] // C
def cut(v): h, w = shape(v); return v[:h * C, :w * C].reshape(h, C, w, C).mean((1, 3), dtype=np.float64)
def big(m, like): return np.kron(m, np.ones((C, C), m.dtype))
class Lazy:
    """the fine detail of a plane, made when asked: the disk has no room for all"""
    def __init__(s, w): s.w = w
    def __getitem__(s, k): return fine(np.ascontiguousarray(s.w.planes[int(k)][..., 1]))
    def __setitem__(s, k, v): pass
def prepare():
    w = r.window(); n = len(w.frames); lo = r.upright(w, np.load(r.G / 'out/lo.npy'))[..., 1]; today = np.load(r.G / 'out/my-rule.npy')[..., 1]
    H, Wd = shape(today); L = np.zeros((n, H, Wd), np.float32); V = L.copy(); Cv = L.copy(); last = None; lazy = r.W == 'dragonfly'; F = Lazy(w) if lazy else np.lib.format.open_memmap(r.G / 'out/fine.npy', 'w+', np.float32, (n, *today.shape))
    for k in range(n):
        v = np.ascontiguousarray(w.planes[k][..., 1]); f = fine(v); F[k] = f; L[k] = cut(v); V[k] = cut(f * f) - cut(f) ** 2
        if last is not None: Cv[k - 1] = cut(f * last) - cut(f) * cut(last)
        last = f
    dim = L <= 1.5 * L.min(0); con = np.where(dim, Cv / np.maximum(L, 1) ** 2, -1); s2 = con[:-1].argmax(0); ii, jj = np.indices((H, Wd)); s2 = np.where(V[s2 + 1, ii, jj] / np.maximum(L[s2 + 1, ii, jj], 1) ** 2 > V[s2, ii, jj] / np.maximum(L[s2, ii, jj], 1) ** 2, s2 + 1, s2)
    z = np.load(r.G / 'engine-rule.npz'); mid = np.arange(H) * C + C // 2, np.arange(Wd) * C + C // 2; num = {p: q for q, p in enumerate(w.numbers)}
    wn = np.array([z['winner'][k][np.ix_(*mid)] for k in range(8)]); wn = np.vectorize(lambda p: num.get(p, -1))(wn); s1 = wn[4]
    nx = np.minimum(s2 + 1, n - 1); a, b = Cv[np.minimum(s2, nx - 1), ii, jj], V[s2, ii, jj] * V[nx, ii, jj]; common = a / np.sqrt(np.maximum(b, 1e-12))
    ref = np.zeros_like(today); refl = ref.copy(); P = np.zeros(today.shape, np.int32); P[:H * C, :Wd * C] = big(s2, None)
    for k in np.unique(s2): m = P == k; ref[m] = F[k][m]; refl[m] = np.ascontiguousarray(w.planes[k][..., 1])[m]
    far = np.array([np.abs(np.arange(n) - s) > 8 for s in s2.ravel()]).T.reshape(n, H, Wd); G = np.where(far, L, 0).max(0) / np.maximum(L[s2, ii, jj], 1); Gk = np.where(far, L, 0).argmax(0)
    np.savez(r.G / 'out/blocks.npz', s1=s1, s2=s2, common=common, light=L[s2, ii, jj], G=G, Gk=Gk, clamp=cut((np.abs(today - lo) < 1e-3).astype(np.float32)), winners=wn, ref=ref, refl=refl, bn=np.sqrt(np.maximum(V[s2, ii, jj], 0)), Lmin=L.min(0))
def judge(v):
    """strength, alike of each block against its sharp plane (green)"""
    z = np.load(r.G / 'out/blocks.npz'); f = fine(np.ascontiguousarray(v[..., 1] if v.ndim == 3 else v)); q = z['ref']; cv = lambda a, b: cut(a * b) - cut(a) * cut(b); a, b = cv(f, f), cv(q, q)
    return np.sqrt(np.maximum(a, 0) / np.maximum(b, 1e-9)), cv(f, q) / np.sqrt(np.maximum(a * b, 1e-12))
def usable(z, rim=300):
    if r.W == 'dragonfly': rim = 684
    H, W = z['s1'].shape; ok = np.zeros((H, W), bool); e = -(-rim // C); ok[e:-e, e:-e] = True; return ok & (z['light'] > 20) & (z['common'] > .7) & (z['s2'] > 1) & (z['s2'] < z['s2'].max() + 1)
if __name__ == '__main__': prepare()

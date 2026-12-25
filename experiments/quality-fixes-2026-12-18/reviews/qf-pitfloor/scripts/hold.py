"""The proposed form on stacks that did not make it, by the measures of this review.    FOLD_DEV=cpu python -B hold.py <tag> ...      (light, under 3 GB)
Tags: dfly2, weevil0, close0, dfly0, beP (the lane's replay arms, stage/small-*-next.npz, cost-*.npz) and scarab, beetle (keep-replay.npz, with the engine's own folds beside).
Reference, my own code: in a cell of 48 px the pair of neighbouring planes with the most common grain, chosen from the planes alone; judged with r 0.5 and more, light over 5 DN, pair not at an end.
  held      lost cell (kept under 0.7 today) with grain over 0.7 in DN at r over 0.8, and foreign light in at most 2 % of its px
  foreign   px over the brightest of the 17 planes round the pair by 20 % and 3 DN (Gauss 1.5 px); dark: under the darkest of them likewise
  light     cell's light over plane A's
  calm      the ten judged 96 px blocks with the least fine contrast that are lit (small.py's rule, without its named places): the light of 6 px over A's, before and after"""
import sys
import cv2
import numpy as np
sys.path[:0] = ['C:/strehl-scratch/impl/wt/qf-pitfloor/experiments/quality-fixes-2026-12-18/qf-pitfloor/scripts', 'C:/strehl-scratch/impl/wt/tb3-window/scripts']
import fold      # noqa: E402
import own       # noqa: E402
St = 'G:/strehl-work/qf-pitfloor/stage/'
Kp = own.OUT + 'keep/'
C = 48
G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE)      # noqa: E731
band = lambda v: G(v, .8) - G(v, 3)      # noqa: E731


def stack(tag):
    if tag in ('scarab', 'beetle'):
        import bench
        w = bench.Window('G:/strehl-work/tb3-window/store2/' + tag)
        eng = lambda a: fold.picture(np.fromfile(Kp + '%s-%s' % (tag, a), '<f4').reshape(12, *w.about['rect'][:1:-1]), 1)      # noqa: E731
        arms = {'ENGINE today': eng('off/light-card.f32'), 'ENGINE haze rule': eng('haze/light-card.f32'), 'ENGINE per-level': eng('level/light-processor.f32')}
        z = np.load(Kp + tag + '-replay.npz')
        arms |= {n: z[n][1] for n in z.files}
        return len(w.frames), lambda j: fold.picture(w._read(j)[:12], 1), arms, arms['ENGINE today']
    fold.CUT.clear()
    S = fold.opened(tag)
    z = np.load(St + ('cost-%s.npz' if tag == 'dfly0' else 'small-%s-next.npz') % tag)
    return S.n, lambda j: fold.picture(np.array(S.raw(j)[:12]), 1), {n: z[n] for n in z.files if z[n].ndim == 2 and n != 'rule'}, fold.picture(S.device(), 1)


def main(tag):
    n, green, arms, dev = stack(tag)
    H, W = dev.shape
    R, K = H // C, W // C
    cut = lambda v, q=C: v[:H // q * q, :W // q * q].reshape(H // q, q, W // q, q).mean((1, 3), dtype=np.float64)      # noqa: E731
    cov = lambda a, b: cut(a * b) - cut(a) * cut(b)      # noqa: E731
    best, pair, last = np.full((R, K), -1e9), np.zeros((R, K), int), None
    for j in range(n):
        d = band(green(j))
        if last is not None:
            c = cov(d, last)
            m = c > best
            best[m], pair[m] = c[m], j - 1
        last = d
    big = lambda v: np.pad(np.kron(v, np.ones((C, C), v.dtype)), ((0, H - C * R), (0, W - C * K)), mode='edge')      # noqa: E731
    P = big(pair)
    A, B, top, low = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), np.full((H, W), 1e9, np.float32)
    for j in range(n):
        near = np.abs(P - j) <= 8
        if near.any():
            v = green(j)
            A[P == j], B[P == j - 1] = v[P == j], v[P == j - 1]
            v = G(v, 1.5)
            top[near], low[near] = np.maximum(top[near], v[near]), np.minimum(low[near], v[near])
    a, b = band(A), band(B)
    l3 = G(A, 3)          # calm px only, as in clampcause.py, so that no glint carries a figure
    med = np.median(l3[:R * C, :K * C].reshape(R, C, K, C), (1, 3)).astype(np.float32)
    mask = (cv2.dilate((l3 > 2 * big(med)).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0).astype(np.float32)
    share = cut(mask)
    mc = lambda v: cut(v * mask) / np.maximum(share, 1e-3)      # noqa: E731
    cm = lambda p, q: mc(p * q) - mc(p) * mc(q)      # noqa: E731
    base = cm(a, b)
    r = base / np.sqrt(np.maximum(cm(a, a) * cm(b, b), 1e-12))
    LA = cut(A)
    ok = (r >= .5) & (share > 500 / C ** 2) & (LA > 5) & (pair > 1) & (pair < n - 3)
    e = 4 if tag in ('scarab', 'beetle') else 2
    ok[:e], ok[-e:], ok[:, :e], ok[:, -e:] = [False] * 4
    same = cut((np.abs(arms['today'] - dev) > .05 * np.maximum(dev, 5)).astype(np.float32)) < .05
    al, bl = a / np.maximum(G(A, 3), 1), b / np.maximum(G(B, 3), 1)

    def kept(v):
        x = band(v) / np.maximum(G(v, 3), 1)
        return (cov(x, al) + cov(x, bl)) / 2 / np.maximum(cov(al, bl), 1e-12)
    k0 = kept(dev)
    print('%s: %d planes, %d judged cells; the replay stands at %d of them; lost there %d' % (tag, n, ok.sum(), (ok & same).sum(), (ok & same & (k0 < .7)).sum()))
    ok &= same
    lost = ok & (k0 < .7)
    q = 2 * C
    f = cut(np.abs(band(arms['today'])) / np.maximum(G(arms['today'], 6), 8), q)
    lit = (cut(G(A, 6), q) > 40) & (ok[:R // 2 * 2, :K // 2 * 2].reshape(R // 2, 2, K // 2, 2).all((1, 3)))
    calm = [divmod(i, f.shape[1]) for i in np.argsort(np.where(lit, f, 9), axis=None)[:10] if lit.flat[i]]
    kr = kept(arms['rule cf'])
    for name, v in arms.items():
        v = v.astype(np.float32)
        d = band(v)
        s = (cm(d, a) + cm(d, b)) / 2
        g, rr = s / np.maximum(base, 1e-9), s / np.sqrt(np.maximum(cm(d, d) * base, 1e-12))
        x = G(v, 1.5)
        fo, da = cut((x > np.maximum(1.2 * top, top + 3)).astype(np.float32)), cut((x < np.minimum(low / 1.2, low - 3)).astype(np.float32))
        h = (g > .7) & (rr > .8) & lost
        L, k = cut(v) / np.maximum(LA, 1), kept(v)
        y = [np.abs(G(v, 6) - G(A, 6))[i * q:i * q + q, p * q:p * q + q].mean() / G(A, 6)[i * q:i * q + q, p * q:p * q + q].mean() for i, p in calm]
        print('  %-20s held %3d (untested %3d) | foreign, %% of px: lost %5.2f all %5.2f | dark, all %5.2f | light off by over 10 %%: lost %.2f, all %.3f | kept against the haze replay by 0.1: better %3d worse %3d | alike %.3f | calm: off the plane by %s' % (
            name, (h & (fo <= .02)).sum(), h.sum(), 100 * fo[lost].mean() if lost.any() else -1, 100 * fo[ok].mean(), 100 * da[ok].mean(), (np.abs(L - 1) > .1)[lost].mean() if lost.any() else -1,
            (np.abs(L - 1) > .1)[ok].mean(), (k - kr > .1)[ok].sum(), (k - kr < -.1)[ok].sum(), np.median(rr[ok]), ' '.join('%.3f' % t for t in sorted(y))), flush=True)
    np.savez_compressed(own.OUT + 'out/hold-%s.npz' % tag, pair=pair, r=r, ok=ok, lost=lost, A=A, top=top, low=low)


for t in sys.argv[1:]:
    main(t)

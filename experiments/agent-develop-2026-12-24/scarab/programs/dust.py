"""dust.py find | fill: loose crumbs off the head, shield, tail and legs. The crust inside the wing cases' pits is not touched.

find: at half size. A crumb is pale (all three colours close), brighter than what lies round it, and at least
hands.DUST_WIDE px across in every direction. Hairs are thinner and stay; so do the punctures' own small pale stars.
fill: each crumb gives way to its surroundings (finest scale first, in log light) with the grain of a clean place beside it.
Writes up-clean.npy and drawn.npy, the mask of every filled pixel.
"""
import sys, numpy as np, cv2
from place import D
import hands
cv2.setNumThreads(4)
VEIL = np.array([0, .0004, .0009], np.float32)
disc = lambda d: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(d) | 1,) * 2)


def poly(points, shape, scale):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.round(np.array(points, float)[:, ::-1] * scale).astype(np.int32)], 1); return m


def find():
    m = np.load(D + 'up.npy', mmap_mode='r'); H, W = m.shape[0] // 2, m.shape[1] // 2
    v = np.empty((H, W, 3), np.float32)
    for y in range(0, H * 2, 512): v[y // 2:y // 2 + 256] = cv2.resize(np.asarray(m[y:y + 512]) - VEIL, (W, min(256, H - y // 2)), interpolation=cv2.INTER_AREA)
    body = cv2.resize(np.load(D + 'body.npy'), (W, H), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(np.maximum(v, 0), (0, 0), 1.0); hi, lo = s.max(-1), s.min(-1); pale = lo / (hi + 4e-4)
    Y = np.log2(np.maximum(v @ np.array([.3, .5, .2], np.float32), 0) + 8e-4); Ys = cv2.GaussianBlur(Y, (0, 0), 1.0)
    bg = cv2.GaussianBlur(cv2.morphologyEx(cv2.resize(Ys, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.MORPH_OPEN, disc(27)), (0, 0), 4)
    bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_LINEAR); ex = Ys - bg
    keep = np.zeros((H, W), np.uint8)
    for p in hands.NO_DUST.values(): keep |= poly(p, (H, W), .5)
    wings = cv2.dilate(poly(hands.WINGS, (H, W), .5), disc(61))              # also the bright rim round the wing cases
    ok = (body > 0) & (keep == 0) & (wings == 0)
    # only what is thick: a compact pale patch at least DUST_WIDE px across. The punctures' own small stars and hairs fall through
    thick = cv2.morphologyEx(((ex > hands.DUST_OVER) & (pale > hands.DUST_PALE) & ok).astype(np.uint8), cv2.MORPH_OPEN, disc(hands.DUST_WIDE / 2))
    near = cv2.dilate(thick, disc(13))
    grow = (near > 0) & (ex > hands.DUST_OVER * .4) & (pale > hands.DUST_PALE * .7) & ok
    n, lab, st, _ = cv2.connectedComponentsWithStats(grow.astype(np.uint8), connectivity=8)
    good = np.bincount(lab.ravel(), thick.ravel(), n) > 0; good[0] = False
    # only a loose crumb with clean skin all round it is covered: small, away from the outline and from other crumbs. The
    # crusts at the joints stay (they step back in tone); a fill there would be a guess
    deep = cv2.distanceTransform((body > 0).astype(np.uint8), cv2.DIST_L2, 5); every = good[lab]; crust = cv2.boxFilter(every.astype(np.float32), -1, (61, 61))
    for i in np.flatnonzero(good):
        x, y, w, h, A = st[i]; q = lab[y:y + h, x:x + w] == i
        if max(w, h) > hands.DUST_LONG / 2 or deep[y:y + h, x:x + w][q].min() < 6 or crust[y:y + h, x:x + w][q].mean() > .28: good[i] = False; continue
        # and only on plain skin: the ring round it has one brightness and one colour, or the fill would be mush
        Y0, Y1, X0, X1 = max(y - 12, 0), y + h + 12, max(x - 12, 0), x + w + 12; q = (lab[Y0:Y1, X0:X1] == i).astype(np.uint8)
        ring = (cv2.dilate(q, disc(21)) > 0) & (cv2.dilate(q, disc(7)) == 0) & (body[Y0:Y1, X0:X1] > 0); c = (s[Y0:Y1, X0:X1] / (hi[Y0:Y1, X0:X1, None] + 4e-4))[ring]
        if ring.sum() < 60 or Ys[Y0:Y1, X0:X1][ring].std() > hands.DUST_PLAIN[0] or c.std(0).max() > hands.DUST_PLAIN[1]: good[i] = False
    d = cv2.dilate(good[lab].astype(np.uint8), disc(5))
    for (r, c), (a, b) in hands.DUST_ALSO: cv2.ellipse(d, (c // 2, r // 2), (b // 2, a // 2), 0, 0, 360, 1, -1)
    np.save(D + 'dust-half.npy', d)
    print('crumbs %d, %.2f %% of the animal' % (good.sum(), 100 * d.sum() / body.sum()))
    u = np.clip(s * 24, 0, None); u = (u / (1 + u.max(-1, keepdims=True))).clip(0, 1) ** .45
    e = d - cv2.erode(d, disc(3)); u[e > 0] = [1, 0, .3]; cv2.imwrite(D + 'look/dust.png', (u[..., ::-1] * 255).astype(np.uint8))


def fill():
    m = np.load(D + 'up.npy', mmap_mode='r'); H, W = m.shape[:2]; d2 = np.load(D + 'dust-half.npy')
    out = np.lib.format.open_memmap(D + 'up-clean.npy', mode='w+', dtype=np.float32, shape=m.shape); full = np.zeros((H, W), np.uint8); P = 200; u = .003
    al = np.load(D + 'alpha.npy', mmap_mode='r')
    for y in range(0, H, 512):
        a, b = max(0, y - P), min(H, y + 512 + P); v = np.array(m[a:b])
        k = cv2.resize(d2[a // 2:b // 2], (W, b - a), interpolation=cv2.INTER_LINEAR)
        if not k.any(): out[y:y + 512] = v[y - a:y - a + 512]; continue
        e = np.arcsinh(np.maximum(v, -.02) / u).astype(np.float32); an = (np.asarray(al[a:b]) > 200).astype(np.float32); ok = (1 - k) * an
        f = np.zeros_like(e); left = np.ones(k.shape, np.float32)
        for sg in (2.5, 5, 10, 20, 40):
            w = cv2.GaussianBlur(ok, (0, 0), sg); t = np.clip(w / .3, 0, 1) * left
            f += (cv2.GaussianBlur(e * ok[..., None], (0, 0), sg) / np.maximum(w, 1e-4)[..., None]) * t[..., None]; left -= t
        f += e * left[..., None]
        lowk = np.maximum(cv2.GaussianBlur(ok, (0, 0), 6), 1e-3); hp = np.where(ok[..., None] > 0, e - cv2.GaussianBlur(e * ok[..., None], (0, 0), 6) / lowk[..., None], 0)
        g = np.zeros_like(e); need = k > 0
        for dy, dx in ((0, 38), (0, -38), (34, 0), (-34, 0), (60, 45), (-60, -45)):          # the first clean neighbour that is free of crumbs
            o = np.roll(ok, (dy, dx), (0, 1)); use = need & (o > 0); g[use] = np.roll(hp, (dy, dx), (0, 1))[use]; need &= ~use
        q = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 1.0)[..., None]; q = np.maximum(q, k[..., None])
        r = np.where(q > .02, e + (f + np.clip(g, -.9, .9) - e) * q, e); r = np.where(q > .02, np.sinh(r) * u, v)
        out[y:y + 512] = r[y - a:y - a + 512]; full[y:min(y + 512, H)] = (q[..., 0] > .02)[y - a:min(y + 512, H) - a]
    out.flush(); np.save(D + 'drawn.npy', full); print('filled: %.2f %% of the animal' % (100 * full.sum() / np.load(D + 'body.npy').sum()))


if __name__ == '__main__':
    for s in sys.argv[1:]: dict(find=find, fill=fill)[s]()



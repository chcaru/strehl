"""dust.py find | fill: loose crumbs off the head, shield, tail and legs. The crust inside the wing cases' pits is not touched.

find: at half size. A crumb is pale (all three colours close), brighter than what lies round it, and at least
hands.DUST_WIDE px across in every direction. Hairs are thinner and stay; so do the punctures' own small pale stars.
fill: each crumb gives way to its surroundings (finest scale first, in log light) with the grain of a clean place beside it.
Writes up-clean.npy and drawn.npy, the mask of every filled pixel.
"""
import sys, os, json, numpy as np, cv2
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
    nn, ll, _, _ = cv2.connectedComponentsWithStats(d)                       # what a look at each found one showed to be the animal's own: left alone
    for r, c in hands.DUST_LEAVE:
        q = ll[max(r // 2 - 4, 0):r // 2 + 5, max(c // 2 - 4, 0):c // 2 + 5]; q = q[q > 0]
        if len(q): d[ll == np.bincount(q).argmax()] = 0
        else: print('nothing to leave at', r, c)
    np.save(D + 'dust-half.npy', d)
    print('left to fill: %d' % (cv2.connectedComponents(d)[0] - 1))
    print('crumbs %d, %.2f %% of the animal' % (good.sum(), 100 * d.sum() / body.sum()))
    u = np.clip(s * 24, 0, None); u = (u / (1 + u.max(-1, keepdims=True))).clip(0, 1) ** .45
    e = d - cv2.erode(d, disc(3)); u[e > 0] = [1, 0, .3]; cv2.imwrite(D + 'look/dust.png', (u[..., ::-1] * 255).astype(np.uint8))


def fill():
    """each crumb by itself: the wide light under it is carried in from its clean surroundings, and the grain comes whole from
    one clean place beside it. No colour may fall under the darkest of the surroundings, so no speck and no ring is left."""
    m = np.load(D + 'up.npy', mmap_mode='r'); H, W = m.shape[:2]; k = cv2.resize(np.load(D + 'dust-half.npy'), (W, H), interpolation=cv2.INTER_NEAREST)
    k = cv2.dilate(k, disc(5)); al = np.load(D + 'alpha.npy', mmap_mode='r'); full = np.zeros((H, W), np.uint8); u = .003; P = 150
    out = np.lib.format.open_memmap(D + 'up-clean.npy', mode='w+', dtype=np.float32, shape=m.shape)
    for y in range(0, H, 512): out[y:y + 512] = m[y:y + 512]
    n, lab, st, c = cv2.connectedComponentsWithStats(k); left = []
    kept = json.load(open(D + 'sources.json')) if os.path.exists(D + 'sources.json') else {}; used = {}      # the source of the chosen picture, for each crumb that has one: x,y -> dx, dy
    for i in range(1, n):
        x, y, w, h, _ = st[i]; Y0, Y1, X0, X1 = max(y - P, 0), min(y + h + P, H), max(x - P, 0), min(x + w + P, W); v = np.asarray(m[Y0:Y1, X0:X1]); q = lab[Y0:Y1, X0:X1] == i
        clean = (cv2.erode((np.asarray(al[Y0:Y1, X0:X1]) > 250).astype(np.uint8), disc(5)) > 0) & (k[Y0:Y1, X0:X1] == 0); ok = clean.astype(np.float32)
        ring = clean & (cv2.dilate(q.astype(np.uint8), disc(31)) > 0); low = np.percentile(v[ring], 3, axis=0)
        e = np.arcsinh(np.maximum(v, low) / u).astype(np.float32); f = np.zeros_like(e); rest = np.ones(q.shape, np.float32)
        for sg in (3, 6, 12, 24, 48):
            g = cv2.GaussianBlur(ok, (0, 0), sg); t = np.clip(g / .3, 0, 1) * rest; f += (cv2.GaussianBlur(e * ok[..., None], (0, 0), sg) / np.maximum(g, 1e-4)[..., None]) * t[..., None]; rest -= t
        f = cv2.GaussianBlur(f, (0, 0), 3); wide = cv2.GaussianBlur(e * ok[..., None], (0, 0), 6) / np.maximum(cv2.GaussianBlur(ok, (0, 0), 6), 1e-3)[..., None]; hp = e - wide
        soft = cv2.GaussianBlur(q.astype(np.float32), (0, 0), 1.6); soft = np.clip(np.maximum(soft, q) , 0, 1); need = soft > .02; r, cc = np.nonzero(need); best = None
        name = '%d,%d' % (int(c[i][0]), int(c[i][1])); pin = next((v for q, v in kept.items() if max(abs(int(t) - o) for t, o in zip(q.split(','), c[i])) < 12), None)
        for dy in range(-120, 121, 12):                       # the clean place whose light and colour are nearest to those round the crumb
            for dx in range(-120, 121, 12):
                if pin and [dx, dy] != pin: continue
                a, b = r + dy, cc + dx
                if a.min() < 0 or b.min() < 0 or a.max() >= q.shape[0] or b.max() >= q.shape[1] or not clean[a, b].all(): continue
                far = np.abs(wide[a, b].mean(0) - f[r, cc].mean(0)).sum() + .5 * abs(hp[a, b].std() - hp[ring].std()) + 1.5 * hp[a, b].std() + .5 * np.abs(hp[a, b]).max() + .001 * np.hypot(dy, dx)
                if best is None or far < best[0]: best = (far, a, b); used[name] = [dx, dy]
        if best is None: left.append((int(c[i][1]), int(c[i][0]))); continue      # no clean place beside it: the crumb stays
        z = np.zeros_like(e); t = hp[best[1], best[2]]; o = t.mean(-1, keepdims=True); z[r, cc] = np.clip(o, -.5, 1.) + np.clip(t - o, -.25, .25); w3 = soft[..., None]; o = np.maximum(np.sinh(f + z) * u, low)
        big = out[Y0:Y1, X0:X1]; big[need] = (v * (1 - w3) + o * w3)[need]; full[Y0:Y1, X0:X1][need] = 1
    json.dump(used, open(D + 'sources-used.json', 'w'))
    out.flush(); np.save(D + 'drawn.npy', full); print('filled: %d crumbs, %.2f %% of the animal; left as they are: %s' % (n - 1 - len(left), 100 * full.sum() / np.load(D + 'body.npy').sum(), left))


if __name__ == '__main__':
    for s in sys.argv[1:]: dict(find=find, fill=fill)[s]()

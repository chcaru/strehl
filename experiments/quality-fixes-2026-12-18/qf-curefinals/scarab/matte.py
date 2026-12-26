"""matte.py: the animal's outline at full size, from colour alone. No hand traced anything here.

The ground has almost no red: 0.0003 far away, 0 or less beside the animal. The shell has red nearly everywhere; blue claws
are far brighter in blue than the ground's veil. s = the strongest sign of the three. Sure animal: s smoothed > HI in one
large piece; it grows through s > LO (hairs, soft claw tips) as long as it stays joined. Then the light that a bright rim
throws on the ground beside it is peeled off from outside: what is under GLOW of the brightest thing within 45 px.
"""
import numpy as np, cv2, time, sys
cv2.setNumThreads(4)
from place import D
HI, LO, GLOW, THIN = .0016, .00075, .030, 1.6


def sign(a): return np.clip(np.maximum(np.maximum(a[..., 0], (a[..., 1] - .0011) * .8), (a[..., 2] - .0024) * .6), -.001, None)


def keep(b, ok, conn=8):
    n, lab, st, _ = cv2.connectedComponentsWithStats(b, connectivity=conn); g = ok(n, lab, st); g[0] = False
    return g[lab].astype(np.uint8)


def main():
    t0 = time.time(); m = np.load(D + 'up.npy', mmap_mode='r'); H, W = m.shape[:2]
    s = np.empty((H, W), np.float32); top = np.empty((H // 8, W // 8), np.float32)
    for y in range(0, H, 512):
        a = sign(np.asarray(m[y:y + 512])); s[y:y + 512] = np.minimum(a, .3)
        q = np.asarray(m[y:y + 512]); r = np.clip(np.maximum(q[..., 0], .3 * q[..., 1]), 0, 1)      # by red: a blue claw throws none on its own dark skin
        top[y // 8:y // 8 + a.shape[0] // 8] = cv2.resize(cv2.GaussianBlur(r, (0, 0), 2.), (W // 8, a.shape[0] // 8), interpolation=cv2.INTER_AREA)
    # thin faint bristles and dim claw tips: weak, but with more red than the ground 20 px away, and colourless, which the glow
    # of a gold, green or blue rim never is
    f = np.empty((H, W), np.float32); grey, plain, stain = np.empty((3, H, W), np.uint8)
    for y in range(0, H, 512):
        q = np.asarray(m[y:y + 512]); f[y:y + 512] = np.clip(q[..., 0], -.0005, .006)
        g = cv2.GaussianBlur(np.clip(q, -.001, .05), (0, 0), 1.5); grey[y:y + 512] = (g.min(-1) > .28 * g.max(-1)) & (g.min(-1) > .0004)
        o = np.sort(g, -1); stain[y:y + 512] = (g[..., 0] == o[..., 2]) & (o[..., 2] < .0022) & (o[..., 1] < .30 * o[..., 2])                 # an unsharp red stain on the ground
        plain[y:y + 512] = (g.min(-1) > .4 * g.max(-1)) & (g.min(-1) > .0004)
    grey = cv2.morphologyEx(grey, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))     # where a rim's glow meets the veil there is a thin colourless line
    f = cv2.GaussianBlur(f, (0, 0), 2.); d = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    d = cv2.GaussianBlur(cv2.erode(d, np.ones((11, 11), np.uint8)), (0, 0), 4); f -= cv2.resize(d, (W, H), interpolation=cv2.INTER_LINEAR)
    s = np.maximum(s, np.clip(f, 0, .003) * THIN * grey); del f
    s1 = cv2.GaussianBlur(s, (0, 0), 1.3); s3 = cv2.GaussianBlur(np.minimum(s, .02), (0, 0), 3.); del s
    core = keep((s3 > HI).astype(np.uint8), lambda n, l, st: st[:, 4] > 60000)
    weak = cv2.max((s1 > LO).astype(np.uint8), core); weak[(s3 < .0005) & (core == 0)] = 0
    near = cv2.dilate(cv2.resize(core, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA), np.ones((3, 3), np.uint8), iterations=16)
    weak &= (cv2.resize(near, (W, H), interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8)       # at most 130 px from the sure animal
    body = keep(weak, lambda n, l, st: np.bincount(l.ravel(), core.ravel(), n) > 0)
    body |= keep(1 - body, lambda n, l, st: st[:, 4] < 2500, 4)                                      # small dark gaps inside
    k = lambda d: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))
    # the glow beside a bright rim, peeled from the ground inwards
    lim = cv2.GaussianBlur(cv2.dilate(top, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))), (0, 0), 5.) * GLOW
    lim = np.clip(cv2.resize(lim, (W, H), interpolation=cv2.INTER_LINEAR), LO, .012)
    stain = cv2.dilate(cv2.morphologyEx(stain, cv2.MORPH_OPEN, k(9)), k(31)) & (s3 < .0022).astype(np.uint8); solid = cv2.morphologyEx(plain, cv2.MORPH_OPEN, k(15)); lim = np.where(solid > 0, LO, lim).astype(np.float32); low = ((s1 < lim) | (body == 0) | (stain > 0)).astype(np.uint8)
    peel = keep(low, lambda n, l, st: np.bincount(l.ravel(), (body == 0).ravel(), n) > 2500, 4)
    before = body.mean(); was = body.copy(); body &= 1 - peel
    shut = cv2.morphologyEx(cv2.resize(body, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST), cv2.MORPH_CLOSE, k(45))
    body |= was & cv2.resize(shut, (W, H), interpolation=cv2.INTER_NEAREST) & (1 - stain)             # narrow notches cut into the skin are given back
    wide = (cv2.distanceTransform(body, cv2.DIST_L2, 5) > 5).astype(np.uint8)                        # loose crumbs and thin lines left standing free
    body = keep(body, lambda n, l, st: (st[:, 4] > 400) & (np.bincount(l.ravel(), wide.ravel(), n) > 0))
    inside = cv2.erode(body, k(9)); del s3, peel, low, was, shut, wide, stain, solid, plain, grey, core, weak, near                        # for the limit of 2.5 GB; no number changes
    lim = cv2.GaussianBlur(lim, (0, 0), 1.5); ramp = np.empty_like(s1)
    for y in range(0, H, 512): r = np.clip((s1[y:y + 512] / lim[y:y + 512] - .5) / 1.6, 0, 1); ramp[y:y + 512] = r * r * (3 - 2 * r)
    del s1, lim
    rim = np.clip(cv2.GaussianBlur(cv2.dilate(body, k(9)).astype(np.float32), (0, 0), 2.), 0, 1)
    al = np.maximum(ramp * rim, np.minimum(1, 1.02 * cv2.GaussianBlur(inside.astype(np.float32), (0, 0), 1.5)))
    np.save(D + 'alpha.npy', (al * 255 + .5).astype(np.uint8)); np.save(D + 'body.npy', body)
    print('animal %.2f %% of the frame (glow peeled: %.2f %%), %.0f s' % (100 * body.mean(), 100 * (before - body.mean()), time.time() - t0))
    c, r = np.flatnonzero(body.any(0)), np.flatnonzero(body.any(1)); print('box rows', r[0], r[-1], 'columns', c[0], c[-1])
    q = cv2.resize(np.stack([al] * 3, -1), (1100, 1650), interpolation=cv2.INTER_AREA)
    u = cv2.resize(np.load(D + 'up3.npy'), (1100, 1650), interpolation=cv2.INTER_AREA) * 2 ** 6.5; u = np.clip(np.maximum(u, 0) / (1 + np.maximum(u, 0).max(-1, keepdims=True)), 0, 1) ** .45
    cv2.imwrite(D + 'look/matte.jpg', ((u * (.35 + .65 * q) + (1 - q) * [.35, 0, 0]).clip(0, 1)[..., ::-1] * 255).astype(np.uint8), [1, 92])


if __name__ == '__main__': main()













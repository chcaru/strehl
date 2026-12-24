"""Night over the wing cases. The untouched stack in, final.png out:  python final.py
make(box, k) works on a window of the picture at one sample per k px; all sizes below are px of the full picture."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cv2                                                                     # noqa: E402
import numpy as np                                                             # noqa: E402
import hand                                                                    # noqa: E402
hand.CACHE = 5e8                                                               # the kit's own store kept small: memory under 4 GB
from hand import LUM, oklab, step, unoklab                                     # noqa: E402

G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)  # noqa: E731
disc = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(n) | 1, int(n) | 1))  # noqa: E731


# ------------------------------------------------------------ what is named by hand, in px of the upright picture
METAL = [(2000, 2250), (2500, 1830), (3350, 1690), (4150, 1830), (4700, 2250), (5400, 3200), (5680, 4000), (5950, 4700), (6000, 5300),
         (5900, 5700), (5840, 7000), (5850, 9900), (860, 9900), (780, 5700), (640, 5300), (720, 4700), (1000, 4000), (1350, 3200)]
WINGS = [(1000, 4170), (1500, 4060), (2300, 4000), (2900, 4120), (3340, 4330), (3800, 4120), (4300, 4040), (5000, 4060), (5560, 4090),
         (7000, 4600), (7000, 9900), (-300, 9900), (-300, 4600)]
EYES = [[(1980, 2250), (2130, 1880), (2400, 1690), (2480, 1720), (2300, 1880), (2060, 2210)],
        [(4020, 1690), (4250, 1740), (4420, 1960), (4560, 2140), (4480, 2130), (4200, 1850), (4040, 1720)]]
NOT_ANIMAL = [(2345, 1640, 62), (2350, 1610, 40), (2975, 1480, 46), (3000, 1520, 20), (3270, 1480, 40), (3320, 1475, 40), (2235, 1200, 45),
              (2010, 1250, 35), (6330, 2880, 60), (2095, 1930, 14), (2110, 1942, 12)]
line = lambda P, r: [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, r) for (x0, y0), (x1, y1) in zip(P, P[1:])  # noqa: E731
                     for n in [max(1, int(np.hypot(x1 - x0, y1 - y0) / r))] for i in range(n + 1)]
CRUMBS = [(890, 3720, 24), (1185, 4190, 32), (820, 4640, 36),
          (2120, 1115, 40), (2105, 1090, 26), (3165, 1760, 45), (3280, 1765, 35), (75, 3030, 30), (175, 3105, 40), (55, 3150, 45),
          (140, 3110, 30)] \
    + line([(3295, 3110), (3380, 3065)], 16) + line([(780, 4830), (820, 4775), (880, 4795), (970, 4830)], 14)


def spots(P, shape, k, soft=2):
    o = np.zeros(shape, np.uint8)
    for x, y, r in P:
        cv2.circle(o, (int(x / k), int(y / k)), int(round(r / k)), 255, -1)
    return G(o.astype(np.float32) / 255, max(soft / k, .3))


def full_body(p):
    """The animal without the holes the given outline has in the shield, and without the smears beside it."""
    b = p.body.whole(4)[..., 0]
    H, W = b.shape
    n, lab, st, _ = cv2.connectedComponentsWithStats((b < .5).astype(np.uint8))
    for i in range(1, n):
        x, y, w, h, A = st[i]
        if A * 16 < 400 ** 2 and x > 0 and y > 0 and x + w < W and y + h < H:
            b[cv2.dilate((lab == i).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = 1
    return b * (1 - spots(NOT_ANIMAL, b.shape, 4, 6))


def make(box=None, k=2, show=None):
    show = show or {}
    v = {**dict(shield=.6, glow=.022, top=6., ends=2.5, dusk=(6000, 8300), exposure=4.35, contrast=1.45, hold=.72, detail=.75), **show}
    p = hand.open_stack(os.path.join(HERE, 'stack'), turn=270)
    b = full_body(p)
    p = p.with_body(hand.field(b, 4))
    p = p.clean(hand.field(spots(CRUMBS, (4752, 3168), 2, 3), 2), reach=26, rim=2)
    p = p.heal(5890, 4585, 62, (5800, 4760)).heal(5735, 4680, 52, (5640, 4860))
    for x, y, r, s in ((2196, 1892, 30, (2246, 1832)), (2178, 2010, 48, (2232, 1938)), (2135, 1955, 30, (2181, 1897)),   # crumb and thread on the left eye
                       (3405, 1622, 66, (3570, 1636)), (3240, 1685, 32, (3310, 1688)), (6012, 5330, 50, (5996, 5228))):
        p = p.heal(x, y, r, s)

    x, y, w, h = box or (0, 0, *p.stack.size)
    win = hand.Win(x, y, w, h, 16)                                              # aligned to 16 px, read at k
    win = hand.Win(win.x, win.y, win.w, win.h, k)
    a = np.maximum(p.rgb.at(win), 0)
    S = a.shape[:2]
    X, Y = np.float32(win.x + (np.arange(S[1]) + .5) * k)[None], np.float32(win.y + (np.arange(S[0]) + .5) * k)[:, None]

    def up(m):
        return cv2.resize(np.ascontiguousarray(m), (S[1], S[0]), interpolation=cv2.INTER_LINEAR)

    def down(m, px):
        return cv2.resize(m, (max(1, S[1] * k // px), max(1, S[0] * k // px)), interpolation=cv2.INTER_AREA)

    def wide(m, s):
        return up(G(down(m, 32), s / 32))

    def poly(P, soft):
        o = np.zeros(S, np.uint8)
        cv2.fillPoly(o, [np.round((np.float32(P) - [win.x, win.y]) / k).astype(np.int32)], 255)
        return G(o.astype(np.float32) / 255, soft / k)

    def ell(cx, cy, rx, ry, soft=1.):
        return 1 - step(np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2), 1 - soft, 1)

    def med(m, n):                                                              # median of log light, 8 bit over -14..4 stops
        return cv2.medianBlur(np.uint8(np.clip((m + 14) / 18, 0, 1) * 255), int(n) | 1).astype(np.float32) / 255 * 18 - 14

    hand._cache.clear()                                                         # memory: the kit's store is not needed until the plate
    hand._size[0] = 0
    L = np.log2(np.maximum(a @ LUM, 2e-5))
    lab = np.concatenate([oklab(q) for q in np.array_split(a, 16)])
    del a
    Lc = np.maximum(lab[..., 0], 1e-4)
    ab = lab[..., 1:] / Lc[..., None]                                           # colour, free of light
    del lab
    metal, wings = poly(METAL, 30), poly(WINGS, 12)
    m = metal * (1 - np.maximum(ell(1760, 4560, 260, 330, .4), ell(4860, 4500, 300, 340, .4)))   # not the two tufts
    shield = metal * (1 - wings)
    eye = np.maximum(poly(EYES[0], 14), poly(EYES[1], 14))

    # 1. the surface (a median 46 px wide) and what lies on it
    B = med(L, 46 / k)
    e = L - B
    dot = cv2.morphologyEx(e, cv2.MORPH_OPEN, disc(10 / k))                     # as thick as a pit's glint, not a fibre
    dot = G(cv2.dilate(step(dot, .35, 1.), disc(10 / k)), 2. / k)
    q = 8 // k
    Bw = up(med(L[::q, ::q], 71))                                               # the shield without its pits
    pit = cv2.morphologyEx(B - Bw, cv2.MORPH_OPEN, disc(22 / k))
    pit = G(cv2.dilate(step(pit, .9, 1.8), disc(18 / k)), 8. / k) * shield
    pit *= 1 - ell(3390, 2520, 300, 150, .5) * (1 - ell(3190, 2440, 70, 70, .4)) * (1 - ell(3280, 2540, 60, 60, .4)) \
        * (1 - ell(3470, 2440, 110, 80, .4))                                    # powder spilt between three pits
    rough = G(np.abs(L - G(L, 3. / k)), 6. / k)                                 # smooth patches beside the pits: far out of focus light, or the join
    pit *= np.maximum(step(rough, .16, .30), step(B, -6, -5))
    q = G(ab, 3. / k)
    C, h = np.hypot(q[..., 0], q[..., 1]), np.degrees(np.arctan2(q[..., 1], q[..., 0])) % 360
    true = step(C, .05, .12) * (1 - step(np.abs(h - 200), 85, 110))             # truly coloured metal: green to blue
    near = np.maximum(ell(2150, 5750, 1500, 1700), ell(4750, 4950, 1300, 1300))
    g = (.12 + .30 * true + .45 * near * true) * (1 - .4 * shield)              # fibres: grey ones nearly go, those that ring the lights stay
    g += (.5 + .35 * near - g) * dot
    g += (1.12 - g) * pit
    L2 = B + e * (1 + (np.where(e > 0, g, 1.) - 1) * m)
    del g, dot

    # 2. dust: the powder on legs and antennae, the film on the wing cases, the patchwork on the shield, the filling of the pits
    warm = (1 - metal) * step(up(G(down(ab[..., 1], 16), 4)), .08, .16)
    L2 -= np.maximum(e, 0) * .7 * warm * (1 - eye) * (1 - step(C, .10, .2) * (h < 110))
    q = 16 // k
    low = up(G(cv2.erode(G(B[::q, ::q], 1.), disc(9)), 6.))
    L2 -= .55 * np.clip(B - low, 0, 4) * wings * m * (1 - .8 * true) * (1 - step(B, -6, -4.5))
    f = np.maximum(B - Bw, 0)
    f *= (.8 + .2 * (1 - step(rough, .16, .30))) * (1 - .8 * step(h, 225, 255) * step(C, .05, .10))   # the violet net at the shield's front is skin
    L2 -= f * shield * (1 - pit) * (1 - step(f, 2.6, 4.)) * (1 - step(B, -6.5, -5))
    L2 += pit * (.4 * true - .7 * (1 - step(C, .05, .13)))
    del low, f, Bw, e, rough

    # 3. haze takes the hue of the clean metal round it
    w = C ** 2 * true * m * 2. ** np.clip(B, -11, -3)
    tint = np.stack([wide(q_ * w, 260) for q_ in (ab[..., 0], ab[..., 1])], -1)
    tint /= np.maximum(np.hypot(tint[..., 0], tint[..., 1])[..., None], 1e-12)
    tint *= np.clip(np.maximum(C, .12), 0, .2)[..., None]
    ab += (tint - ab) * (.7 * (1 - true) * m * (1 - .75 * pit))[..., None]
    q = np.dstack([wide(ab[..., 0], 60), wide(ab[..., 1], 60)])
    ab += (q - ab) * (.6 * warm * (1 - eye) * (1 - step(C, .10, .2)))[..., None]
    del tint, q, w

    # 4. light: blacks deeper, the two lights held in, the form carried further, a rim, and night at the edges of the frame
    Bs = G(B, 24. / k)
    L2 -= .45 * np.clip(-9.2 - B, 0, 3) * m * (1 - pit)
    wide_light = up(G(down(B, 8), 110 / 8))                                     # held in over 110 px: the relief inside the lights stays
    L2 -= v['hold'] * np.clip(wide_light + 5.7, 0, 6) * m * (1 - pit)
    L2 += v['detail'] * np.clip(G(B, 6. / k) - G(B, 60. / k), -1.5, 1.5) * step(Bs, -6.5, -4.5) * m * (1 - pit)
    L2 += .8 * np.clip(G(L, 3. / k) - G(L, 14. / k), -1, 1) * eye                # the facets
    L2 -= v['shield'] * shield * (1 - pit) * (1 - step(Bs, -7.5, -5.5))
    d = cv2.distanceTransform(np.uint8(b > .5), cv2.DIST_L2, 5) * 4             # px from the outline
    d = hand.field(d, 4).at(win)[..., 0]
    rim = np.exp(-(d / 170) ** 2) * step(d, 5, 40) * step(Y, 1750, 2300) * (1 - warm)
    E = .6 * near * m * (.1 + .9 * true) + .35 * np.clip(wide(B, 220) - wide(B, 900), -2, 2) * m
    E += 1.3 * rim + .6 * step(rim, .1, .6) * (1 - wings) + .55 * eye - .5 * warm * (1 - eye) * step(Y, 2300, 2700)
    E -= 4.5 * step(Y, *v['dusk']) + v['top'] * (1 - step(Y, 0, 1150))
    E -= v['ends'] * warm * step(Y, 2300, 2700) * (1 - step(X, 330, 800) * (1 - step(X, 5880, 6320)))
    ab *= Lc[..., None]
    o = np.concatenate([np.maximum(unoklab(np.dstack(q)), 0) for q in zip(np.array_split(Lc, 16), np.array_split(ab, 16))])
    del ab, Lc, C, h, wings, shield, warm, eye, d, rim, Bs, near
    o *= (2. ** np.float32(L2 + E) / np.maximum(o @ LUM, 1e-9))[..., None]
    del L2, E

    # 5. a breath of light round what is brightest
    for s, amount in ((26, v['glow']), (170, .6 * v['glow'])):
        o += (amount * metal)[..., None] * np.dstack([up(G(down(np.clip(o[..., i], 0, 1), 8), s / 8)) for i in range(3)])

    # back into the kit: a window of the picture, black outside it (hand.field knows whole pictures only)
    def fn(u):
        n = u.k // k if u.k > k else 1
        c = np.zeros((u.h // u.k * n, u.w // u.k * n, 3), np.float32)
        q = u.k // n
        y0, x0 = (u.y - win.y) // q, (u.x - win.x) // q
        ya, xa, yb, xb = max(y0, 0), max(x0, 0), min(y0 + c.shape[0], S[0]), min(x0 + c.shape[1], S[1])
        if yb > ya and xb > xa:
            c[ya - y0:yb - y0, xa - x0:xb - x0] = o[ya:yb, xa:xb]
        return c.reshape(u.h // u.k, n, u.w // u.k, n, 3).mean((1, 3))
    r = hand.Pic(p.stack, hand.field(o, k) if box is None else hand.Field(fn), p.tone, [])
    r = r.develop(exposure=v['exposure'], contrast=v['contrast'], white=5, glints=.18, glint_colour=.75)

    # 6. the lights themselves: down to where the screen can show their relief, deeper in colour
    area = r.shape([(900, 3700), (3340, 3800), (5700, 3700), (6100, 4300), (6100, 7600), (700, 7600), (700, 4300)], 20)
    pool = r.light(-6., 9, soft=2.5, size=60) & area
    return r.expose(-1.15, pool).colour(1.2, 0, pool).detail(50, 1.2, pool)

FRAME = dict(box=(370, 170, 5920, 7480), turn=.5)

if __name__ == '__main__':
    make().plate(os.path.join(HERE, 'final.png'), 3000, **FRAME)








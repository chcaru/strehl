"""Ten drawings that are neither plate nor separation, each a few lines on one pane of glass over the same beetle. The pen knows two addresses: the page (mm) and
the animal (x, y of the master). python ten.py out.jpg"""
import sys, numpy as np, cv2, tifffile
import compose as c
from compose import NAME, NAME_I, FACT, FACT_M, INK, DIM, HAIR, AMBER, s_, decode, encode
F, M0, al, fill = s_('7-ground'), s_('3-dust'), s_('alpha'), s_('fill')
K = 3.504                                                                   # master px a px of the small copies
A = 'G:/strehl-work/agent-develop-cyphogastra/'
body4 = np.load(A + 'm/floor/body4.npy').astype(np.uint8)


class Pen:
    """one small page: a picture of the animal, and what is drawn over it"""
    def __init__(g, s, x, y, w=62., title='', n=0):
        g.s, g.x, g.y, g.w, g.h = s, x, y, w, w * 8412 / 6444; g.k = w / 6444
        s.type((x, y + g.h + 7), str(n), NAME, 12, DIM, wght=400); s.type((x + (6.5 if n > 9 else 4.5), y + g.h + 7), title, NAME_I, 13, INK, wght=400)
    def at(g, x, y): return np.array([g.x + (x - 100) * g.k, g.y + (y - 604) * g.k])      # the animal's address to the page
    def picture(g, a, light=1.):
        s = g.s; X, Y, W, H = [round(v * s.k) for v in (g.x, g.y, g.w, g.h)]
        light = 1. if np.isscalar(light) and light == 1 else light
        v = decode(a) * (light if np.isscalar(light) else light[..., None]); s.px[Y:Y + H, X:X + W] = cv2.resize(v.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    def tint(g, mask, colour, alpha=1.):
        s = g.s; X, Y, W, H = [round(v * s.k) for v in (g.x, g.y, g.w, g.h)]; m = cv2.resize(np.float32(mask), (W, H), interpolation=cv2.INTER_AREA)[..., None] * alpha
        p = s.px[Y:Y + H, X:X + W]; p += (decode(np.float32(colour)) - p) * m
    def line(g, pts, colour=INK, mm=.18, alpha=1., dash=0):
        q = np.array([g.at(*p) for p in pts])
        if dash:
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.arange(0, d[-1], dash)
            for i in range(0, len(t) - 1, 2): g.s.line([np.interp(t[i], d, q[:, j]) for j in (0, 1)], [np.interp(t[i + 1], d, q[:, j]) for j in (0, 1)], colour, mm, alpha)
        else: g.s.poly(q, colour, mm, alpha)
    def round(g, mask, colour=INK, mm=.18, least=4000, **k):                # a line round a mask
        for q in cv2.findContours(np.uint8(mask > .5), 0, 2)[0]:
            if cv2.contourArea(q) > least: q = cv2.approxPolyDP(q, 1.2, True)[:, 0]; g.line([(p[0] * K + 100, p[1] * K + 604) for p in np.vstack([q, q[:1]])], colour, mm, **k)
    def arrow(g, a, b, colour=INK, mm=.3):
        g.line([a, b], colour, mm); u = np.subtract(b, a) / np.hypot(*np.subtract(b, a)); n = np.array([-u[1], u[0]]); g.s.shape([[g.at(*b), g.at(*(b - u * 260 + n * 90)), g.at(*(b - u * 260 - n * 90))]], colour)
    def words(g, at, t, f=FACT, pt=9, colour=INK, align='l', page=False): g.s.type(tuple(at if page else g.at(*at)), t, f, pt, colour, align, track=15)


full = cv2.resize(body4, (6336, 9504), interpolation=cv2.INTER_NEAREST); body = np.zeros((8412, 6444), np.uint8); body[:, :6236] = full[604:9016, 100:6336]; body = cv2.resize(body, (1839, 2400), interpolation=cv2.INTER_AREA)
hind = np.array([(535, 668), (580, 655), (625, 648), (720, 660), (820, 682), (915, 660), (1015, 648), (1060, 655), (1100, 668)]) * 1839 / 1680
wings = np.zeros_like(body); cv2.fillPoly(wings, [np.int32(np.vstack([hind, [(1500, 2300), (300, 2300)]]))], 1); wings = cv2.GaussianBlur((wings * (cv2.morphologyEx(body, 2, np.ones((25, 25), np.uint8)) > 0)).astype(np.float32), (0, 0), 1)
s = c.Sheet(420, 262, 150); P = [(14 + i % 5 * 80, 14 + i // 5 * 122) for i in range(10)]
g = Pen(s, *P[0], title='An outline round one part', n=1); g.picture(F); g.round(wings, INK, .3)
g = Pen(s, *P[1], title='One part lit, the rest dimmed', n=2); g.picture(F, .13 + .87 * wings)
g = Pen(s, *P[2], title='How the light fell', n=3); g.picture(M0, .55); g.arrow((900, 5300), (2050, 5050)); g.arrow((5900, 5300), (4650, 5050), DIM, .18); g.words((330, 5000), 'L* 36', FACT_M); g.words((5150, 5000), 'L* 22', FACT_M, colour=DIM)
g = Pen(s, *P[3], title='Where it was drawn', n=4); g.picture(F, .25); h = cv2.GaussianBlur(fill, (0, 0), 26); h /= h.max(); g.tint(np.clip(h * 1.6, 0, 1) ** .7 * al, AMBER, .95); g.words((120, 8850), '1.27 %, all of it over dust', colour=AMBER)
g = Pen(s, *P[4], title='A ruler along one leg', n=5); g.picture(F, .6); leg = np.array([(4440, 3500), (4640, 3760), (5000, 4600), (5120, 4960), (5350, 5190), (5640, 5450), (5960, 5620)], float); off = leg + (190, -110); g.line(off, INK, .2); d = np.r_[0, np.cumsum(np.hypot(*np.diff(off, axis=0).T))]
for i, t in enumerate(np.arange(0, d[-1], 250)): a = np.array([np.interp(t, d, off[:, j]) for j in (0, 1)]); b = np.array([np.interp(min(t + 20, d[-1]), d, off[:, j]) for j in (0, 1)]); u = (b - a) / max(np.hypot(*(b - a)), 1e-6); g.line([a, a + np.array([u[1], -u[0]]) * (170 if i % 4 == 0 else 90)], INK, .13)
g.words((4700, 2950), '%d px of the master' % round(d[-1], -1)); g.words((4700, 3230), 'no scale is held', colour=DIM)
g = Pen(s, *P[5], title='A key to three hard places', n=6); g.picture(F, .5); big = np.load('states/7-ground.npy', mmap_mode='r')
for i, (x, y) in enumerate([(3968, 3950), (2343, 6146), (5860, 5560)]):
    r = 330; g.line([(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r), (x - r, y - r)], INK, .2); g.words((x + r + 60, y - r + 200), str(i + 1), NAME, 12)
    q = np.asarray(big[y - 604 - r:y - 604 + r, x - 100 - r:x - 100 + r], np.float32) / 65535; X, Y, W = round((g.x + 64) * s.k), round((g.y + 4 + i * 20) * s.k), round(13 * s.k); s.px[Y:Y + W, X:X + W] = cv2.resize(decode(q).astype(np.float32), (W, W), interpolation=cv2.INTER_AREA); s.rule((g.x + 64, g.y + 4 + i * 20, 13, 13), HAIR, .12); s.type((g.x + 64, g.y + 21 + i * 20), str(i + 1), NAME, 10, INK)
g = Pen(s, *P[6], title='Two versions, one divide', n=7); X = np.arange(1839) * K + 100; Y = np.arange(2400) * K + 604; seam = 3250 + (Y - 3400) * (3205 - 3250) / 4600; g.picture(np.where((X[None] < seam[:, None])[..., None], M0 * al[..., None] ** .5, F)); g.line([(seam[0], 700), (seam[-1], 8900)], INK, .16); g.words((1150, 8850), 'as merged'); g.words((3500, 8850), 'as chosen')
g = Pen(s, *P[7], title='The pose to ask for', n=8); g.picture(F, .3); mir = cv2.warpAffine(al, np.float32([[-1, 0, 2 * (3228 - 100) / K], [0, 1, 0]]), (1839, 2400)); left = np.broadcast_to(X[None] < 3228 - 900, al.shape); g.round(np.where(left & (body == 0), mir, 0), AMBER, .22, 300, dash=1.1); g.words((330, 8850), 'the right legs, mirrored. A sketch', colour=AMBER)
g = Pen(s, *P[8], title='Its height beside it', n=9); g.picture(F, .75); z = np.load('height.npy'); rows = np.arange(250, 2320, 8); col = np.array([np.median(z[r:r + 8, 850:900]) for r in rows]); lo, hi = np.percentile(col, [1, 99]); g.line([(5250 + (v - lo) / (hi - lo) * 1050, r * K + 604) for r, v in zip(rows, col)], (.45, .95, .82), .25); g.line([(5250, 1450), (5250, 8700)], HAIR, .1); g.words((4650, 8850), 'planes %d to %d' % (lo, hi), colour=DIM)
g = Pen(s, *P[9], title='Its glints as a star chart', n=10); L = cv2.GaussianBlur(decode(s_('2-haze')).mean(-1).astype(np.float32), (0, 0), 2); top = (L == cv2.dilate(L, np.ones((41, 41)))) & (L > .12) & (body > 0); ys, xs = np.nonzero(top)
for r in range(1, 6): t = np.linspace(0, 2 * np.pi, 90); g.line([(3228 + r * 720 * np.cos(a), 4900 + r * 720 * np.sin(a)) for a in t if 200 < 3228 + r * 720 * np.cos(a)], HAIR, .06, .6)
for x, y in zip(xs, ys): s.square(tuple(g.at(x * K + 100, y * K + 604)), INK, .25 + 1.5 * L[y, x])
c.save(s, sys.argv[1]); print(len(xs), 'stars')

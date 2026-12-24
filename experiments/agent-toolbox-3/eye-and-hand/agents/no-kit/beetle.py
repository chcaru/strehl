"""beetle.py: the whole way from master.npy to a finished picture, at any crop and size.

All places are named in one drawing board: 2250 x 3000 px, the beetle upright, 1 px = 3 master px. A Board has a zoom K and
an origin, so the same hand-drawn shapes, spots and blur widths serve the whole picture and a close-up.
"""
import numpy as np, cv2, os
from scipy.interpolate import PchipInterpolator
from tools import *
import canvas

D = os.path.dirname(os.path.abspath(__file__)) + '/'
VEIL = np.array([.0004, .0008, .0016], np.float32)      # the ground's own light
CX, CY, TURN = 4740, 3250, 89                           # master point in the middle of the board; turn, degrees

# ---- traced by hand on the board (px) -------------------------------------------------------------------------------
X2 = lambda pts: [(2 * x, 2 * y) for x, y in pts]
ELYTRA = X2([(345, 366), (430, 352), (515, 356), (522, 392), (562, 412), (606, 388), (610, 356), (700, 355), (785, 380), (806, 440), (822, 560),
             (818, 690), (795, 800), (760, 890), (735, 940), (660, 985), (560, 992), (450, 975), (385, 925), (345, 850), (318, 750), (306, 640),
             (312, 540), (328, 440)])
BODY = X2([(372, 300), (420, 262), (455, 235), (500, 170), (562, 160), (630, 172), (672, 225), (735, 290), (772, 345), (785, 380)]) + ELYTRA[9:] + X2([(330, 370)])
OUTER = X2([(372, 300), (420, 262), (445, 235), (450, 190), (500, 160), (562, 155), (640, 165), (682, 225), (735, 290), (775, 345), (790, 380), (806, 440),
            (824, 560), (820, 690), (797, 800), (762, 890), (740, 945), (660, 1020), (570, 1105), (480, 1020), (385, 940), (343, 850), (316, 750), (304, 640),
            (310, 540), (326, 440), (330, 370)])
HAIRS = [(700, 660), (1540, 660), (1580, 740), (690, 740)]                       # the fringe behind the shield stays
HEAD = [(940, 380), (1000, 330), (1125, 315), (1250, 330), (1340, 430), (1250, 440), (1125, 415), (1010, 430), (940, 470)]
KEEP = [[(885, 500), (900, 455), (905, 400), (950, 380), (965, 440), (925, 500)],  # eyes and the tufts before them: no dust removal
        [(1290, 380), (1330, 385), (1350, 440), (1345, 480), (1310, 450)],
        # the green skin and the fringe behind the shield
        [(700, 690), (930, 672), (1130, 668), (1330, 678), (1560, 735), (1560, 760), (1330, 712), (1290, 735), (1130, 722), (990, 735), (930, 715), (720, 735)]]
SMUDGE = [[(1362, 511), (1386, 532), (1402, 548), (1440, 566), (1440, 515), (1400, 485), (1365, 488)],   # two blurred hairs on the shoulder
          [(714, 2490), (736, 2490), (745, 2530), (722, 2530)]]                                            # orange smear by the hind foot
TIPS = [[(930 + x / 7, 2750 + y / 7) for x, y in q] for q in (                     # claw tips, dark as the ground
    [(0, 300), (300, 345), (740, 385), (600, 440), (430, 490), (0, 505)],
    [(0, 505), (540, 550), (760, 480), (772, 495), (640, 625), (480, 712), (240, 795), (0, 775)],
    [(690, 588), (1000, 575), (1260, 540), (1260, 850), (830, 830), (735, 730), (662, 612)])]
BELLY = [(1200 + x / 5, 1880 + y / 5) for x, y in [(400, 500), (1000, 250), (1290, 180), (1240, 310), (1100, 420), (950, 540), (850, 620),
                                                    (760, 690), (640, 760), (480, 830), (300, 1000), (0, 1090), (0, 600)]]
# dodge and burn: centre x, y, radius x, y, stops
SPOTS = [(1290, 2690, 170, 190, .9), (1000, 2832, 55, 32, 1.3), (1080, 2840, 60, 40, .8),      # the darker right claw; where the claws meet
         (1135, 2090, 230, 110, -1.0),                                                       # tail plate back
         (905, 445, 45, 60, -.7), (1320, 435, 40, 50, -.3),                                  # crust on the eyes
         (1480, 620, 130, 110, .7), (780, 640, 100, 70, .4),                                 # corners of the shield
         (1000, 1050, 300, 420, .55)]                                                        # the pool of light
# how light (Oklab L) the shell shall look for so much light: ember, lacquer, ridge, crest, spark
GOLD = [(.0008, .0), (.002, .08), (.008, .22), (.03, .36), (.1, .50), (.3, .685), (.8, .86), (2.5, .97), (9, .99)]

P0 = dict(ev=2.2, press=.72, clar=.25, detail=.9, white=6., toe=.012,         # legs
          dustk=1.7, crumbk=2.2,                                                # how much brighter than its surroundings dust must be
          bev=1.35, bpress=.0, bdetail=1.2,                                  # body
          grey=.14, legs=1.0, head=3.0, headglints=.35, floor=.06, dpow=6, spots=1.0,
          warm=13, amber=40, a0=.42, a1=.84, ember=16, teal=1.0, chroma=1.12, csmooth=1.1, bloom=.18, sharp=.25)


class Board:
    def __init__(s, x=0, y=0, w=2250, h=3000, K=1.):
        s.x, s.y, s.K, s.W, s.H = x, y, K, round(w * K), round(h * K)
        s.shape = (s.H, s.W)

    def load(s):
        """the crop from the master, plus the depth of the WHOLE board (the form is always judged on the whole animal)"""
        t = np.deg2rad(TURN)
        dx, dy = (s.x + s.W / s.K / 2 - 1125) * 3, (s.y + s.H / s.K / 2 - 1500) * 3
        cx = CX + np.cos(t) * dx - np.sin(t) * dy; cy = CY + np.sin(t) * dx + np.cos(t) * dy
        s.b = canvas.make(cx, cy, TURN, s.K / 3, s.W, s.H)[0]
        s.z, s.q = canvas.depth(CX, CY, TURN, 1 / 3, 2250, 3000)
        return s

    def poly(s, pts, soft=0):
        m = np.zeros(s.shape, np.float32)
        p = (np.array(pts, float) - [s.x, s.y]) * s.K
        cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 1.0, lineType=cv2.LINE_8, shift=4)
        return cv2.GaussianBlur(m, (0, 0), soft * s.K) if soft else m

    def g(s, x, sg): return cv2.GaussianBlur(x, (0, 0), sg * s.K)
    def disc(s, d): d = int(round(d * s.K)) | 1; return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))

    # ---- cleaning ----------------------------------------------------------------------------------------------------
    def dead_dots(s):
        """single black pixels in the brightest gold (they are in the master)"""
        b = s.b; N = b.max(-1); md = cv2.medianBlur(N, 3)
        dead = (N < .3 * md) & (md > .02) | (b.min(-1) < -1.5 * np.maximum(N, .02))
        for c in range(3): b[..., c] = np.where(dead, cv2.medianBlur(b[..., c], 3), b[..., c])

    def outline(s, b):
        """The ground is bluish and almost red-free, the shell is red everywhere: red is the edge. -> alpha 0..1, body 0/1"""
        r = np.maximum(np.maximum(b[..., 0], b[..., 1] - .0022), b[..., 2] - .004)
        r = np.clip(r, -.002, .02)
        s1, s2 = s.g(r, 1.0), s.g(r, 2.2)
        core = (s2 > .0014).astype(np.uint8)
        for p in SMUDGE: core[s.poly(p) > 0] = 0
        n, lab, st, _ = cv2.connectedComponentsWithStats(core, connectivity=8)
        big = np.isin(lab, 1 + np.flatnonzero(st[1:, 4] > 6000 * s.K ** 2)).astype(np.uint8)
        big = cv2.morphologyEx(big, cv2.MORPH_CLOSE, s.disc(9))
        n, lab, st, _ = cv2.connectedComponentsWithStats(1 - big, connectivity=4)
        big[np.isin(lab, 1 + np.flatnonzero(st[1:, 4] < 900 * s.K ** 2))] = 1
        inside = cv2.erode(big, s.disc(7)).astype(np.float32)
        near = s.g(cv2.dilate(cv2.resize(big, None, fx=1 / 4, fy=1 / 4, interpolation=cv2.INTER_NEAREST),
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(6 * s.K) + 1,) * 2)).repeat(4, 0).repeat(4, 1)[:s.H, :s.W].astype(np.float32), 4)
        near = cv2.copyMakeBorder(near, 0, s.H - near.shape[0], 0, s.W - near.shape[1], cv2.BORDER_REPLICATE)
        ah = np.clip((s1 - s.g(r, 7) - .0006) / .0014, 0, 1)                 # hairs: thin sharp things outside the core
        # dust on the rim shows as loose dots just off the edge: whatever is off the body and shorter than a hair goes
        n, lab, st, _ = cv2.connectedComponentsWithStats(((ah > .1) & (big == 0)).astype(np.uint8), connectivity=8)
        dots = np.isin(lab, 1 + np.flatnonzero(np.maximum(st[1:, 2], st[1:, 3]) < 8 * s.K)).astype(np.uint8)
        ah = ah * (1 - cv2.dilate(dots, s.disc(3)))
        a = ss(s1, .0011, .0027) * s.g(cv2.dilate(big, s.disc(3)).astype(np.float32), 1)
        a = np.maximum(np.maximum(a, ah * near), s.g(inside, 1))
        for p in SMUDGE: a *= 1 - s.poly(p, 1.5)
        return a.astype(np.float32), big

    def dust(s, b, body, r=6, k=1.7, sat=.38):
        """small pale specks brighter than their surroundings; long thin ones are hairs and stay"""
        v = np.maximum(b - VEIL, 0)
        Y = np.log2(v @ np.array([.3, .5, .2], np.float32) + .002)
        q = int(round(3 * s.K)) | 1
        pale = cv2.blur(v.min(-1), (q, q)) / (cv2.blur(v.max(-1), (q, q)) + 1e-5) > sat
        bg = s.g(cv2.morphologyEx(Y, cv2.MORPH_OPEN, s.disc(2 * r + 1)), 3)
        d = ((Y - bg) > np.log2(k)) & pale & (body > 0)
        n, lab, st, _ = cv2.connectedComponentsWithStats(d.astype(np.uint8), connectivity=8)
        good = np.zeros(n, bool)
        for i in range(1, n):
            x, y, w, h, A = st[i]
            if A < 2: continue
            if max(w, h) > 9 * s.K:
                ys, xs = np.nonzero(lab[y:y + h, x:x + w] == i)
                ev = np.linalg.eigvalsh(np.cov(np.vstack([xs, ys])))
                if ev[1] > 7 * max(ev[0], .15 * s.K ** 2): continue
            good[i] = True
        return good[lab]

    def heal(s, b, mask):
        """fill from around in a log-like space, finest scale first, then lay the grain of a clean neighbour over it"""
        u = .004; m = cv2.dilate(mask.astype(np.uint8), s.disc(3))
        e = np.arcsinh(np.maximum(b, -.02) / u).astype(np.float32); k = (1 - m).astype(np.float32)
        fill = np.zeros_like(e); left = np.ones(m.shape, np.float32)
        for sg in (1.2, 2.4, 5, 11, 24):
            w = s.g(k, sg); f = s.g(e * k[..., None], sg) / np.maximum(w, 1e-4)[..., None]
            t = np.clip(w / .25, 0, 1) * left
            fill += f * t[..., None]; left = left - t
        fill += f * left[..., None]
        hp = (e - s.g(e, 2)) * (1 - cv2.dilate(m, s.disc(5)))[..., None]
        gr = np.roll(hp, (round(11 * s.K), round(9 * s.K)), (0, 1)); gr = np.where(np.abs(gr) > .8, 0, gr)
        return np.where(m[..., None] > 0, np.sinh(fill + .8 * gr) * u, b).astype(np.float32)

    def clean(s, p):
        s.dead_dots(); b = s.b
        _, big = s.outline(b)
        dm = s.dust(b, big, k=p['dustk']) & (s.poly(ELYTRA) < .5)
        for q in KEEP: dm &= s.poly(q) < .5
        dm |= s.dust(b, big, r=11, k=p['crumbk'], sat=.24) & (s.poly(OUTER, 3) < .02)    # the bigger cream crumbs at the leg joints
        s.healed = float(dm.mean())
        c = s.heal(b, dm)
        hd = p['headglints'] * s.poly(HEAD, 5)[..., None]                         # the head's punctures glint pale too: a third stays
        c = c * (1 - hd) + b * hd
        a, _ = s.outline(c)
        n, lab, st, _ = cv2.connectedComponentsWithStats((a > .15).astype(np.uint8), connectivity=8)
        small = np.isin(lab, 1 + np.flatnonzero(st[1:, 4] < 60 * s.K ** 2)).astype(np.uint8)
        a = a * (1 - s.g(cv2.dilate(small, s.disc(3)).astype(np.float32), .6).clip(0, .5) * 2)
        for q in TIPS: a = np.maximum(a, s.poly(q, 1.0))
        s.c, s.a = c, np.maximum(a, s.poly(BELLY, 1.2)).astype(np.float32)
        return s

    # ---- light ---------------------------------------------------------------------------------------------------------
    def dome(s, light=(-.30, -.38, 1.0)):
        """Light on the rounded back. The depth map is too rough for normals, so a smooth 4th-order surface is fitted
        through it and that is what is lit."""
        whole = Board(); b = whole.poly(BODY); st = 12
        ys, xs = np.mgrid[0:3000:st, 0:2250:st]
        ok = (b[::st, ::st] > .5) & (s.q[::st, ::st] > 8)
        X = lambda x, y: np.stack([((x - 1130) / 520.) ** i * ((y - 1200) / 850.) ** j for i in range(5) for j in range(5 - i)], -1)
        A, t = X(xs[ok], ys[ok]), s.z[::st, ::st][ok].astype(float); w = np.ones(len(t))
        for _ in range(8):
            k = np.linalg.lstsq(A * w[:, None], t * w, rcond=None)[0]; w = 1 / (1 + ((t - A @ k) / 4) ** 2)
        ys, xs = np.mgrid[0:3000:4, 0:2250:4]
        gy, gx = np.gradient(X(xs, ys) @ k, 4)
        sc = 1.1 / np.percentile(np.abs(gx[b[::4, ::4] > .5]), 97)      # the steepest flank is taken as about 48 degrees
        n = np.dstack([-gx * sc, -gy * sc, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        l = np.array(light); l = l / np.linalg.norm(l)
        sh = np.clip(n @ l, 0, 1).astype(np.float32)
        M = np.array([[4 * s.K, 0, -s.x * s.K], [0, 4 * s.K, -s.y * s.K]], float)
        return cv2.warpAffine(sh, M, (s.W, s.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def nblur(s, x, w, sg):
        f = 1
        while sg * s.K / f > 12: f *= 2                                    # wide blurs on a smaller copy
        if f == 1: return nblur(x, w, sg * s.K)
        sz = (s.W // f, s.H // f)
        d = cv2.resize(w, sz, interpolation=cv2.INTER_AREA); n = cv2.resize(x * w, sz, interpolation=cv2.INTER_AREA)
        k = sg * s.K / f
        return cv2.resize(cv2.GaussianBlur(n, (0, 0), k) / np.maximum(cv2.GaussianBlur(d, (0, 0), k), 1e-4), (s.W, s.H), interpolation=cv2.INTER_LINEAR)

    def render(s, **kw):
        p = {**P0, **kw}
        if not hasattr(s, 'c'): s.clean(p)
        a = s.a; v = s.c - VEIL
        ely, bmask, body = s.poly(ELYTRA, 4), s.poly(BODY, 5), s.poly(BODY, 10)
        # one number for "how bright" that treats saturated blue and gold fairly
        w = np.maximum(v @ TO2020.T, 0)
        N = .7 * w.max(-1) + .3 * w.mean(-1) + 1e-5
        sat = 1 - s.g(w.min(-1), .8) / (s.g(w.max(-1), .8) + 1e-4)
        g = 1 - ely * (1 - p['grey']) * (1 - ss(sat, .40, .80))            # the grey crust in the pits steps back
        g *= 1 - (1 - bmask) * (1 - s.poly(HAIRS, 6)) * .55 * (1 - ss(sat, .3, .6))
        g *= 1 + s.poly(BODY, 6) * (p['floor'] + 1.5 * s.dome() ** p['dpow'] - 1)
        g *= 1 + (1 - body) * (p['legs'] * 2.4 - 1)
        yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32); xx = xx / s.K + s.x; yy = yy / s.K + s.y
        g *= 1 + p['head'] * body * np.exp(-(((xx - 1130) / 330) ** 2 + ((yy - 400) / 190) ** 2))
        st = np.zeros_like(g)
        for cx, cy, rx, ry, ev in SPOTS: st += ev * np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
        g = np.maximum(g * 2 ** (st * p['spots']), .02); del xx, yy, st
        # tone: slow part pressed, fast part kept
        E = np.log2(N * g + .0006); aw = np.clip(a, 1e-3, 1); piv = np.log2(.05)
        slow = guided(s.nblur(E, aw, 14), int(40 * s.K), .8); mid = s.nblur(E, aw, 3.5)
        t = 2 ** (piv + (slow - piv) * p['press'] + (mid - slow) * (1 + p['clar']) + (E - mid) * p['detail'] + p['ev'])
        t = np.maximum(t - p['toe'], 0) * t / (t + p['toe'])
        y = t * (1 + t / p['white'] ** 2) / (1 + t)
        # the gold net spans eight stops: its lightness is set by anchors, so that ember, ridge and spark stay apart
        Eb = slow + (mid - slow) * (1 + p['clar']) + (E - mid) * p['bdetail'] + (piv - slow) * p['bpress'] + p['bev']
        px = np.log2([q[0] for q in GOLD]); lut = PchipInterpolator(px, [q[1] for q in GOLD])(np.linspace(px[0], px[-1], 2048))
        yl = lut[np.clip((Eb - px[0]) / (px[-1] - px[0]) * 2047, 0, 2047).astype(np.int32)].astype(np.float32) ** 3
        y = y * (1 - bmask) + yl * bmask
        del E, Eb, slow, mid, t, yl, w
        # colour, only where there is animal
        on = a > .004; bm = bmask[on]
        x = (v * (y / N)[..., None])[on]; y1 = y[on]
        # light so pure that even the eye's three responses go negative (camera matrix, not nature): mix in just enough grey
        mn = (x @ M1.T).min(-1); f = np.clip((.04 * y1 - mn) / np.maximum(y1 - mn, 1e-6), 0, 1)[:, None]
        L = lab(x * (1 - f) + y1[:, None] * f)
        # the interference layers mottle in colour from pixel to pixel: smooth the colour a little, never the light
        full = np.zeros(a.shape + (2,), np.float32); full[on] = L[:, 1:]
        L[:, 1:] = .25 * L[:, 1:] + .75 * nblur(full, on.astype(np.float32), p['csmooth'] * s.K)[on]; del full
        C = np.hypot(L[:, 1], L[:, 2]); h = np.degrees(np.arctan2(L[:, 2], L[:, 1])); l = L[:, 0]
        bell = lambda q, c, wd: np.exp(-((q - c) / wd) ** 2)
        C = C * (1 + (p['chroma'] - 1) * ss(C, .02, .08))
        h = h - p['warm'] * bell(h, 110, 17)                                              # lemon to gold
        h = h - p['amber'] * bell(h, 97, 24) * bm * (1 - ss(l, p['a0'], p['a1']))          # dim gold leans to amber
        dk = bm * (1 - ss(l, .34, .62))
        C = C * (1 + .25 * dk * bell(h, 55, 30)); tl = bell(h, 165, 35) * bm * ss(C, .02, .06)
        h = h - p['ember'] * dk * bell(h, 62, 22)                                         # lacquer under the net: red-brown
        C = C * (1 + .3 * p['teal'] * tl); l = l * (1 + .10 * p['teal'] * tl)
        cap = .985 - .06 * ss(C, .08, .2); wd = .16 - .08 * bm; kn = cap - wd
        L[:, 0] = np.where(l > kn, kn + wd * (1 - np.exp(-(l - kn) / wd)), l)
        L[:, 1] = C * np.cos(np.radians(h)); L[:, 2] = C * np.sin(np.radians(h))
        o = np.zeros(a.shape + (3,), np.float32); o[on] = np.clip(gamut(L), 0, 1)
        if p['bloom']:
            hot = np.maximum(o - .35, 0) * a[..., None]
            o = 1 - (1 - o) * (1 - np.clip(p['bloom'] * (s.g(hot, 7) + s.g(hot, 28)), 0, 1))
        z = srgb(o); z = np.clip(z + p['sharp'] * (z - s.g(z, .9)), 0, 1) * a[..., None]
        return np.where(a[..., None] < .02, 0, z).astype(np.float32)


def finish(z, W, H, name, sharp=.25):
    """lay the picture in the middle of a W x H ground of exact black, size it, write it"""
    h, w = z.shape[:2]; k = 1.
    if (w, h) != (W, H):
        ph, pw = max(h, round(w * H / W)), max(w, round(h * W / H))
        full = np.zeros((ph, pw, 3), np.float32); y, x = (ph - h) // 2, (pw - w) // 2; full[y:y + h, x:x + w] = z
        z = np.clip(cv2.resize(full, (W, H), interpolation=cv2.INTER_AREA), 0, 1)
        z = np.clip(z + sharp * (z - cv2.GaussianBlur(z, (0, 0), .8)), 0, 1)
    from PIL import Image, ImageCms
    im = (z * 255 + .5).astype(np.uint8); im[im.max(-1) <= 2] = 0
    Image.fromarray(im).save(D + name, icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
    return im

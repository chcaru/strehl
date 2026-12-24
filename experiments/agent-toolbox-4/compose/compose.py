"""A composition is a list of panes: one sheet of glass each, with one thing on it, a place on the page and a place
in depth. Pressed flat it is a plate; pulled apart it is a separation. Sketch code, plain numpy and cv2.

    python compose.py flat|apart|film out.jpg

`scene()` is the one list. `flat` and `apart` read the same list; only the arrangement differs.
"""
import sys
sys.path.insert(0, 'C:/strehl-scratch/impl/tb3-plate-and-motion/pylib')
import cv2, numpy as np
from sheet import Sheet, decode, encode
cv2.setNumThreads(4)
NAME, NAME_I = 'ebgaramond-EBGaramond_wght.ttf', 'ebgaramond-EBGaramond-Italic_wght.ttf'
FACT, FACT_M = 'barlowcondensed-BarlowCondensed-Regular.ttf', 'barlowcondensed-BarlowCondensed-Medium.ttf'
INK, DIM, HAIR, AMBER = (.90, .88, .83), (.62, .61, .58), (.50, .50, .48), (.93, .60, .12)
FW, FH = 6444., 8412.                                      # the frame of the finished file; master = frame + (100, 604)
AX, AY = 100, 604
s_ = lambda n: np.load('small/%s.npy' % n)
def ss(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def soft(x, r): return cv2.GaussianBlur(x, (0, 0), r)


class Pane:
    """name, what is on the glass (premultiplied linear RGBA), its mark, one line of words, z in panes from the back"""
    def __init__(self, name, rgba, mark, does, z, wide=1., on=True): self.wide = wide; self.name, self.rgba, self.mark, self.does, self.z, self.on = name, rgba, mark, does, z, on


def glass(rgb, a): return np.dstack([decode(rgb) * a[..., None], a]).astype(np.float32)
def change(a, b, lo, hi, body, r=1.2): return soft(ss(np.abs(a - b).max(-1), lo, hi), r) * body


def scene():
    S = {n[0]: s_(n) for n in ['0-merge', '1-glints', '2-haze', '3-dust', '4-curve', '5-map', '6-pure', '7-ground']}
    al, fill, m = s_('alpha'), s_('fill'), s_('map'); body = al
    amber = np.zeros_like(S['3']) + np.array(AMBER); f = soft(cv2.dilate(fill, np.ones((5, 5))), 1.)
    t = np.clip(m / 1.2, -1, 1); cold, warm = np.float32([.16, .42, .86]), np.float32([.96, .50, .10])
    gain = np.where(t[..., None] < 0, cold, warm); ga = np.abs(t) ** .8 * body
    edge = np.clip(np.abs(cv2.Sobel(al, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(al, cv2.CV_32F, 0, 1)), 0, 1)
    return [
        Pane('Merge', glass(S['0'], al), 'mixed', '181 planes, as merged today', 0),
        Pane('Glints', glass(S['1'], change(S['0'], S['1'], .008, .05, al)), 'chosen', 'their rings, strikes out', 1),
        Pane('Haze', glass(S['2'], change(S['1'], S['2'], .008, .05, al)), 'chosen', 'blurred light taken off', 2),
        Pane('Dust', glass(amber, f), 'drawn', '56 places, 1.27 %', 3),
        Pane('Curve', glass(S['4'], al), 'toned', 'depth, relief, colour', 4),
        Pane('Even halves', glass(np.broadcast_to(gain, S['0'].shape), ga), 'toned', 'up and down 1.3 stops', 5),
        Pane('Pure', glass(S['6'], change(S['5'], S['6'], .01, .06, al)), 'toned', 'rose stays rose', 6),
        Pane('Ground', glass(np.zeros_like(S['3']) + np.array(INK), edge * .75), 'cut', 'black outside this line', 7),
        Pane('Finished', glass(S['7'], al), 'as chosen', 'C finished', 8),
        Pane('Words', wordglass(), 'type', 'ten names, by hand', 9.7, wide=1.62),
    ]


# places are x, y of the upright master, as everywhere. The words are the hand's: none is from a record
LABELS = [('antenna', (2102, 1420), 'l'), ('tarsus', (940, 1800), 'l'), ('femur', (2020, 2790), 'l'), ('elytron', (2250, 4020), 'l'), ('tibia', (1440, 6330), 'l'),
          ('compound eye', (3730, 1390), 'r'), ('claw', (5740, 1790), 'r'), ('pronotum', (3950, 2430), 'r'), ('suture', (3215, 7350), 'r'), ('tarsal pads', (5700, 5420), 'r')]


def words(s, box, k, pt=13, lw=.13):
    """names on the front glass; `k` page mm a master px. A leader runs level, from the name to a small square on the animal"""
    x0, y0, w, h = box
    for word, (x, y), side in LABELS:
        gx, gy = x0 + (x - AX) * k, y0 + (y - AY) * k; ex = x0 - 6 if side == 'l' else x0 + w + 6
        s.line((ex, gy), (gx, gy), INK, lw, .8); s.square((gx, gy), INK, .95 * lw / .13)
        s.type((ex + (-1.8 if side == 'l' else 1.8), gy + .096 * pt), word, NAME_I, pt, INK, 'r' if side == 'l' else 'l', wght=400)


def wordglass():
    """the plate's own words, on a glass 1.62 times as wide, in place over the animal"""
    s = Sheet(405, 250 * FH / FW, 170 * 0.72); words(s, (77.5, 0, 250, 250 * FH / FW), 250 / FW, 22, .3)
    return np.dstack([s.px, np.clip(s.px.max(-1) / decode(np.float32(max(INK))), 0, 1)]).astype(np.float32)


def flat(out, ppi=150):
    """the scientific plate: pointers, names, size legend, details at the side, a section, and what was done"""
    s = Sheet(418, 356, ppi); box = (44, 24, 226, 226 * FH / FW); k = box[2] / FW; full = np.load('states/7-ground.npy', mmap_mode='r')
    def put(x, y, w, h, place, half):                                       # any place of the animal, at any size, on the page
        cx, cy = place[0] - AX, place[1] - AY; hw, hh = half, half * h / w; q = np.asarray(full[int(cy - hh):int(cy + hh), int(cx - hw):int(cx + hw)], np.float32) / 65535
        X, Y, W, H = [round(v * s.k) for v in (x, y, w, h)]; s.px[Y:Y + H, X:X + W] = cv2.resize(decode(q).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    put(*box, (FW / 2 + AX, FH / 2 + AY), FW / 2); words(s, box, k, 12.5)
    at = lambda x, y: np.array([box[0] + (x - AX) * k, box[1] + (y - AY) * k]); C = 330.; w = 66.
    def head(y, n, t, more): a = s.type((C, y), n, NAME, 12.5, INK, wght=500); b = s.type((C + a + 1.8, y), t, FACT_M, 8.4, INK, track=60); s.type((C + a + b + 4.2, y), more, FACT, 8, DIM, track=15)
    for n, t, p, half, y in (('1', 'PITS', (3968, 3950), 420, 30.), ('2', 'FOOT', (5790, 5470), 560, 122.)):
        put(C, y, w, w, p, half); s.rule((C, y, w, w), HAIR, .1); head(y - 2.6, n, t, '%.1f times the figure' % (w / (2 * half) / k))
        q = [at(p[0] + a * half, p[1] + b * half) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]; s.poly(q, INK, .13)
        e = C - 4 - 3 * (n == '2'); s.poly([q[1], (e, q[1][1]), (e, y), (C, y)], HAIR, .1)
    z = np.load('height.npy'); rows = np.arange(250, 2320, 8); col = np.array([np.median(z[r:r + 8, 850:900]) for r in rows]); lo, hi = col.min(), col.max()
    y0 = 214.; head(y0 - 2.6, '3', 'HEIGHT', 'along the suture, head at the left'); s.line((C, y0 + 26), (C + w, y0 + 26), HAIR, .1)
    s.poly([(C + (r - 250) / 2070 * w, y0 + 25 - (v - lo) / (hi - lo) * 21) for r, v in zip(rows, col)], (.45, .95, .82), .2)
    s.type((C, y0 + 31), 'planes %.0f to %.0f of 181; one plane in mm: not held' % (lo, hi), FACT, 8, DIM, track=15)
    L = 1000 * k; y = 338.; s.line((44, y), (44 + L, y), INK, .22)
    for i in range(6): s.line((44 + L * i / 5, y), (44 + L * i / 5, y - (2 if i in (0, 5) else 1.2)), INK, .12)
    s.type((44, y + 4.6), '1,000 px', FACT_M, 9, INK, track=40); s.type((60, y + 4.6), 'of the master. Its size in mm is not held by this stack', FACT, 8, DIM, track=15)
    s.type((C, 262), 'Cyphogastra javanica', NAME_I, 23, INK, wght=400); s.type((C + .2, 268.5), 'A jewel beetle, family Buprestidae', NAME, 11, INK, wght=400)
    s.type((C + .2, 273.6), 'Name as given to the stack, not checked', NAME_I, 10, DIM, wght=400); s.line((C, 279), (C + w, 279), HAIR, .1); y = 285.5
    for a, b in [('LIGHT', '181 planes, merged, restored for'), ('', 'the blur of the lens'), ('TONED', 'curve, colour, and the two wing'), ('', 'cases brought to equal light'), ('DRAWN', '1.27 %, skin from near by over'), ('', 'dust. Ground set to black'),
                 ('NOT CLEARED', 'three switches of the merge'), ('NAMES', 'of parts: by an agent, by eye')]:
        y += 1.6 if a else 0; a and s.type((C, y), a, FACT_M, 7.4, INK, track=80); s.type((C + 20, y), b, FACT, 8.4, DIM, track=15); y += 4.3
    save(s, out)


def save(s, out):
    from PIL import Image, ImageCms
    prof = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    Image.fromarray((encode(s.px) * 255 + .5).astype(np.uint8)).save(out, quality=92, subsampling=0, icc_profile=prof); print(out, s.size)


def camera(turn, tilt, dist):
    a, b = np.radians(turn), np.radians(tilt); c, d, e, f = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    def P(p):                                                                  # world mm (x right, y down, z to the viewer) to page mm
        x, y, z = np.asarray(p, float).T; x1, z1 = c * x + d * z, -d * x + c * z; y1, z2 = e * y + f * z1, -f * y + e * z1
        q = dist / (dist - z2); return np.stack([x1 * q, y1 * q], -1)
    return P


def lay(s, rgba, P, ctr, w, h, z):
    """one pane laid into the page: over, in linear light"""
    q = P([(-w / 2, -h / 2, z), (w / 2, -h / 2, z), (w / 2, h / 2, z), (-w / 2, h / 2, z)]) + ctr
    n = (rgba.shape[1], rgba.shape[0]); src = np.float32([(0, 0), (n[0], 0), (n[0], n[1]), (0, n[1])]) - .5
    M = cv2.getPerspectiveTransform(src, np.float32(q * s.k - .5)); r = cv2.warpPerspective(rgba, M, s.size, flags=cv2.INTER_LINEAR)
    s.px *= 1 - r[..., 3:]; s.px += r[..., :3]; return q


def shrink(rgba, f): return cv2.resize(rgba, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)


def apart(out, panes=None, gap=60., turn=52., tilt=8., w=132., ppi=120, page=(700, 262), dist=1500., text=True, pick=None):
    panes = panes or scene(); panes = [p for p in panes if p.on]; h = w * FH / FW; s = Sheet(*page, ppi); P = camera(turn, tilt, dist)
    n = max(p.z for p in panes) + 1; mid = np.array([page[0] / 2 - 18, page[1] / 2 - 12]); f = w * s.k / 1839 * 1.0
    z = [(p.z - (n - 1) / 2) * gap for p in panes]
    base = P([(-w / 2, h / 2, v) for v in z]) + mid
    W0 = w
    for p, v in sorted(zip(panes, z), key=lambda t: t[1]):
        w = W0 * p.wide
        c = P([(-w / 2, -h / 2, v), (w / 2, -h / 2, v), (w / 2, h / 2, v), (-w / 2, h / 2, v)]) + mid
        g = np.zeros((8, 8, 4), np.float32); g[..., 3] = .10; g[..., :3] = .0035                       # the glass itself: a breath of grey
        lay(s, g, P, mid, w, h, v); lay(s, shrink(p.rgba, min(1, f)), P, mid, w, h, v)
        s.poly([*c, c[0]], INK if p.name == 'Finished' else HAIR, .12, .9 if p.name == 'Finished' else .55)
        if text:
            a = c[3]; col = AMBER if p.mark == 'drawn' else INK
            s.line(a, a + (0, 16), HAIR, .1, .8); a = a + (1.8, 5.6); s.type(a, str(int(p.z) + (p.z < 9.5)), NAME, 12, DIM, wght=400); w_ = s.type(a + (5.6 if p.z > 9 else 4.2, 0), p.name, NAME_I, 14, INK, wght=400)
            s.type(a + (.2, 5.2), p.mark.upper(), FACT_M, 7.4, col, track=90); s.type(a + (.2, 9.4), p.does, FACT, 8, DIM, track=15)
    save(s, out); return s


if __name__ == '__main__':
    {'flat': flat, 'apart': apart}[sys.argv[1]](sys.argv[2])

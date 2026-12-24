"""The weevil's plate: python plate_weevil.py <out-stem> [ppi] [paper]

A sheet of 320 x 420 mm. Everything with a size is computed from the ruler of the view it belongs to: the
beetle is printed ten times life size, its pronotum forty times from a second stack, its relief three times,
and once as large as it is.
"""
import sys

sys.path.insert(0, 'C:/strehl-scratch/impl/tb3-plate-and-motion/pylib')
import cv2
import numpy as np
from skimage.measure import approximate_polygon, find_contours

from sheet import Sheet, decode, p3_profile
from weevil import C2P, G, UM, UM_CLOSE, UM_PLANE

cv2.setNumThreads(1)
out, ppi = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 360
main, close = np.load(G + 'plain.npy', mmap_mode='r'), np.load(G + 'close.npy', mmap_mode='r')
THEME = 'paper' if 'paper' in sys.argv else 'black'
r = np.load(G + 'relief.npz')
zs, mask, STEP = r['zs'], r['m'], 8

INK, DIM, HAIR = (.90, .88, .83), (.62, .61, .58), (.50, .50, .48)
GROUND, LOW, HIGH = (0, 0, 0), (.10, .30, .62), (.45, .95, .82)
if THEME == 'paper':
    INK, DIM, HAIR = (.10, .10, .11), (.36, .35, .34), (.50, .49, .47)
    GROUND, LOW, HIGH = (.93, .915, .88), (.45, .62, .72), (.02, .30, .38)
    alpha = np.load(G + 'alpha.npy', mmap_mode='r')
    main = np.array(main)
    paper = decode(np.array(GROUND))
    for y0 in range(0, len(main), 512):
        main[y0:y0 + 512] += paper * (1 - alpha[y0:y0 + 512, :, None].astype(np.float32))
NAME, NAME_I = 'ebgaramond-EBGaramond_wght.ttf', 'ebgaramond-EBGaramond-Italic_wght.ttf'
FACT, FACT_M = 'barlowcondensed-BarlowCondensed-Regular.ttf', 'barlowcondensed-BarlowCondensed-Medium.ttf'

W, H = 320., 420.
s = Sheet(W, H, ppi, GROUND)

# ---- the beetle, x 10: how many source px a page holds follows from the ruler
PXMM = 1000 / UM                                   # master px in a millimetre of beetle
def seen(times, w_mm):
    return w_mm / times * PXMM


bx, by, bw, bh = 24., 24., 180., 372.
a = s.view(main, (bx, by, bw, bh), (3680., 5470., seen(10, bw)), um=UM, name='beetle')

# ---- the pronotum, x 40, from the close stack, turned to stand as the beetle stands
C0, CW, IY = 220., 80., 70.
turn = np.degrees(np.arctan2(C2P[1, 0], C2P[0, 0]))
c = s.view(close, (C0, IY, CW, CW), (4330., 3230., CW / 40 * 1000 / UM_CLOSE), turn=-turn, um=UM_CLOSE, name='pronotum')

# ---- as large as it is
nx, ny = C0 + 8.6, 360.5
n = s.view(main, (nx - 9, ny, 18., 38.), (3680., 5470., seen(1, 18.)), um=UM, name='life size')
PICTURES = s.coded()

# Where the inset stands on the beetle: its corners carried through both registrations.
half = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]]) * c.frame[2] / 2
t = np.radians(c.turn)
corner = half @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]) + c.frame[:2]
onp = corner @ C2P[:, :2].T + C2P[:, 2]
q = [a.at(*p) for p in onp]
s.poly(q, (.90, .88, .83), .12)
s.rule((C0, IY, CW, CW), HAIR, .1)
s.poly([q[1], (C0 - 5, q[1][1]), (C0 - 5, IY), (C0, IY)], HAIR, .1)

# ---- the relief, x 3: heights every 0.5 mm
rx, ry, T3 = C0, 184.5, 3.
to = lambda p: np.array([rx + 23 + (p[0] - 3680) / PXMM * T3, ry + 57 + (p[1] - 5470) / PXMM * T3])
z = np.where(np.isfinite(zs), zs, 0) * UM_PLANE / 1000        # mm above the first plane
STEP_MM = .5
for contour in find_contours(mask.astype(float), .5):
    if len(contour) > 150:
        p = approximate_polygon(contour, .7)
        s.poly([to((v[1] * STEP + 3.5, v[0] * STEP + 3.5)) for v in p], INK, .09, .85)
levels = np.arange(np.floor(np.nanmin(zs) * UM_PLANE / 1000 / STEP_MM) * STEP_MM, np.nanmax(zs) * UM_PLANE / 1000, STEP_MM)
for i, lv in enumerate(levels):
    for contour in find_contours(np.where(mask, z, np.nan), lv):
        if len(contour) > 60:
            p = approximate_polygon(contour, .5)
            f = (lv - levels[0]) / (levels[-1] - levels[0])
            col = tuple(np.array(LOW) * (1 - f) + np.array(HIGH) * f)
            s.poly([to((v[1] * STEP + 3.5, v[0] * STEP + 3.5)) for v in p], col, .13 if i % 4 == 0 else .07)

# ---- the section along the suture, at the same three times, beside the relief it is cut from
x_cut = 3600.
rows = np.arange(1640, 8300, 8)
col = np.nanmean([zs[(rows / STEP).astype(int), int(x_cut / STEP) + d] for d in range(-3, 4)], 0) * UM_PLANE / 1000
z0 = np.nanmin(zs) * UM_PLANE / 1000
sx = C0 + 47.
pts = [(sx + (h - z0) * T3, to((x_cut, y))[1]) for y, h in zip(rows, col) if np.isfinite(h)]
s.line((sx, pts[0][1] - 1), (sx, pts[-1][1] + 1), HAIR, .07)
s.poly(pts, HIGH, .16)
for y in (to((x_cut, 1500))[1], to((x_cut, 8440))[1]):
    s.line((to((x_cut, 0))[0], y - 1), (to((x_cut, 0))[0], y + 1), INK, .1)

# ---- words
s.type((C0, 34), 'Glitter weevil', NAME, 35, INK, wght=400)
s.type((C0, 42.5), 'A true weevil, family Curculionidae', NAME_I, 12.5, INK, wght=400)
s.type((C0, 48.2), 'Species not determined', NAME_I, 12.5, DIM, wght=400)


def fact(x, y, text, colour=DIM, pt=7.6, align='l', f=FACT, track=25):
    return s.type((x, y), text, f, pt, colour, align, track=track)


def head(x, y, number, text, more):
    w = s.type((x, y), number, NAME, 12.5, INK, wght=500)
    w2 = s.type((x + w + 1.8, y), text, FACT_M, 8.4, INK, track=60)
    fact(x + w + w2 + 4.2, y, more)


head(C0, IY - 2.6, '1', 'PRONOTUM', '40 times life size, from a second, closer stack')
head(C0, 180.5, '2', 'RELIEF', '3 times')
head(C0 + 45.5, 180.5, '3', 'SECTION', '3 times')
fact(C0, 299.5, 'Height lines every 0.5 mm, read from the focus of each place')
s.type((C0 + 21, ny + 20), 'As large as it is', NAME_I, 12.5, INK, wght=400)

# leaders: (plate px on the beetle, bend, side, word)
MARGIN = 24.
for p, side, y, word in [((2170, 1580), 'l', None, 'tarsus'), ((1960, 2900), 'l', None, 'tibia'), ((2180, 3820), 'l', None, 'femur'),
                         ((2560, 5430), 'l', None, 'elytron'), ((2900, 9950), 'l', None, 'claw')]:
    g = a.at(*p)
    s.line((MARGIN + 14, g[1]), g, INK, .1, .8)
    s.square(g, INK, .75)
    s.type((MARGIN + 12.2, g[1] + 1.05), word, NAME_I, 11, INK, 'r', wght=400)
for p, word in [((3790, 1640), 'rostrum'), ((5480, 2735), 'antennal club'), ((3590, 4268), 'scutellum')]:
    g = a.at(*p)
    if word == 'rostrum':
        up = g[1] - 12
        s.poly([g, (g[0], up), (g[0] + 7, up)], INK, .1, .8)
        s.type((g[0] + 8.6, up + 1.05), word, NAME_I, 11, INK, wght=400)
    else:
        e = 192.
        s.line(g, (e, g[1]), INK, .1, .8)
        s.type((e + 1.6, g[1] + 1.05), word, NAME_I, 11, INK, wght=400)
    s.square(g, INK, .75)


def bar(view, x, y, mm, ticks, text, note=None):
    """A bar whose length is asked of the view it measures."""
    L = view.mm(mm)
    s.line((x, y), (x + L, y), INK, .22)
    for i in range(ticks + 1):
        big = i in (0, ticks)
        xx = x + L * i / ticks
        s.line((xx, y + .11), (xx, y - (2.0 if big else 1.2)), INK, .12)
    s.type((x, y + 4.6), text, FACT_M, 9, INK, track=40)
    if note:
        fact(x + s.type((x, y), text, FACT_M, 9, INK, track=40, draw=False) + 2.2, y + 4.6, note)


bar(a, MARGIN, 396., 5, 5, '5 mm', '10 times life size; true at the depth of the wing cases')
bar(c, C0, IY + CW + 6.5, .5, 5, '0.5 mm')

# ---- how it was made
y = 314.
s.line((C0, y - 5.5), (C0 + CW, y - 5.5), HAIR, .1)
text = [
    ('LIGHT', 'The beetle is captured light: 199 planes of focus, each of'),
    ('', 'four exposures, so that every colour is measured at every'),
    ('', 'place. Merged, and restored for the blur of the lens.'),
    ('PRONOTUM', 'A second stack of 153 planes, 2.91 times closer, laid on'),
    ('', 'the first by 9,495 matched points.'),
    ('DRAWN', 'Height lines, section, names and rules, all placed by'),
    ('', 'measurement. ' + ('The ground is set to black.' if THEME == 'black' else 'The paper is put in; two places by hand.')),
    ('SCALE', 'From a ruled slide and the join of the two stacks:'),
    ('', '3.87 \u00b5m a pixel, good to 4 in 100; heights to 10.'),
]
for k, v in text:
    if k:
        y += 1.8
        s.type((C0, y), k, FACT_M, 7.6, INK, track=90)
    fact(C0 + 15, y, v, pt=8.2, track=15)
    y += 4.3

print('views:')
for v in s.report:
    print(f'  {v.name}: {v.times:.3f} times life size, {v.s:.3f} source px an output px, {v.um * v.s:.2f} um an output px')
raster = s.coded()
icc = p3_profile()
s.tiff(out + '.tif', icc)
s.pdf(out + '.pdf', icc, PICTURES)
from PIL import Image
im = Image.fromarray((raster >> 8).astype('u1'))
im.resize((1600, 2100), Image.LANCZOS).save(out + '-small.png', icc_profile=icc)
print('ground at exact 0: %.2f %%' % (100 * (raster.max(2) == 0).mean()))

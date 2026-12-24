"""The picture's operations, shared by the final programs."""
import numpy as np
import hand
from hand import Field, step, LUM

def open_(): return hand.open_stack('stack', turn=270)

def parts(p):
    P = {}
    P['elytra'] = p.shape([(1850,2600),(2000,2470),(2500,2420),(2920,2440),(3230,2760),(3520,2440),(3950,2410),(4480,2480),(4640,2620),
        (4760,3300),(4800,4200),(4760,4700),(4650,5150),(4480,5600),(4300,5930),(4150,6080),(3700,6190),(3300,6230),(2800,6190),
        (2400,6060),(2150,5800),(1900,5300),(1760,4750),(1710,4200),(1760,3400)], 15) & p.body
    P['trunk'] = P['elytra'] | (p.shape([(2480,1330),(2900,1200),(3500,1200),(3850,1400),(3900,1780),(4450,2200),(4560,2420),(4640,2620),(3300,2900),(1850,2600),
        (1960,2300),(2350,1900),(2480,1750)], 15) & p.body)
    P['tail'] = p.shape([(2250,6000),(4350,6000),(4350,6500),(3320,7000),(2250,6500)], 10) & p.body & ~P['elytra']
    P['legs'] = p.body & ~P['trunk'] & ~P['tail']
    P['eyes'] = (p.shape([(2520,1800),(2505,1650),(2560,1530),(2660,1455),(2715,1470),(2700,1560),(2600,1720)], 8)
                 | p.shape([(3690,1455),(3780,1500),(3860,1600),(3890,1760),(3830,1730),(3760,1600)], 8)
                 | p.shape([(2520,1500),(2540,1390),(2680,1390),(2700,1450),(2600,1500)], 8)
                 | p.shape([(3690,1440),(3720,1390),(3810,1400),(3820,1500),(3760,1490)], 8))
    return P

def dust(p, P, size=7, over=.75):
    grey = p.chroma(3).point(lambda a: 1 - step(a, .05, .11))
    return p.glints(size, over) & grey & ~P['elytra'] & ~P['eyes']

def undust(q, mask, body, reach=14, rim=3, amount=.9):
    """Bring marked specks down to the darker side of the unmarked surface round them; colour comes from there too."""
    big = mask.grow(rim)
    L = q.lum
    dark = L.blur(4 * reach)
    w = Field(lambda v: (1 - big.at(v)) * body.at(v) * np.clip(2. ** (-1.3 * (L.at(v) - dark.at(v))), 0, 4))
    rgb = q.rgb
    n1, d1 = (rgb * w).blur(reach), w.blur(reach)
    n2, d2 = (rgb * w).blur(4 * reach), w.blur(4 * reach)
    def fn(v):
        a = rgb.at(v)
        f = (n1.at(v) + .03 * n2.at(v)) / np.maximum(d1.at(v) + .03 * d2.at(v), 1e-5)
        m = big.blur(1).at(v) * amount
        return a + (np.minimum(f, a * 1.05 + 1e-5) - a) * m
    return q._new(Field(fn), 'undust')

def pieces(mask, lo, hi, fill=.42, stretch=2.4, k=2):
    """Only the compact pieces of a mask between lo and hi px across: crumbs, not bristles and not sheen."""
    import cv2
    m = (mask.whole(k)[..., 0] > .4).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    w, h, A = [st[:, i].astype(float) for i in (2, 3, 4)]
    d = np.sqrt(A) * k
    ok = (d >= lo) & (d <= hi) & (A / (w * h) >= np.where(d < 9, 0, fill)) & (np.maximum(w, h) / np.maximum(np.minimum(w, h), 1) <= np.where(d < 9, 3, stretch))
    ok[0] = False
    return hand.field(ok[lab].astype(np.float32), k)

def cleaned(p, P):
    B = p.body
    a = pieces(dust(p, P, 7, .7), 2, 40)
    q = undust(p, a, B, 14, 3, .95)
    b = pieces(dust(q, P, 24, 1.1) & q.light(-7.5, 5), 22, 110)
    return undust(q, b, B, 36, 6, .97), a, b

def grade(q, p, P, gold=90, dome=3.0, legs=2.1):
    E, B = P['elytra'], p.body
    Lb = q.lum.blur(22)
    # legs: the dark lacquer comes up, the metal lines keep their light
    up = Lb.point(lambda a: legs - (legs - .55) * step(a, -7.2, -3.2))
    q = q.expose(up, P['legs'])
    # the web of haze between leg and body goes to black
    q = q.expose(Lb.point(lambda a: -3. * (1 - step(a, -11.2, -9.3))), B & ~E)
    q = q.expose(1.0, P['tail'])
    head = P['trunk'] & ~E
    q = q.expose(.75, head)
    # pits: the grey bloom on their floor goes down, emerald and lacquer stay
    grey = p.chroma(5).point(lambda a: 1 - step(a, .05, .12)) & E
    q = q.expose(-1.3, grey).colour(1.22, 0, E)
    # one lamp, high at the upper left, on the trunk
    f = p.facing(118, 38, 260)
    q = q.expose(f.point(lambda a: np.clip(dome * (a - .62), -1.9, .8)), (B & ~P['legs']).blur(25))
    q = q.gather(gold, .55, 30, E | head)
    return q

TONE = dict(exposure=1.6, contrast=1.35, white=2.0, glint_colour=.62, glints=.12)

def heart(g, p, P, pool=1.6, veil=.05, bloom=.13):
    """Gold: shadows to amber, one pool of light at the heart, the lacquer between the drops lit, a little bloom."""
    E, T = P['elytra'], P['trunk']
    gold = p.hue(105, 45) & T
    dark = g.lum.point(lambda a: 1 - step(a, -4.5, -1.2))
    g = g.colour(1.1, -16, gold & dark)
    ring = p.ellipse(3150, 3450, 1950, 3000, 1)
    g = g.expose(ring.point(lambda a: -.85 + pool * a), T.blur(15))
    lac = p.hue(50, 35).blur(6) & E
    g = g.expose(.75, lac).colour(1.2, -4, lac)
    return g.glow(45, bloom, -1.0, T).glow(260, veil, -.5, T)

def mend(rgb, k):
    """Single broken pixels (black dots in the brightest drops) take the median of their neighbours."""
    import cv2
    if k > 2: return rgb
    n = 5 if k == 1 else 3
    m = np.stack([cv2.medianBlur(np.ascontiguousarray(rgb[..., i]), n) for i in range(3)], -1)
    d = np.log2(np.maximum(rgb @ LUM, 2e-5) / np.maximum(m @ LUM, 2e-5))[..., None]
    lit = step(np.log2(np.maximum(m @ LUM, 2e-5)), -5, -3.5)[..., None]
    return rgb + (m - rgb) * step(-d, .35, .9) * lit

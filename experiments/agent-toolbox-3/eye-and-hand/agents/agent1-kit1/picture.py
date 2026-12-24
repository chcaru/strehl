"""The beetle, from the untouched stack to the light on the screen. final*.py choose the frame."""
import time
import numpy as np
import hand
from hand import Win, Field
from ops import *
from clean import clean, ELYTRA

FRONT = [(7000, 1950), (7600, 2150), (8350, 2500), (8450, 3900), (7700, 4000), (7200, 4600), (7060, 4400), (7060, 3500),
         (6780, 3230), (7060, 2900)]

FAN = [(7652, 3970), (7690, 3945), (7800, 3950), (7800, 4030), (7690, 4110), (7615, 4110), (7600, 4085), (7632, 4040), (7640, 3985)]


def dome(x, E, cx=5500, cy=2900, rx=2700, ry=1650, top=1., fall=2.5, low=-1.8):
    """A pool of light on the wing cases: +top stops at its centre, falling with the square of the distance."""
    def fn(w):
        Y, X = np.mgrid[:w.shape[0], :w.shape[1]].astype(np.float32) * w.k
        d2 = ((X + w.x - cx) / rx) ** 2 + ((Y + w.y - cy) / ry) ** 2
        return np.maximum(top - fall * d2, low)
    return x.expose(Field(fn), E)


def picture(k0=2, box=None, pits=1.5, tone=None, **pool):
    """k0 2 is enough for the whole plate; a crop is worked out at 1, inside box only."""
    t = time.time()
    p = hand.open_stack('stack')
    B = lambda q: bake(q, k0, box=box)                                                                 # noqa: E731
    q = p.mix(p.rgb.point(lambda a: a * 0 + 3e-5), p.shape(FAN, 4), 'the ghost of a hair fan, out of focus, off the thorax')
    q = q.heal(7625, 3962, 26, (7560, 3915)).heal(6757, 1655, 30, (6805, 1625)).heal(3263, 3177, 34, (3263, 3090))
    q, dust, deposit = clean(q)
    # colour: what no screen can show is eased inside, blue is kept blue, the grey in the pits steps back
    q = azure(gamut(q, t=.8, top=.99))
    q = B(q.colour(2., mask=deposit).expose(-.9, deposit))
    E = q.shape(ELYTRA, 60)                                                     # the wing cases
    H = q.shape(FRONT, 40) & q.body                                             # thorax, head
    # light: legs, head and tail tip are lifted out of the dark by their own depth in it; the wing cases hardly
    F = flat(q, 220)
    q = B(q.expose(F.point(lambda v, m: np.clip(.6 * (-4.5 - v), 0, 3.2) * (1 - .8 * m), E)))
    q = B(q.detail(50, pits, E))
    skin = q.light(-9.5, -5.2, 1.5) & q.hue(45, 45)
    claws = q.ellipse(700, 3350, 330, 650)
    q = B(one_gold(q.expose(1.1, skin & E).colour(1.25, 8, skin), E | H, low=72, high=94).expose(.5, H).expose(.5, claws))
    # the hot blue of the feet keeps its colour, the black head shows its green and its grain
    feet = q.shape([(350, 1500), (2000, 1500), (3150, 1080), (3050, 1500), (2300, 2250), (900, 3100), (2000, 3850), (2660, 4950), (2300, 5000), (350, 4500)], 60)
    hot = q.light(-4.6, 6, 1.6) & q.hue(265, 40) & ~E
    head = q.shape([(7230, 1950), (7600, 2150), (8300, 2450), (8420, 3200), (8250, 3950), (7700, 4000), (7230, 4500), (7800, 3300)], 60) & q.body
    q = q.expose(.45, feet).expose(-1., hot).colour(1.15, -11, hot)
    q = B(q.detail(40, 1.5, head).colour(1.45, -6, head & q.light(-12, -5)).expose(.4, head & q.light(-12, -4.5)))
    # the gold holds five stops over white: its glitter, some 8 px large, is drawn out before the screen flattens it
    q = q.detail(9, 1.9, E & q.light(-2.5, 9, 2.), limit=2.5)
    q = dome(q, E, **pool)
    try:
        import psutil
        peak = ', peak memory %.2f GB' % (psutil.Process().memory_info().peak_wset / 2 ** 30)
    except (ImportError, AttributeError):
        peak = ''
    print('worked out in %.0f s%s' % (time.time() - t, peak))
    return q.develop(**{**dict(white=6, exposure=1.15, contrast=1.75, glint_colour=.6), **(tone or {})})

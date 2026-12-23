"""One account of honesty instead of four: shares of light read from the kernel's own text, and checked by a dye.   python -B shares.py

The ledger note wants shares of light per pixel (captured, elsewhere, generated ...), the kernels note reads a class from the kernel's text. Here one type does both. A value carries its light, the part of
it that each SOURCE put in (the parts sum to the light), and, apart from that, which sources had a VOTE: their light went into a weight or a choice, and never shows as a part. The dye: change the light of
one source, run the kernel again as plain numbers. Every pixel that moves must carry a part or a vote of that source.

Written before the first run. It stands if, for every kernel, no pixel moves without a part or a vote, and if the check catches the last kernel, which hides a vote on purpose (it must fail).
Made picture, 256 x 256: texture, with a drawn patch of 24 px and a patch taken from elsewhere of 16 px. A test of the arithmetic, not of any product code."""
import numpy as np

SRC = ('captured', 'elsewhere', 'generated', 'added')
R = np.random.default_rng(5)
B5 = np.array([1, 4, 6, 4, 1]) / 16
LANCZOS = np.array([-.03, 0, .28, .5, .28, 0, -.03])


def conv(a, k):
    for ax in (0, 1):
        a = sum(w * np.roll(a, i - len(k) // 2, ax) for i, w in enumerate(k))
    return a


class V:
    """v: the light or number. c: the part of every source (light only). t: who voted. neg: a part was subtracted somewhere."""
    def __init__(s, v, c=None, t=None, neg=False):
        s.v, s.c, s.neg = v, c, neg
        s.t = np.zeros((4,) + np.shape(v), bool) if t is None else t

    def seen(s):  # everybody who can move this value
        return s.t if s.c is None else s.t | (np.abs(s.c) > 0)

    def __add__(s, o):
        if not isinstance(o, V):  # a bare number added to light is light that nobody captured
            c = s.c.copy()
            c[3] += o
            return V(s.v + o, c, s.t, s.neg)
        return V(s.v + o.v, s.c + o.c, s.t | o.t, s.neg | o.neg)

    def __sub__(s, o):
        return V(s.v - o.v, s.c - o.c, s.t | o.t, True)

    def times(s, w):  # by a number, or by a weight (which votes)
        if isinstance(w, V):
            return V(s.v * w.v, s.c * w.v, s.t | w.seen(), s.neg)
        return V(s.v * w, s.c * w, s.t, s.neg)

    def weight(s, f):  # light becomes a weight: its parts are forgotten, its sources stay as voters
        return V(f(s.v), None, s.seen())

    def filt(s, k):
        t = np.stack([conv(x.astype(float), np.abs(k)) > 0 for x in s.t])
        return V(conv(s.v, k), np.stack([conv(x, k) for x in s.c]), t, s.neg | bool((k < 0).any()))

    def tone(s, f):  # a curve is a gain that depends on the pixel's own light
        g = f(s.v) / np.maximum(s.v, 1e-9)
        return V(f(s.v), s.c * g, s.t | (np.abs(s.c) > 0), s.neg)


def picture(dye=None):
    y, x = np.mgrid[:256, :256]
    v = 200 + 60 * np.sin(x / 9) * np.cos(y / 13) + np.random.default_rng(1).normal(0, 9, (256, 256))
    who = np.zeros((256, 256), int)
    who[60:84, 60:84], who[150:166, 170:186] = 2, 1
    v[who == 2], v[who == 1] = np.random.default_rng(2).normal(230, 20, (who == 2).sum()), 180
    if dye is not None:
        v = np.where(who == dye, v * 1.3 + 7, v)
    return V(v, np.stack([np.where(who == i, v, 0.) for i in range(4)])), who


def wide(a):
    for _ in range(6):
        a = a.filt(B5)
    return a


def relief(p, who, blind):
    """A gain from the wide mean of the light. blind: drawn pixels are left out of the measurement."""
    if blind:
        on = V((who != 2) * 1.)  # the mask is a fact of the recipe, not light
        m = wide(p.times(on.v))
        n = conv(on.v, B5)
        for _ in range(5):
            n = conv(n, B5)
        m = m.times(1 / np.maximum(n, 1e-6))
        # inside a wide drawn patch nothing captured is near: the gain there is 1
        return p.times(m.weight(lambda q: np.where(n > 1e-3, (220 / np.maximum(q, 1)) ** .5, 1.)))
    return p.times(wide(p).weight(lambda q: (220 / np.maximum(q, 1)) ** .5))


def hidden(p, who):
    g = (p.v.mean() / 200) ** .5  # reads the light behind the type's back
    return p.times(g)


K = {
    'blur for a smaller size': lambda p, w: p.filt(B5),
    'the same, with a lens-shaped kernel': lambda p, w: p.filt(LANCZOS),
    'sharpen': lambda p, w: p + (p - p.filt(B5)).times(.8),
    'tone curve': lambda p, w: p.tone(lambda v: 255 * (np.maximum(v, 0) / 255) ** .8),
    'lift by 12': lambda p, w: p + 12.,
    'relief, everything votes': lambda p, w: relief(p, w, False),
    'relief, drawn pixels do not vote': lambda p, w: relief(p, w, True),
    'a vote hidden from the type (must fail)': hidden,
}
if __name__ == '__main__':
    print('%-42s %-28s | drawn light: %8s %8s %8s | dye on drawn pixels: %6s %12s | dye on the taken patch: %s' % ('kernel', 'class from the text', 'part', 'vote', 'over half', 'moved', 'unaccounted', 'moved, unaccounted'))
    for name, k in K.items():
        p, who = picture()
        o = k(p, who)
        assert np.abs(o.c.sum(0) - o.v).max() < 1e-6, name  # the parts add up to the light
        cls = 'added' if (o.c[3] != 0).any() else 'mixed' if o.neg else 'chosen'
        share = np.abs(o.c) / np.maximum(np.abs(o.c).sum(0), 1e-9)
        row = []
        for d in (2, 1):
            q, _ = picture(d)
            moved = np.abs(k(q, who).v - o.v) > 1e-9
            row += [moved.sum(), (moved & ~((np.abs(o.c[d]) > 0) | o.t[d])).sum()]
        print('%-42s %-28s | %21d %8d %8d | %27d %12d | %d, %d' % (name, cls, (share[2] > 0).sum(), o.t[2].sum(), (share[2] > .5).sum(), *row))
    print('\npixels of 65,536; the drawn patch has 576 and the taken one 256.')

"""Tone and colour, 3.1: "Show me the whole beetle, but it must stay a black beetle."
In: the light at a quarter of its size; `animal`, that lane's selection. Lengths are places of that size."""
from words import *

def disc(r): return [(x, y) for x, y in DISCS[r]]          # cv2's ellipse of radius r, handed in as a list of moves
DISCS = {}

def without_small(x, r, steps):
    """Bright things that hold no disc of radius r go; the others keep their shape. The designer repeats the
    regrowing UNTIL NOTHING CHANGES. A text must say how often, or its reach is unknown."""
    m = least_of(x, disc(r))
    for _ in range(steps): m = low(m._each('most', 1), x)
    return m

def parts(w, steps=(24, 60)):
    x = greatest(high(w.light, 0.0))
    inside = where(given(w, 'animal') > 0.5, 1.0, 0.0)
    out = []
    for r, n in zip((3, 10), steps):
        o = without_small(x, r, n)
        o = low(exp2(bell(log2(o + 2e-5) * inside, max(1, r * .6)) / high(bell(inside, max(1, r * .6)), 1e-4)), x)
        out.append(x - o)
        x = o
    l = log2(x + 2e-5)                                      # how bright each part is, edges left alone
    W = high(square(inside, 40), 1e-3)
    m = square(l * inside, 40) / W
    v = high(square(l * l * inside, 40) / W - m * m, 0.0)
    a = v / (v + 1.0)
    level = square(a * inside, 40) / W * l + square((m - a * m) * inside, 40) / W
    return out[0], out[0] + out[1], x, level                # fine, small, body, level

def developed(w, fine, small, body, level, usual, animal, **set):
    h = {k: w.handle(k, v) for k, v in {**dict(lift=0., form=1., roof=1., contrast=1., glints=1., dust=1., knee=.45, reach=.4, white=.5, depth=1.), **set}.items()}
    n = small + body
    b = level - usual
    over = 0.5 * (b - 2.5 + sqrt((b - 2.5) * (b - 2.5) + 0.25))
    g = h['lift'] + (h['form'] - 1.0) * (b - over) + (h['roof'] - 1.0) * over + (h['contrast'] - 1.0) * (log2(body + 2e-5) - level)
    away = clip(1.0 - over / 3.0, 0.0, 1.0) / high(n, 1e-9)
    m = n * exp2(g) * (1.0 + ((h['glints'] - 1.0) * (small - fine) + (h['dust'] - 1.0) * fine) * away)
    k = h['knee']
    bend = k + (1.0 - k) * ((1.0 - h['reach']) * (1.0 - exp(-high(m - k, 0.0) / (1.0 - k))) + h['reach'] * low(log2(high(m / k, 1.0)) / 8.0, 1.0))
    out = where(m > k, bend, m)
    c = high(w.light, 0.0) / high(n, 1e-9)
    y = luma(c)
    c = high(y + (c - y) * h['depth'], 0.0)
    c = c / high(greatest(c), 1e-9)
    t = clip((log2(high(m, 1e-6)) - h['white']) / 3.0, 0.0, 1.0)
    c = c + (1.0 - c) * (0.92 * t * t * (3.0 - 2.0 * t))
    return c * out * animal

def still_black(w, usual=None, steps=(24, 60), **set):
    """The whole text. `usual`, the middle level of the animal, is measured once and kept."""
    animal = given(w, 'animal')
    p = parts(w, steps)
    if usual is None: usual = w.measure('usual', lambda u: parts(u, steps)[3], share=0.5, where=lambda u: given(u, 'animal'), zoom=0)
    return developed(w, *p, usual, animal, **set)

def lightness(v):
    y = high(luma(v), 0.0)
    return where(y > 0.008856, 116.0 * high(y, 1e-9) ** (1 / 3) - 16.0, 903.3 * y)

def aim(read, handle, wanted, lo, hi, turns=14):
    """Turns one handle until what is read is what was wanted. The number it finds is written down."""
    for _ in range(turns):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if read(**{handle: mid}) < wanted else (lo, mid)
    return (lo + hi) / 2

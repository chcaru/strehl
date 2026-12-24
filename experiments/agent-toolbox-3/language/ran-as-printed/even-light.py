"""Form and light, A: "I want even light without bright spots." Gains only. The outline comes from the depth
page: `m` is that lane's member mask, in cells of 16 places. `cells` runs on the cells, `even` on the picture."""
from words import *

ROUND = sorted(((x, y) for x in range(-5, 6) for y in range(-5, 6) if x * x + y * y <= 25), key=lambda p: p[0] ** 2 + p[1] ** 2)

def carried(v, m):
    """Outside m the value of the nearest place inside it, up to five cells away. The designer's has no limit."""
    o = have = None
    for p in ROUND:
        a, b = places_at(v, *p), places_at(m, *p)
        o, have = (a * b, b) if o is None else (where(have > 0.5, o, a * b), high(have, b))
    return o

def around(l, core, s):
    r = int(4 * s + .5)
    return carried(bell(l * core, s, r) / high(bell(core, s, r), 1e-6), core)

def cells(w, usual=None):
    l, m = w.light[0], w.light[1]                           # local light in stops, and the outline
    core = least_of(m, CROSS)
    wide = around(l, core, 9.0)
    if usual is None: usual = w.measure('usual', lambda u: around(u.light[0], least_of(u.light[1], CROSS), 9.0), share=0.5, where=lambda u: u.light[1], zoom=0)
    hot = high(around(l, core, 1.8) - wide - 1.0, 0.0)      # the lamps' own broad patches
    gain = bell(carried(clip(usual + 1.0 - wide, -6.0, 5.0) - hot, m), 0.7, 3)
    grown = most_of(m, CROSS)
    return [gain, around(l, core, 3.0), least_of(core, CROSS), grown, most_of(grown, CROSS)]

def ground(w): return bell(luma(w.light), 1.2)              # read at a quarter of the size: 1.3 x its 99th part in a hundred

def even(w, black):
    f = lambda n: given(w, n)
    l = log2(high(bell(luma(w.light), 4.8), 1e-7))
    edge = log2(high(0.25 * exp2(f('beside')), black))
    k = bell(ramp(l, edge, edge + 1.0), 3.2)
    o = high(clip(f('inside'), 0.0, 1.0), k * clip(f('near'), 0.0, 1.0))
    o = where(o < 0.02, 0.0, where(f('far') < 0.5, 0.0, o))
    return w.light * exp2(f('gain')) * o

def seen(v, stops_up):
    """That lane's display."""
    x = high(v * 2.0 ** stops_up, 0.0)
    m = greatest(x)
    t = where(m > 0.7, 0.7 + 0.3 * (1.0 - exp(-(m - 0.7) / 0.3 * 0.5)), m)
    return coded(x * (t / high(m, 1e-9)))

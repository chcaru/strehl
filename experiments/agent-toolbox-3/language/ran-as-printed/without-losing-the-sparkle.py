"""Material, E: "Let me see the shell without losing the sparkle." In: the light at half its size, `keep` (the
ground key), and `form`: the light with its things taken off. `form` comes through a door: see README."""
from words import *

def together(w, form, white=0.30, raise_things=3.0, power=0.62):
    q, keep = high(w.light - 2.9e-4, 0.0), given(w, 'keep')
    y = high(luma(q), 0.0)
    things = y - form
    body = where(keep > 0.5, 1.0, 0.0)
    shell = bell(q * (form / high(y, 1e-9)) * body, 5.0) / high(bell(form * body, 5.0), 1e-9)     # the shell's colour is broad
    lifted = white * (high(form, 0.0) / white) ** power
    return shell * bell(lifted, 1.0) + q / high(y, 1e-9) * things * raise_things

def handed(w): return given(w, 'form')
def opened(w, r=5):
    """What the calculus can say by itself: things are what no square of 2 r + 1 places fits under."""
    y = high(luma(high(w.light - 2.9e-4, 0.0)), 0.0)
    return bell(y._each('least', r)._each('most', r), 2.0)
def by_opening(w): return low(opened(w), high(luma(high(w.light - 2.9e-4, 0.0)), 0.0))

def seen(v, keep, white=0.30):
    """That lane's display."""
    v = high(v, 0.0) / white * keep
    x = greatest(v)
    t = low(where(x <= 0.5, x, 0.5 + 0.5 * (1.0 - exp(-(x - 0.5) / 0.5))), 1.0)
    hot = clip(log2(high(x, 1e-9) / 2.0) / 4.0, 0.0, 1.0) * 0.75
    v = v * (t / high(x, 1e-12))
    return coded(v + (t - v) * hot)

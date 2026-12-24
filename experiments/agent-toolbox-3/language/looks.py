"""Looks written in the calculus. Each is a few lines anybody could type; none is a feature."""
from look import *
from develop import finish, place, show, gamut_limit, relief


def edges(w, size, step, what, by):
    """The guided filter as four means: how far `what` follows itself (or a mask follows `l`) at
    this size. Gives (k, c): the smoothed field is k * l + c."""
    def slope(u):
        a, l, x, m = near(size), stops(u.light), what(u), by(u) if by else None
        ml, mx = mean(l, m, a), mean(x, m, a)
        k = (mean(l * x, m, a) - ml * mx) / (high(mean(l * l, m, a) - ml * ml, 0.0) + step * step)
        return mean(k, m, a), mean(mx - k * ml, m, a)
    return w.far(size, slope)

def bright(w):
    """The stand-in for `sharp` where no depth file was written: 0 to 10 over the stops in which this
    animal is told from its ground by brightness alone."""
    top = w.measure('top', lambda u: stops(u.light), share=0.98)
    return ramp(stops(w.light), top - 8.0, top - 6.0) * 10.0

def seen(w):
    """Where some plane of the stack saw something sharp, a little way round. It needs no
    brightness, so a black animal on a black ground is found."""
    s = ramp(w.asked('sharp', 4, bright), 1.5, 6.0)
    m = high(ramp(mean(s, over=near(0.006)), 0.42, 0.72), ramp(mean(s, over=near(0.03)), 0.62, 0.8))
    return least(most(m, near(0.012)), near(0.012))        # small holes closed

def subject(w):
    """`seen`, drawn to the picture's own edges. Sharpness is known in cells of sixteen places and
    spreads past the outline, so along the outline light far below the animal's own is ground."""
    if w.down: return w.far(0, seen)
    k, c = edges(w, 0.006, 0.5, seen, None)
    l = stops(w.light)
    def inside(u):
        core = least(seen(u), near(0.02))
        return core, mean(stops(u.light), core + 1e-4, near(0.025))
    core, own = w.far(0.02, inside)
    here = mean(l, over=near(0.0008))
    return ramp(k * l + c, 0.45, 0.9) * mix(ramp(here - own, -4.0, -2.4), 1.0, core)

def opened(w, even=0.5, crisp=1.0, glint=0.5, level=0.05, top=0.9):
    """Show a dark, glittering animal by its own surface. Large differences of light are evened,
    small ones kept, and what flashes far above its surroundings is rolled off, not cut."""
    light, m = high(w.light, 0.0), subject(w)
    even, crisp, glint, level, top = [w.handle(*h) for h in (('even', even), ('crisp', crisp), ('glint', glint), ('level', level), ('top', top))]
    l = stops(light)
    k, c = edges(w, 0.02, 1.2, lambda u: stops(u.light), seen)
    base = k * l + c
    usual = w.measure('body', lambda u: stops(u.light), share=0.5, where=lambda u: subject(u) > 0.9)
    detail = (l - base) * crisp
    detail = detail - high(detail - 1.0, 0.0) * (1.0 - glint)
    white = w.baseline['white'] - w.baseline['black']
    wide = (base - usual) * (1.0 - even)
    wide = wide - high(wide - 2.4, 0.0) * 0.45               # the mirrors: more even still, so their own relief shows
    new = light * exp2(log2(level * white) + wide + detail - l)
    # Near white the colour is held by its brightest part, and the hottest cores go half way to white.
    roll = lambda v: 1.0 / sqrt(sqrt(1.0 + (v / (top * white)) ** 4.0))
    return mix(new * roll(greatest(new)), new * roll(new), 0.5) * m


def exposures(w, over=(0, 1.5, 3, 4.5, 6)):
    """The focus fold's own text over a made axis: five exposures made from one picture, each heard
    where it shows a place neither black nor burnt."""
    b, m = w.baseline, subject(w)
    v = lambda e: clip(place(w.light * 2.0 ** e, b), 0.0, 1.0)
    def by(e):
        off = (sqrt(norm(v(e))) - 0.45) / 0.18
        return exp(-(off * off)) + 1e-6
    return joined(v, by, list(over), max(3, 8 - w.g.zoom)) * m


def lit(w, **k):
    """For a screen with headroom: the skin as `opened` shows it, and every flash at the brightness
    it had. The lift fades out over the seven stops below white, so the order of light is kept."""
    light, white = high(w.light, 0.0), w.baseline['white'] - w.baseline['black']
    lift = stops(opened(w, top=1000.0, **k)) - stops(light)
    true = ramp(stops(light) - float(np.log2(white)), -7.0, 0.0)
    return light * exp2(high(lift, 0.0) * (1.0 - true)) * subject(w)


def shown(look, **settings):
    """The look, then today's finish."""
    return lambda w: finish(w, look(w), **settings)

def today(w, **settings): return finish(w, w.light, **settings)

"""Today's Develop model written as programs: every line here is an ordinary look anybody could type.
The order of the arithmetic follows strehl-edit, so that the bits can be compared."""
import numpy as np
from look import *

F = np.float32
def srgb_code(v):
    v = clip(v, 0.0, 1.0)
    return where(v <= 0.0031308, v * 12.92, 1.055 * v ** (F(1) / F(2.4)) - 0.055) if len(v.ids) == 1 else Field(v.g, [srgb_code(c).ids[0] for c in v])
def srgb_light(v):
    return where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4) if len(v.ids) == 1 else Field(v.g, [srgb_light(c).ids[0] for c in v])
three = lambda f, v: Field(v.g, [f(c).ids[0] for c in v])

def place(v, b):
    """DisplayBaseline::place: one gain from the colour's norm."""
    n = high(luma(v), 0.0722 * greatest(v))
    s = float(F(1) / (F(b['white']) - F(b['black'])))
    y = (n - b['black']) * s
    soft = 0.5 * (y + sqrt(y * y + float(F(0.004) * F(0.004))))
    gain = low(soft / n, s) * b['exposure_gain']
    return where(n <= 0.0, 0.0, v * gain)

def adjust(rgb, exposure=0, contrast=0, highlights=0, shadows=0, whites=0, blacks=0, temperature=0, tint=0, vibrance=0, saturation=0):
    """Adjustments::apply. The settings may be numbers or fields: a region is a field."""
    g = rgb.g
    k = lambda v: v if isinstance(v, Field) else Field(g, [g.step('c', f32(v))])
    e, c, hi, sh, wh, bl, te, ti, vi, sa = map(k, (exposure, contrast, highlights, shadows, whites, blacks, temperature, tint, vibrance, saturation))
    gain, warm, green = exp2(e), exp2(te * 0.005), exp2(-ti * 0.005)
    v = Field(g, [*(rgb[0] * gain * warm).ids, *(rgb[1] * gain * green).ids, *(rgb[2] * gain / warm).ids])
    y = high(luma(v), 0.0)
    t = y / (y + 0.18)
    def powers(x): s = x * x; return s, s * (s * s)
    (d2, d6), (t2, t6) = powers(1.0 - t), powers(t)
    st = (sh * d2 + hi * t2 + bl * d6 + wh * t6) * 0.02
    mapped = 0.18 * (y / 0.18) ** exp2(c * 0.005) * exp2(st)
    v = where(y > 1e-12, v * (mapped / y), v)
    y = luma(v)
    m, l = high(greatest(v), 0.0), smallest(v)
    chroma = where(m > 1e-8, (m - l) / m, 0.0)
    sat = high(1.0 + sa * 0.01, 0.0) * high(1.0 + vi * 0.01 * clip(1.0 - chroma, 0.0, 1.0), 0.0)
    return y + (v - y) * sat

def shoulder(v, knee):
    m = greatest(v)
    room = float(F(1) - F(knee))
    rolled = knee + room * (1.0 - exp(-(m - knee) / room))
    return where(m <= knee, v, v * (rolled / m))

def knee(v, limit):
    if limit <= 1: return v
    t, p, limit = F(0.8), F(1.2), min(F(limit), F(4))
    scale = (limit - t) / (((F(1) - t) / (limit - t)) ** -p - F(1)) ** (F(1) / p)
    m, l = greatest(v), smallest(v)
    d = (m - l) / m
    ratio = (t + (d - t) / (1.0 + ((d - t) / scale) ** p) ** (F(1) / p)) / d
    return where((m > 0.0) & (d > t), m - (m - v) * ratio, v)

def into_gamut(v):
    m, l = greatest(v), smallest(v)
    y = clip(where(l < 0.0, high(luma(v), 0.0722 * m), luma(v)), 0.0, 1.0)
    t = None
    for c in v:
        a = where((c < 0.0) & (y - c > 1e-6), -c / (y - c), 0.0)
        a = where((c > 1.0) & (c - y > 1e-6), (c - 1.0) / (c - y), a)
        t = a if t is None else high(t, a)
    t = clip(t, 0.0, 1.0)
    return where((l >= 0.0) & (m <= 1.0), v, clip(v + (y - v) * t, 0.0, 1.0))

def show(v, b, limit):
    """display_finish: placed light to the screen's code values."""
    light = v
    if b.get('shoulder'): v = shoulder(v, b['shoulder'])
    x = srgb_code(into_gamut(knee(v, limit)))
    return says(x + (x * x * (3.0 - 2.0 * x) - x) * b['contrast'], light, 'tone')

def finish(w, light, limit=None, **settings):
    """Master light to the screen, as the installed Strehl does it."""
    b = w.baseline
    v = place(light, b)
    if settings: v = adjust(v, **settings)
    return show(v, b, limit if limit is not None else gamut_limit(w))

def gamut_limit(w):
    """The gamut knee's one number, measured once: the 99.9 % distance of visible colour."""
    b = w.baseline
    def far(u):
        v = place(u.light, b)
        m = greatest(v)
        return where(m > 0.0, (m - smallest(v)) / m, 0.0)
    return max(1.0, w.measure('gamut', far, share=0.999, where=lambda u: luma(place(u.light, b)) >= 1 / 512, zoom=0))

def remap(l, g, beta):
    d = l - g
    a = abs(d)
    return where(a <= 1.0, g + d, g + where(d > 0.0, 1.0, -1.0) * (1.0 + beta * (a - 1.0)))

def evened(l, beta, pivot, lo, hi, n):
    """Relief's local Laplacian: a mean over a made axis. The picture is compressed about reference
    levels one stop apart; at each size, detail is read from the copies nearest in stops."""
    here = [l]
    for _ in range(n - 1): here.append(shrink(here[-1]))
    copies = [float(F(lo) + F(j)) for j in range(max(1, int(np.ceil(F(hi) + F(1) - F(lo)))))]
    taken = [sizes(remap(l, ref, beta), n - 1) for ref in copies]
    out = []
    for i in range(n - 1):
        total = 0.0
        for ref, parts in zip(copies, taken):
            total = total + clip(1.0 - abs(here[i] - ref), 0.0, 1.0) * parts[i]
        out.append(total)
    return join(out + [remap(here[-1], pivot, beta)])

def fill_ground(l, m, n):
    """The animal's light carried on into the ground, so that no size sees the ground."""
    g, ws = [l], [m]
    for _ in range(n + 1):
        num, den = shrink(g[-1] * ws[-1]), shrink(ws[-1])
        g.append(where(den > 1e-6, num / high(den, 1e-6), 0.0)); ws.append(den)
    e = g.pop()
    for i in reversed(range(len(g))): e = where(ws[i] > (0.05 if i else 0.0), g[i], grow(e))
    return e

MATTE = 1e-3
def relief(w, light, limit, strength, pin, n, **settings):
    """Relief as `strehl-edit` has it. `pin` holds what it measures: the matte's median level, the
    range of levels, and the exposure that keeps the brightest quarter's light."""
    b = w.baseline
    beta = float(F(1) - F(0.4) * F(strength))
    l = stops(light)
    m = where((norm(light) > 0.0) & (luma(srgb_light(show(place(light, b), b, limit))) > MATTE), 1.0, 0.0)
    ground = fill_ground(l, m, n)
    gain = exp2(evened(ground, beta, pin['pivot'], pin['lo'], pin['hi'], n) - ground)
    now = luma(srgb_light(show(adjust(place(light, b), **settings) if settings else place(light, b), b, limit)))
    t = clip(log2(now / MATTE) / 2.0, 0.0, 1.0)
    r = high(t * t * (3.0 - 2.0 * t), 1.1754943508222875e-38)
    g = gain * pin['exposure']
    return light * where(now <= MATTE, 1.0, where(r >= 1.0, g, g ** r)), ground

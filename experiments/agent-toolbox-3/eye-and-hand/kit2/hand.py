"""hand: a small picture instrument for an agent, over one finished Strehl master. KIT 2 of topic eye-and-hand.

A Pic is a program: every call returns a new Pic, nothing is computed until something is looked at, and then only the
window that is looked at, at the zoom that is looked at. Coordinates and sizes are always in px of the full master.
Read KIT.md for use. Prototype code: numpy, OpenCV; not product code."""
import json
import os
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(4)
LUM = np.array([.2126, .7152, .0722], np.float32)
EPS = 2e-5


# ---------------------------------------------------------------- windows, fields, the evaluator
class Win:
    """A window of the master: x, y, w, h in master px, one sample per k px. Aligned to k."""
    __slots__ = ('x', 'y', 'w', 'h', 'k')

    def __init__(s, x, y, w, h, k):
        s.k = int(k)
        s.x, s.y = int(np.floor(x / k)) * s.k, int(np.floor(y / k)) * s.k
        s.w, s.h = int(np.ceil((x + w - s.x) / k)) * s.k, int(np.ceil((y + h - s.y) / k)) * s.k

    def pad(s, r, k=None):
        k = k or s.k
        r = int(np.ceil(r / k)) * k
        return Win(s.x - r, s.y - r, s.w + 2 * r, s.h + 2 * r, k)

    def key(s):
        return (s.x, s.y, s.w, s.h, s.k)

    @property
    def shape(s):
        return s.h // s.k, s.w // s.k


_cache, _order, CACHE = {}, [], 1.2e9
_size = [0]


class Field:
    """Values at every place: (h, w, 1) or (h, w, 3). Made of other fields; computed on demand, window by window."""
    _n = 0

    def __init__(s, fn, text=''):
        s.fn, s.text = fn, text
        Field._n += 1
        s.id = Field._n

    def at(s, win):
        key = (s.id,) + win.key()
        a = _cache.get(key)
        if a is None:
            a = np.asarray(s.fn(win), np.float32)
            if a.ndim == 2:
                a = a[..., None]
            _cache[key] = a
            _order.append(key)
            _size[0] += a.nbytes
            while _size[0] > CACHE and len(_order) > 1:
                _size[0] -= _cache.pop(_order.pop(0)).nbytes
        return a

    # arithmetic: any numpy point function
    def point(s, fn, *more, text='point'):
        return Field(lambda w: fn(s.at(w), *[m.at(w) for m in more]), text)

    def __add__(s, o): return _two(s, o, np.add)
    def __sub__(s, o): return _two(s, o, np.subtract)
    def __mul__(s, o): return _two(s, o, np.multiply)
    def __truediv__(s, o): return _two(s, o, np.divide)
    def __rsub__(s, o): return _two(s, o, lambda a, b: b - a)
    __radd__, __rmul__ = __add__, __mul__

    # masks: soft fields from 0 to 1
    def __and__(s, o): return _two(s, o, np.minimum)
    def __or__(s, o): return _two(s, o, np.maximum)
    def __invert__(s): return s.point(lambda a: 1 - a)

    def blur(s, sigma):
        return Field(lambda w: _blur(s, sigma, w), 'blur %g' % sigma)

    soften = blur

    def grow(s, px):
        """Grow (px > 0) or shrink (px < 0) a mask."""
        def fn(w):
            k = _coarse(w.k, abs(px) / 3)
            v = _aligned(w, abs(px) + 4 * k, k)
            n = max(1, int(round(abs(px) / k)))
            e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))
            a = (cv2.dilate if px > 0 else cv2.erode)(s.at(v)[..., 0], e)
            return _fit(a, v, w)
        return Field(fn, 'grow %g' % px)


def _two(a, b, f):
    if isinstance(b, Field):
        return Field(lambda w: f(a.at(w), b.at(w)))
    return Field(lambda w: f(a.at(w), np.float32(b)))


def _coarse(k, s):
    """The sampling a feature of size s needs: the same at every zoom, so that all zooms show the same picture."""
    c = 1
    while c * 2 <= max(s / 2, 1) and c < 32:
        c *= 2
    return max(c, k)


def _aligned(w, r, k):
    return Win(w.x, w.y, w.w, w.h, w.k).pad(r, k)


def _fit(a, v, w):
    """Samples of window v (coarser or equal, larger) brought to window w."""
    if a.ndim == 2:
        a = a[..., None]
    if v.k == w.k:
        y, x = (w.y - v.y) // w.k, (w.x - v.x) // w.k
        h, q = w.shape
        return a[y:y + h, x:x + q]
    h, q = w.shape
    X = ((w.x + (np.arange(q, dtype=np.float32) + .5) * w.k) - v.x) / v.k - .5
    Y = ((w.y + (np.arange(h, dtype=np.float32) + .5) * w.k) - v.y) / v.k - .5
    mx, my = np.meshgrid(X, Y)
    o = cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return o[..., None] if o.ndim == 2 else o


def _blur(f, sigma, w):
    if sigma < .3 * w.k:
        return f.at(w)
    k = _coarse(w.k, sigma)
    v = _aligned(w, 3.2 * sigma + 2 * k, k)
    return _fit(cv2.GaussianBlur(f.at(v), (0, 0), sigma / k, borderType=cv2.BORDER_REPLICATE), v, w)


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo if hi != lo else 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- colour
def oklab(rgb):
    M = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566],
                  [.0883024619, .2817188376, .6299787005]], np.float32)
    N = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099],
                  [.0259040371, .4505937099 + .3323, -.8086757660]], np.float32)
    N[2] = [.0259040371, .7827717662, -.8086757660]
    return np.cbrt(rgb @ M.T) @ N.T


def unoklab(lab):
    a = lab @ np.array([[1, .3963377774, .2158037573], [1, -.1055613458, -.0638541728],
                        [1, -.0894841775, -1.2914855480]], np.float32).T
    return (a ** 3) @ np.array([[4.0767416621, -3.3077115913, .2309699292], [-1.2684380046, 2.6097574011, -.3413193965],
                                [-.0041960863, -.7034186147, 1.7076147010]], np.float32).T


def ease(rgb, start=.82, end=1.7):
    """Colours stronger than a screen can show (a channel under 0) eased towards grey of the same largest channel: up to
    `start` of the way from grey to the edge nothing changes, `end` lands on the edge. Keeps texture where a cut would not."""
    n = rgb.max(-1, keepdims=True)
    d = (n - rgb) / np.maximum(n, 1e-9)
    s = (end - start) / (((1 - start) / (end - start)) ** -1.2 - 1) ** (1 / 1.2)
    q = np.maximum(d - start, 0) / s
    e = np.where(d > start, start + s * q / (1 + q ** 1.2) ** (1 / 1.2), d)
    return np.where(n > 0, n - np.minimum(e, 1) * n, 0).astype(np.float32)


def code(lin):
    """Linear 0..1 to sRGB code 0..255."""
    a = np.clip(lin, 0, 1)
    return 255 * np.where(a <= .0031308, 12.92 * a, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)


def display(rgb, t):
    """Scene light to screen light 0..1: exposure, a film curve on one number per pixel, colour carried along."""
    v = rgb * 2. ** t['exposure']
    n = np.maximum(.6 * v.max(-1, keepdims=True) + .4 * np.maximum(v @ LUM, 0)[..., None], 1e-9)
    c, W = t['contrast'], 2. ** t['white']
    # x^c / (x^c + s): mid grey stays mid grey, W stops over 1.0 becomes white
    s = .18 ** c * (1 / .18 - 1) if t['white'] > 8 else None
    if s is None:
        # solve scale so that f(.18) = .18 with f(W) = 1
        q = lambda x, s: x ** c / (x ** c + s)                                  # noqa: E731
        lo, hi = 1e-4, 1e4
        for _ in range(60):
            s = (lo * hi) ** .5
            if q(.18, s) / q(W, s) > .18:
                lo = s
            else:
                hi = s
        o = q(n, s) / q(W, s)
    else:
        o = n ** c / (n ** c + s)
    o = np.minimum(o, 1)
    v = v * (o / n)
    y = np.maximum(v @ LUM, 0)[..., None]
    m = step(o, .75, 1.0) * (1 - t['glint_colour'])                             # brightest light loses colour, as film does
    v = v + (o - v) * m
    # into the screen's gamut: towards grey of the same light, no channel clips by itself
    hi, lo = v.max(-1, keepdims=True), v.min(-1, keepdims=True)
    f = np.ones_like(hi)
    f = np.where(hi > 1, np.minimum(f, (1 - np.minimum(y, 1)) / np.maximum(hi - y, 1e-6)), f)
    f = np.where(lo < 0, np.minimum(f, y / np.maximum(y - lo, 1e-6)), f)
    return np.clip(np.minimum(y, 1) + (v - y) * f, 0, 1)


# ---------------------------------------------------------------- the picture
class Pic:
    def __init__(s, stack, rgb, tone, steps):
        s.stack, s.rgb, s.tone, s.steps = stack, rgb, tone, steps

    def _new(s, rgb, text):
        return Pic(s.stack, rgb, s.tone, s.steps + [text])

    # ---- fields and masks
    @property
    def lum(s):
        """Light of this picture, in stops: 0 is the sensor's white, -10 is a thousandth."""
        return s.rgb.point(lambda a: np.log2(np.maximum(a @ LUM, EPS))[..., None])

    @property
    def shown(s):
        """The picture as it is shown, code 0..255, three channels."""
        t = dict(s.tone)
        g = s.stack.ground
        return Field(lambda w: code(display(s.rgb.at(w), t) * (1 - g.at(w))))

    def with_body(s, mask):
        """The same picture where the animal is what you say it is: p.with_body(p.body | p.shape([...]))."""
        q = Stack()
        q.__dict__.update(s.stack.__dict__)
        q.body, q.ground = mask, ~mask
        return Pic(q, s.rgb, s.tone, s.steps + ['with_body'])

    @property
    def everything(s):
        return Field(lambda w: np.ones(w.shape + (1,), np.float32))

    @property
    def body(s): return s.stack.body

    @property
    def ground(s): return s.stack.ground

    @property
    def depth(s):
        """Focus plane number of the surface; larger is %s."""
        return s.stack.depth

    def light(s, lo, hi, soft=1., size=0):
        """Mask: light between lo and hi stops. size > 0 reads the light smoothed over that many px."""
        f = s.lum.blur(size) if size else s.lum
        return f.point(lambda a: step(a, lo - soft / 2, lo + soft / 2) * (1 - step(a, hi - soft / 2, hi + soft / 2)))

    def planes(s, lo, hi, soft=6):
        """Mask: surface focused between planes lo and hi."""
        return s.depth.point(lambda a: step(a, lo - soft, lo) * (1 - step(a, hi, hi + soft))) & s.body

    def hue(s, deg, width=40, chroma=.03, size=4):
        """Mask: colour. 30 red, 70 orange, 110 yellow, 145 green, 195 cyan, 260 blue, 320 purple."""
        def fn(a):
            b = oklab(np.maximum(a, 0) / np.maximum(a.max(-1, keepdims=True), 1e-6) * .5)
            c = np.hypot(b[..., 1], b[..., 2])
            d = np.abs((np.degrees(np.arctan2(b[..., 2], b[..., 1])) - deg + 180) % 360 - 180)
            return ((1 - step(d, width * .6, width * 1.2)) * step(c, chroma * .6, chroma * 1.4))[..., None]
        return s.rgb.blur(size).point(fn) & s.body

    def glints(s, size=12, over=1.2):
        """Mask: places brighter than their surroundings (some 4 x size px round them) by over stops."""
        return (s.lum - s.lum.blur(4 * size)).point(lambda a: step(a, over * .7, over * 1.3)) & s.body

    def shape(s, points, soft=20):
        """Mask: inside a closed line of (x, y) points."""
        P = np.array(points, np.float32)

        def fn(w):
            o = np.zeros(w.shape, np.uint8)
            cv2.fillPoly(o, [np.round(((P - [w.x, w.y]) / w.k) * 16).astype(np.int32)], 255, shift=4)
            return o.astype(np.float32) / 255
        return Field(fn, 'shape').blur(soft)

    def ellipse(s, x, y, rx, ry=None, soft=.3):
        ry = ry or rx

        def fn(w):
            Y, X = np.mgrid[:w.shape[0], :w.shape[1]].astype(np.float32) * w.k
            d = np.hypot((X + w.x - x) / rx, (Y + w.y - y) / ry)
            return 1 - step(d, 1 - soft, 1)
        return Field(fn, 'ellipse')

    def facing(s, from_deg, height=45, size=60):
        """Field -1..1: how squarely the surface (from the depth map, smoothed over size px) faces a lamp.
        from_deg: 0 the lamp is at the right, 90 at the top, 180 left; height: degrees above the table."""
        a, e = np.radians(from_deg), np.radians(height)
        L = np.array([np.cos(a) * np.cos(e), -np.sin(a) * np.cos(e), np.sin(e)], np.float32)
        z = s.depth.blur(size) * (s.stack.px_per_plane * s.stack.near)

        def fn(w):
            v = w.pad(w.k)
            q = z.at(v)[..., 0]
            gx = (q[1:-1, 2:] - q[1:-1, :-2]) / (2 * w.k)
            gy = (q[2:, 1:-1] - q[:-2, 1:-1]) / (2 * w.k)
            return (L[2] - gx * L[0] - gy * L[1]) / np.sqrt(1 + gx * gx + gy * gy)
        return Field(fn, 'facing')

    # ---- changes: each returns a new picture
    def mix(s, other, mask=None, text='mix'):
        """This picture where mask is 0, the other (a Pic or a 3-channel Field) where it is 1."""
        o = other.rgb if isinstance(other, Pic) else other
        if mask is None:
            return s._new(o, text)
        return s._new(Field(lambda w: (lambda a, m: a + (o.at(w) - a) * m)(s.rgb.at(w), mask.at(w))), text)

    def expose(s, stops, mask=None):
        """More or less light. stops may be a number or a Field."""
        g = stops if isinstance(stops, Field) else None
        if mask is None:
            r = s.rgb.point(lambda a, *m: a * 2. ** (m[0] if m else stops), *([g] if g else []))
        else:
            r = s.rgb.point(lambda a, m, *q: a * 2. ** (m * (q[0] if q else stops)), mask, *([g] if g else []))
        return s._new(r, 'expose %s' % ('field' if g else stops))

    def detail(s, size, gain, mask=None, limit=1.5):
        """Contrast of structure of about size px: gain 1 leaves it, 2 doubles it, 0 removes it. The ground's black does
        not pull on the edge of the animal. limit: no place moves by more than that many stops."""
        L, b = s.lum, s.stack.body

        def fn(w):
            def bl(sig):
                n = (L * b).blur(sig).at(w)
                return n / np.maximum(b.blur(sig).at(w), 1e-3)
            band = bl(size / 4.) - bl(size) if size / 4. > .3 * w.k else L.at(w) - bl(size)
            d = (gain - 1) * band
            d = limit * np.tanh(d / limit) * b.at(w)
            if mask is not None:
                d = d * mask.at(w)
            return s.rgb.at(w) * 2. ** d
        return s._new(Field(fn), 'detail %g x%g' % (size, gain))

    def colour(s, sat=1., turn=0., mask=None):
        """sat scales colourfulness, turn moves the hue by degrees; the light stays."""
        c, q = np.cos(np.radians(turn)) * sat, np.sin(np.radians(turn)) * sat

        def fn(a, *m):
            y = np.maximum(a @ LUM, 1e-9)[..., None]
            b = oklab(a)
            u, v = b[..., 1].copy(), b[..., 2].copy()
            b[..., 1], b[..., 2] = u * c - v * q, u * q + v * c
            o = unoklab(b)
            o = o * (y / np.maximum((o @ LUM)[..., None], 1e-9)).clip(.2, 5)
            return a + (o - a) * m[0] if m else o
        return s._new(s.rgb.point(fn, *([mask] if mask else [])), 'colour x%g turn %g' % (sat, turn))

    def lamp(s, from_deg, height=45, stops=1., mask=None, size=60):
        """Dodge and burn along the form: up to +stops where the surface faces the lamp, down to -stops where it turns
        away. Multiplies the captured light; it adds none."""
        f = s.facing(from_deg, height, size)
        m = s.stack.body if mask is None else mask & s.stack.body
        return s._new(s.rgb.point(lambda a, q, w: a * 2. ** (stops * np.clip(1.6 * q - .6, -1, 1) * w), f, m),
                      'lamp %g/%g %+g' % (from_deg, height, stops))

    def glow(s, size, amount, over=0., mask=None):
        """Light spilling softly from what is brighter than over stops, as in a lens. Adds light."""
        t = 2. ** over
        h = s.rgb.point(lambda a: a * np.clip(a.max(-1, keepdims=True) / t - 1, 0, 1))
        if mask is not None:
            h = h * mask
        b = h.blur(size)
        g = s.stack.body.blur(size / 2)
        return s._new(s.rgb.point(lambda a, q, m: a + amount * q * m, b, g), 'glow %g' % size)

    def calm(s, amount=1., size=3, mask=None):
        """Quietens fine noise: structure under size px that is no larger than the noise is smoothed away."""
        b, n0 = s.rgb.blur(size), s.stack.noise

        def fn(a, q, *m):
            sig = np.sqrt(n0[0] + n0[1] * np.maximum(q, 0))
            d = a - q
            keep = d * d / (d * d + (amount * 2 * sig) ** 2 + 1e-14)
            o = q + d * keep
            return a + (o - a) * m[0] if m else o
        return s._new(s.rgb.point(fn, b, *([mask] if mask else [])), 'calm %g' % amount)

    def heal(s, x, y, r, source=None):
        """Cover a crumb: a disc of radius r at (x, y) is filled from the disc at source (x2, y2), matched in light at
        its rim. Without source the best of 16 neighbours is taken."""
        if source is None:
            best = None
            w0 = Win(x - 5 * r, y - 5 * r, 10 * r, 10 * r, max(1, 2 ** int(np.log2(max(r / 16, 1)))))
            a = np.log2(np.maximum(s.rgb.at(w0), EPS))
            H, W = w0.shape
            Y, X = np.mgrid[:H, :W] * w0.k + np.array([w0.y, w0.x])[:, None, None]
            for i in range(16):
                sx, sy = x + 2.6 * r * np.cos(i * np.pi / 8), y + 2.6 * r * np.sin(i * np.pi / 8)
                R = lambda cx, cy: a[(np.hypot(X - cx, Y - cy) < 1.4 * r) & (np.hypot(X - cx, Y - cy) > r)]  # noqa: E731
                D = a[np.hypot(X - sx, Y - sy) < 1.2 * r]
                c = np.abs(R(x, y).mean(0) - R(sx, sy).mean(0)).sum() + abs(D.std() - R(x, y).std())
                if best is None or c < best[0]:
                    best = c, sx, sy
            source = best[1:]
        dx, dy = int(round(source[0] - x)), int(round(source[1] - y))

        def fn(w):
            a = s.rgb.at(w)
            if x + 2 * r < w.x or x - 2 * r > w.x + w.w or y + 2 * r < w.y or y - 2 * r > w.y + w.h:
                return a
            v = Win(x - 2 * r, y - 2 * r, 4 * r, 4 * r, w.k)
            u = Win(v.x + dx, v.y + dy, v.w, v.h, w.k)
            A, B = s.rgb.at(v), s.rgb.at(u)[:v.shape[0], :v.shape[1]]
            Y, X = np.mgrid[:v.shape[0], :v.shape[1]] * w.k
            d = np.hypot(X + v.x - x, Y + v.y - y)[..., None]
            ring = (d > r) & (d < 1.5 * r)
            g = np.where(ring, A, 0).sum((0, 1)) / np.maximum(np.where(ring, B, 0).sum((0, 1)), 1e-6)
            C = A + (B * g.clip(.3, 3) - A) * (1 - step(d, .8 * r, 1.2 * r))
            o = a.copy()
            y0, x0 = (v.y - w.y) // w.k, (v.x - w.x) // w.k
            ya, xa, yb, xb = max(y0, 0), max(x0, 0), min(y0 + v.shape[0], w.shape[0]), min(x0 + v.shape[1], w.shape[1])
            if yb > ya and xb > xa:
                o[ya:yb, xa:xb] = C[ya - y0:yb - y0, xa - x0:xb - x0]
            return o
        return s._new(Field(fn), 'heal %d,%d r%d' % (x, y, r))

    def own(s, fn, reach=0, mask=None):
        """Your own operation: fn(rgb, k) gets linear light (h, w, 3) and k, the master px per sample; it gives the same
        shape back. reach: how far, in px, it looks."""
        def go(w):
            v = w.pad(reach)
            a = s.rgb.at(v)
            return _fit(fn(a.copy(), w.k).astype(np.float32), v, w)
        return s.mix(Field(go), mask, 'own ' + getattr(fn, '__name__', 'fn'))

    def develop(s, **kw):
        """How scene light meets the screen: exposure (stops), contrast (1 is soft, 1.6 strong), white (stops over sensor
        white that become screen white), glint_colour (0 the brightest light goes white, 1 it keeps its colour)."""
        bad = set(kw) - set(s.tone)
        if bad:
            raise TypeError('develop takes %s' % ', '.join(s.tone))
        return Pic(s.stack, s.rgb, {**s.tone, **kw}, s.steps + ['develop %s' % kw])

    # ---- the eye
    def _box(s, at, zoom, size):
        W, H = s.stack.size
        if at is None:
            return 0, 0, W, H
        if len(at) == 4:
            return at
        w, h = size[0] / zoom, size[1] / zoom
        return at[0] - w / 2, at[1] - h / 2, w, h

    def _view(s, at, zoom, size, f=None):
        x, y, w, h = s._box(at, zoom or 1, size)
        if zoom is None:
            zoom = min(size[0] / w, size[1] / h)
        k = 1
        while k * 2 <= 1 / zoom * 1.25 and k < 32:
            k *= 2
        win = Win(x, y, w, h, k)
        a = (f or s.shown).at(win)
        a = np.repeat(a, 3, -1) if a.shape[-1] == 1 else a
        z = zoom * k
        o = (max(1, int(round(win.w * zoom))), max(1, int(round(win.h * zoom))))
        a = cv2.resize(a, o, interpolation=cv2.INTER_NEAREST if z >= 1 else cv2.INTER_AREA)
        return Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8)), win, zoom

    def look(s, out, at=None, zoom=None, size=(1400, 1000), field=None, ruler=True):
        """Writes a PNG. at: None the whole picture, (x, y) a centre, (x, y, w, h) a box. zoom: 1 is native, 4 shows each
        px as 4 x 4. field: show a mask or Field in place of the picture (its own range is printed)."""
        t = time.perf_counter()
        f = None
        if field is not None:
            q = field

            def fn(w):
                a = q.at(w)
                lo, hi = (0, 1) if a.min() >= 0 and a.max() <= 1.001 else np.percentile(a, [1, 99])
                print('field shown from %.3g (black) to %.3g (white)' % (lo, hi))
                return np.clip((a - lo) / max(hi - lo, 1e-9), 0, 1) * 255
            f = Field(fn)
        im, win, z = s._view(at, zoom, size, f)
        if ruler:
            im = _ruler(im, win, z)
        im.save(out)
        print('%s  x %d..%d y %d..%d zoom %.3g  %.2f s' % (out, win.x, win.x + win.w, win.y, win.y + win.h, z, time.perf_counter() - t))
        return out

    def ask(s, at=None, mask=None):
        """Numbers about a place, a box or a mask, as the picture is shown now."""
        x, y, w, h = s._box(at, 1, (200, 200))
        k = 1
        while (w / k) * (h / k) > 1.6e6 and k < 32:
            k *= 2
        win = Win(x, y, w, h, k)
        m = (mask if mask is not None else (s.body if at is None else s.everything)).at(win)[..., 0]
        if m.sum() < 4:
            return {'share_of_view': 0.0}
        i = m > .5
        c, L, a = s.shown.at(win), s.lum.at(win)[..., 0], s.rgb.at(win)
        g = (c @ LUM)
        pc = lambda v, q: [round(float(z), 2) for z in np.percentile(v[i], q)]                         # noqa: E731
        lab = oklab(np.maximum(a[i], 0).mean(0)[None])[0]
        D = s.depth.at(win)[..., 0]
        r = {'share_of_view': round(float(m.mean()), 4), 'measured_at_px': k,
             'code_10_50_90_99.9': pc(g, [10, 50, 90, 99.9]), 'stops_10_50_90_99.9': pc(L, [10, 50, 90, 99.9]),
             'brightest_stops': round(float(L[i].max()), 2),
             'exact_black': round(float((c[i].max(-1) == 0).mean()), 4), 'at_white': round(float((c[i].min(-1) > 252).mean()), 5),
             'mean_hue_deg': round(float(np.degrees(np.arctan2(lab[2], lab[1])) % 360), 1),
             'mean_chroma': round(float(np.hypot(lab[1], lab[2]) / max(lab[0], 1e-6)), 3),
             'planes_5_50_95': pc(D, [5, 50, 95])}
        r['contrast_by_size_stops'] = {}
        for z in (4, 16, 64, 256):
            if z / 4 >= k * .5:
                b = (s.lum.blur(z / 4) - s.lum.blur(z)).at(win)[..., 0]
                r['contrast_by_size_stops'][z] = round(float(np.sqrt((b[i] ** 2).mean())), 3)
        return r

    def places(s, mask, n=20, k=4, smallest=0):
        """The separate pieces of a mask, largest first: [{x, y, size, light}]."""
        win = Win(0, 0, *s.stack.size, k)
        m = (mask.at(win)[..., 0] > .5).astype(np.uint8)
        c, lab, st, ce = cv2.connectedComponentsWithStats(m)
        L = s.lum.at(win)[..., 0]
        o = []
        for i in np.argsort(-st[1:, 4])[:n] + 1:
            if st[i, 4] * k * k < smallest:
                break
            x, y, w, h, A = st[i]
            q = lab[y:y + h, x:x + w] == i
            o.append({'x': int(ce[i, 0] * k), 'y': int(ce[i, 1] * k), 'size': int(np.sqrt(A) * k),
                      'light': round(float(L[y:y + h, x:x + w][q].mean()), 2)})
        print('%d pieces' % (c - 1))
        return o

    def changed(s, other, out=None, n=8, k=8, block=256):
        """Where this picture differs most from another one, in codes; with out, a sheet of those places, other | this."""
        win = Win(0, 0, *s.stack.size, k)
        d = np.abs(s.shown.at(win) - other.shown.at(win)).max(-1)
        q = block // k
        h, w = d.shape[0] // q, d.shape[1] // q
        t = d[:h * q, :w * q].reshape(h, q, w, q).mean((1, 3))
        i = np.argsort(-t.ravel())[:n]
        r = [(int((j % w + .5) * block), int((j // w + .5) * block), round(float(t.ravel()[j]), 1)) for j in i]
        print('mean change %.2f codes; share over 3 codes %.3f' % (d.mean(), (d > 3).mean()))
        if out:
            sheet([('other', other), ('this', s)], out, [p[:2] for p in r[:4]], zoom=1, size=(420, 320))
        return r

    def plate(s, out, long_side=2400, turn=0., box=None, margin=0.):
        """Writes the finished picture, sRGB PNG. turn: degrees clockwise. box: (x, y, w, h) of the master to keep;
        margin: extra ground round it, a share of the long side."""
        x, y, w, h = box or (0, 0) + s.stack.size
        cx, cy = x + w / 2, y + h / 2
        c, q = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        W, H = abs(w * c) + abs(h * q), abs(w * q) + abs(h * c)
        m = margin * max(W, H)
        W, H = W + 2 * m, H + 2 * m
        z = min(long_side / max(W, H), 1.)
        ow, oh = int(round(W * z)), int(round(H * z))
        k = 1
        while k * 2 <= 1 / z * 1.01 and k < 32:
            k *= 2
        O = np.zeros((oh, ow, 3), np.uint8)
        T = 512
        for ty in range(0, oh, T):
            for tx in range(0, ow, T):
                Y, X = np.mgrid[ty:min(ty + T, oh), tx:min(tx + T, ow)].astype(np.float32)
                u, v = (X + .5) / z - W / 2, (Y + .5) / z - H / 2
                mx, my = (cx + u * c + v * q).astype(np.float32), (cy - u * q + v * c).astype(np.float32)
                x0, x1, y0, y1 = mx.min(), mx.max(), my.min(), my.max()
                if x1 < 0 or y1 < 0 or x0 > s.stack.size[0] or y0 > s.stack.size[1]:
                    continue
                win = Win(x0, y0, x1 - x0, y1 - y0, k).pad(8 * k)
                a = s.shown.at(win)
                if a.max() == 0:
                    continue
                if z * k < .99:
                    a = cv2.GaussianBlur(a, (0, 0), .35 / (z * k))
                p = cv2.remap(a, np.float32((mx - win.x) / k - .5), np.float32((my - win.y) / k - .5), cv2.INTER_CUBIC)
                out_of = (mx < 0) | (my < 0) | (mx >= s.stack.size[0]) | (my >= s.stack.size[1])
                p[out_of] = 0
                O[ty:ty + T, tx:tx + T] = np.clip(p + .5, 0, 255)
        Image.fromarray(O).save(out)
        print('%s %d x %d' % (out, ow, oh))
        return out


def _font(n):
    try:
        return ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', n)
    except OSError:
        return ImageFont.load_default()


def _ruler(im, win, z):
    P = Image.new('RGB', (im.width + 44, im.height + 18), (40, 40, 40))
    P.paste(im, (44, 18))
    d, f = ImageDraw.Draw(P), _font(12)
    s = next(q for q in (5, 10, 20, 50, 100, 200, 500, 1000, 2000) if q * z >= 70 or q == 2000)
    for v in range(int(np.ceil(win.x / s)) * s, win.x + win.w, s):
        X = 44 + (v - win.x) * z
        d.line((X, 12, X, 18), (255, 255, 255))
        d.text((X + 2, 1), str(v), (255, 255, 255), f)
    for v in range(int(np.ceil(win.y / s)) * s, win.y + win.h, s):
        Y = 18 + (v - win.y) * z
        d.line((38, Y, 44, Y), (255, 255, 255))
        d.text((1, Y - 6), str(v), (255, 255, 255), f)
    return P


def sheet(pics, out, at=(None,), zoom=None, size=(460, 340)):
    """Variants side by side: pics [(name, Pic), ...] are the columns, at a list of places the rows."""
    t = time.perf_counter()
    rows = [[p._view(q, zoom if q is not None else None, size)[0] for _, p in pics] for q in at]
    cw, ch = max(i.width for r in rows for i in r), [max(i.height for i in r) for r in rows]
    S = Image.new('RGB', ((cw + 6) * len(pics), sum(ch) + 20 + 6 * len(rows)), (40, 40, 40))
    d, y = ImageDraw.Draw(S), 20
    for j, (n, _) in enumerate(pics):
        d.text((j * (cw + 6) + 3, 3), n, (255, 255, 255), _font(13))
    for r, h in zip(rows, ch):
        for j, i in enumerate(r):
            S.paste(i, (j * (cw + 6), y))
        y += h + 6
    S.save(out)
    print('%s %d x %d  %.2f s' % (out, S.width, S.height, time.perf_counter() - t))
    return out


def aim(make, handles, goals, holds=(), k=16, rounds=60):
    """Find handles that make goals true. make(**handles) gives a Pic. handles {name: (low, start, high)}.
    goals and holds: (mask, what, value) with what one of 'code50' (or any percentile, 'code90'), 'chroma', 'hue',
    'black' (share at exact black), 'white'. A hold counts ten times a goal. Prints what was reached."""
    from scipy.optimize import minimize
    names = list(handles)
    lo, x0, hi = (np.array([handles[n][i] for n in names], float) for i in range(3))
    masks = {}

    def read(p):
        win = Win(0, 0, *p.stack.size, k)
        c, a, o = p.shown.at(win), p.rgb.at(win), []
        for m, what, _ in list(goals) + list(holds):
            i = masks.setdefault(id(m), m.at(win)[..., 0] > .5)
            if what.startswith('code'):
                o.append(float(np.percentile((c @ LUM)[i], float(what[4:]))))
            elif what in ('chroma', 'hue'):
                b = oklab(np.maximum(a[i], 0).mean(0)[None])[0]
                o.append(float(np.hypot(b[1], b[2]) / b[0]) * 100 if what == 'chroma' else float(np.degrees(np.arctan2(b[2], b[1])) % 360))
            else:
                o.append(100 * float((c[i].max(-1) == 0).mean() if what == 'black' else (c[i].min(-1) > 252).mean()))
        return np.array(o)
    want = np.array([v for _, _, v in list(goals) + list(holds)], float)
    wt = np.array([1.] * len(goals) + [10.] * len(holds))

    def cost(u):
        v = lo + (hi - lo) * np.clip(u, 0, 1)
        return float((wt * ((read(make(**dict(zip(names, v)))) - want) / 10) ** 2).sum() + ((u - np.clip(u, 0, 1)) ** 2).sum() * 1e3
                     + 1e-3 * ((v - x0) / (hi - lo)) @ ((v - x0) / (hi - lo)))
    r = minimize(cost, (x0 - lo) / (hi - lo), method='Nelder-Mead', options=dict(maxfev=rounds * len(names), xatol=.004, fatol=1e-4))
    v = dict(zip(names, (float(z) for z in lo + (hi - lo) * np.clip(r.x, 0, 1))))
    got = read(make(**v))
    for (m, what, w), g in zip(list(goals) + list(holds), got):
        print('  %-7s wanted %7.2f  reached %7.2f' % (what, w, g))
    for n, z in v.items():
        if min(z - handles[n][0], handles[n][2] - z) < .01 * (handles[n][2] - handles[n][0]):
            print('  %s stands at its limit %.3g' % (n, z))
    return v


# ---------------------------------------------------------------- opening
class Stack:
    pass


def open_stack(folder, turn=0, eased=True):
    """The folder that prepare.py made. Returns the untouched picture. turn: 0, 90, 180 or 270 degrees clockwise; every
    coordinate is then of the turned picture. eased=False leaves the colours no screen can show as they are."""
    r = {0: 0, 90: 3, 180: 2, 270: 1}[turn % 360]
    s = Stack()
    j = json.load(open(os.path.join(folder, 'info.json')))
    s.size, s.near, s.px_per_plane, s.noise = tuple(j['size'][::-1] if r % 2 else j['size']), j['near'], j['px_per_plane'], j['noise']
    L = {k: np.rot90(np.load(os.path.join(folder, 'rgb%d.npy' % k), mmap_mode='r'), r) for k in (1, 2, 4, 8, 16, 32)}
    M = {n: np.rot90(np.load(os.path.join(folder, n + '.npy'), mmap_mode='r'), r) for n in ('depth', 'body')}

    def level(w):
        a = L[w.k]
        y = np.clip(np.arange(w.y // w.k, (w.y + w.h) // w.k), 0, a.shape[0] - 1)
        x = np.clip(np.arange(w.x // w.k, (w.x + w.w) // w.k), 0, a.shape[1] - 1)
        a = np.asarray(a[y[0]:y[-1] + 1, x[0]:x[-1] + 1])[np.ix_(y - y[0], x - x[0])]
        return ease(a) if eased else a

    def small(n, k0):
        def fn(w):
            a = M[n]
            k = max(k0, w.k)
            v = _aligned(w, 2 * k, k)
            q = k // k0
            y = np.clip(np.arange(v.y // k0, (v.y + v.h) // k0), 0, a.shape[0] - 1)
            x = np.clip(np.arange(v.x // k0, (v.x + v.w) // k0), 0, a.shape[1] - 1)
            b = np.asarray(a[y[0]:y[-1] + 1, x[0]:x[-1] + 1])[np.ix_(y - y[0], x - x[0])].astype(np.float32)
            if q > 1:
                b = b.reshape(b.shape[0] // q, q, b.shape[1] // q, q).mean((1, 3))
            return _fit(b, v, w)
        return Field(fn, n)
    s.rgb = Field(level, 'master')
    s.depth, s.body = small('depth', 4), small('body', 4)
    s.ground = ~s.body
    s.about = j.get('about', '')
    print('%d x %d px, planes %s. %s' % (*s.size, j.get('planes', '?'), s.about))
    return Pic(s, s.rgb, dict(j['tone']), ['master'])

"""points: small lights, each colour by itself: which fell from one light to another, and whether the planes of a window show them as sharp things.

A speck of three pixels is no cell of `drawing`, and a green speck beside a red band is not the brightest colour there. So each colour is asked alone,
and a light is measured at its own size: the mean within 1.3 px less the mean of the ring from 2.8 to 5.6 px. A top of that is also what a piece of a
ring round a blurred glint gives. The planes tell the two apart: a thing stands in some planes in the very shape that the picture gave it, and where the
other picture shows no brighter one in its place. A piece of a ring does not: there the glint itself, small and bright, took its place."""
import collections

import cv2
import numpy as np

from .drawing import FALLS, FAR, FLOOR, _blur

NEAR, RING = 1.3, (2.8, 5.6)    # pixels: the light, and the ring that it stands over
FELL = .8                       # a light fell where it keeps less than this of its height
DIMMED = .9                     # and a mend may not dim what is sharp to less than this
LEAST = .5                      # steps of the root of the light, in sensor steps: a lower top of a merge is not asked
OVER = 5.                       # spreads of its own noise that a light stands over in the planes where it is sharp
ROUND = .3                      # the weaker of its two curvatures over the stronger: a piece of a line has next to none
LIKE, SOME = .9, .6             # how alike the picture and the plane are round it: a thing itself; and something of the kind
HALF = 12                       # pixels to each side that are read of every plane
COLOURS = 'red', 'green', 'blue'

Light = collections.namedtuple('Light', 'x y colour before after plane shot sure long', defaults=(0,))
Light.__doc__ = """A small light that fell: its place in the full-size upright picture, its colour, how high it stood over what is round it and how high it
stands now, the plane where it is sharpest, how high it stands there, None and None where no plane shows it, and `sure`, whether the planes show it as a thing of its
own; else it may be a piece of a ring round a blurred glint, or grain. `long`: of a line how many px it has, 0 for a point. The three heights are in one unit: steps of 255 of a finished picture, else of the root of the light."""


def _kernel():
    i, j = np.mgrid[-6:7, -6:7]
    r = np.hypot(i, j)
    near, ring = r < NEAR, (r > RING[0]) & (r < RING[1])
    return (near / near.sum() - ring / ring.sum()).astype(np.float32)


KERNEL = _kernel()
SPREAD = float(np.sqrt((KERNEL ** 2).sum()))            # what noise of 1 a pixel leaves in it


def height(a):
    """Of each pixel and colour: the light within 1.3 px of it over the ring round it."""
    return cv2.filter2D(np.ascontiguousarray(a, np.float32), cv2.CV_32F, KERNEL, borderType=cv2.BORDER_REPLICATE)


def most(a, size=3):
    return cv2.dilate(a, np.ones((size, size), np.uint8))


def root(light):
    """The root of light in sensor steps: there the noise is alike in bright and dark."""
    return np.sqrt(np.maximum(light, 0) + FLOOR)


def tops(a, least):
    return (a >= most(a)) & (a > least)


def fell(before, after, on, least, share=FELL):
    """[(row, column, colour)] of the tops of `before` that `after` holds less than `share` of, the largest loss first. `on`: which pixels are asked."""
    a, b = height(before), most(height(after))
    top = tops(a, least) & (b < share * a) & on[..., None]
    at = np.argwhere(top)
    lost = (a - b)[top]
    return at[np.argsort(-lost, kind='stable')], a, b


def _band(p):
    v = (_blur(p, .6) - _blur(p, 3.))[HALF - 4:HALF + 5, HALF - 4:HALF + 5]
    return v - v.mean()


def _round(p):
    """The weaker curvature over the stronger at the middle: 1 for a round top, about 0 on a line, under 0 on a saddle."""
    g, c = _blur(p, 1.), HALF
    a, d = g[c, c + 1] + g[c, c - 1] - 2 * g[c, c], g[c + 1, c] + g[c - 1, c] - 2 * g[c, c]
    e = (g[c + 1, c + 1] + g[c - 1, c - 1] - g[c + 1, c - 1] - g[c - 1, c + 1]) / 4
    m, r = (a + d) / 2, float(np.hypot((a - d) / 2, e))
    return float((m + r) / min(m - r, -1e-6))


def patch(a, i, j, half=HALF):
    """The square about a pixel, `half` to each side; past the edge the edge goes on."""
    rows, cols = (np.clip(np.arange(c - half, c + half + 1), 0, n - 1) for c, n in zip((i, j), a.shape))
    return a[np.ix_(rows, cols)]


def stands(patches, noise, picture, line=False):
    """What the planes say of one light. `patches`: [plane, 25, 25], the root of their light in its colour; `noise`: the spread of a pixel of each; `picture`:
    the same square of the picture that had it; `line`: it is a piece of a line, and need not be round.
    Gives (plane counted from 0, height there, whether it is there as itself), or None where no plane has it."""
    n = len(patches)
    three = np.stack([patches[max(k - 1, 0):k + 2].mean(0) for k in range(n)])                 # with its neighbours: a thing is sharp in more than one
    high = np.zeros((n, 2))
    own, like = _band(picture), np.zeros(n)
    c = np.s_[HALF - 1:HALF + 2, HALF - 1:HALF + 2]
    for k, p in enumerate(three):
        h, b = height(p), _band(p)
        high[k] = h[c].max(), h[HALF - 3:HALF + 4, HALF - 3:HALF + 4].max()
        like[k] = float((own * b).sum()) / np.sqrt(float((own * own).sum()) * float((b * b).sum()) + 1e-9)
    count = np.array([min(k + 2, n) - max(k - 1, 0) for k in range(n)])
    good = ((high[:, 0] >= high[:, 1] - 1e-6) | line) & (like > SOME) & (high[:, 0] > OVER * noise * SPREAD / np.sqrt(count))
    good &= np.array([bool(g) and (line or _round(p) > ROUND) for g, p in zip(good, three)])
    if not good.any():
        return None
    there = np.where(good, high[:, 0], 0)
    k = int(there.argmax())
    away = max(there[k - FAR] if k >= FAR else 0, there[k + FAR] if k + FAR < n else 0)
    return k, float(high[k, 0]), bool(like[k] >= LIKE and away < FALLS * high[k, 0])


def asked(w, at, picture, lines=None):
    """What `stands` says of each light [(row, column, colour)] over the place of a window. Every plane is read once. `picture`: what had the lights: the root of
    light over the place, or a function that gives the square about (row, column, colour). `lines`: which of them are pieces of lines."""
    n = len(w.numbers)
    held, noise = np.zeros((len(at), n, 2 * HALF + 1, 2 * HALF + 1), np.float32), np.zeros((len(at), n))
    for k in range(n if len(at) else 0):
        light, spread = w._both(k)
        for q, (i, j, c) in enumerate(at):
            v = patch(light[..., c], i, j)
            held[q, k] = root(v)
            noise[q, k] = np.sqrt(max(float(spread[i, j]), 0) / (4 * (max(float(v[HALF, HALF]), 0) + FLOOR)))
    square = picture if callable(picture) else lambda i, j, c: patch(picture[..., c], i, j)
    return [stands(held[q], noise[q], square(i, j, c), bool(lines and lines[q])) for q, (i, j, c) in enumerate(at)]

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
WIDE = 6                        # and to each side over which two pictures are held against a plane
WITNESS = .1                    # of the drawing that the sharpest plane has there: under it a plane says nothing of a light
SPECK = 7                       # pixels: so many at most stand over half the height of a small light; its mean says little of it, and its brightest px is asked
BROAD = 9                       # and a mend gives back a speck up to three px across by the same height
TIPS = 2.                       # and that px stands so many times `least` over the ring at the least
FAINT = .25                     # of its height: where no plane has so much, no shot shows it
SHOWS = .6                      # so alike what lies round a light in a plane must be with the picture that has it, and half as high the light: then that plane shows it, and it is not false
HAS = .5                        # of the height of the light in the merge: from so much on a plane has it
KEEPS = .8                      # of the steps of a finished picture: a light whose own level keeps less is darker
ROOT_KEEPS = .87                # and of the root of light: what four fifths of a step are there from 60 to 120 steps, on the finishes of two beetles. Brighter it is .78, darker .93
GONE = .5                       # a speck is all but gone where it keeps less than this of its height
AGREE = 4                       # planes: the mean and the px speak of one thing where the planes that they name lie so near
NEARLY = .5                     # and from so much on it may be held against the whole of what lies round one: a smear in a merge is alike with planes that are out of focus there
COLOURS = 'red', 'green', 'blue'

Light = collections.namedtuple('Light', 'x y colour before after plane shot sure long says small', defaults=(0, '', False))
Light.__doc__ = """A small light that fell or was added: its place in the full-size upright picture, its colour, how high it stood over what is round it and how high it
stands now, the plane where it is sharpest, how high it stands there, None and None where no plane shows it, and `sure`, whether the planes show it as a thing of its
own; else it may be a piece of a ring round a blurred glint, or grain. `long`: of a line how many px it has, 0 for a point. `says`: which side the planes are on, where `fallen` asked.
`small`: the light, of no more than 7 px, was found by its brightest px alone, and the three heights are of that px, not of the mean within 1.3 px.
The three heights are in one unit: steps of 255 of a finished picture, else of the root of the light."""


def _kernel():
    i, j = np.mgrid[-6:7, -6:7]
    r = np.hypot(i, j)
    near, ring = r < NEAR, (r > RING[0]) & (r < RING[1])
    return (near / near.sum() - ring / ring.sum()).astype(np.float32)


KERNEL = _kernel()
ROUND_IT = np.hypot(*np.mgrid[-6:7, -6:7]) > RING[0]
ROUND_IT &= np.hypot(*np.mgrid[-6:7, -6:7]) < RING[1]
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


def tip(p, c=None):
    """How high the brightest px within 1 px of the middle of a square, or of a pile of them [i, j, light], stands over the middle one of the ring round it."""
    c = p.shape[0] // 2 if c is None else c
    return p[c - 1:c + 2, c - 1:c + 2].max((0, 1)) - np.median(p[c - 6:c + 7, c - 6:c + 7][ROUND_IT], 0)


def level(p):
    """How bright the light in the middle of a square, or of a pile of them, is by itself, whatever lies round it: the brightest mean of 3 x 3 px within 1 px of the middle."""
    c = p.shape[0] // 2
    v = np.ascontiguousarray(p[c - 2:c + 3, c - 2:c + 3], np.float32)
    return sum(v[1 + i:4 + i, 1 + j:4 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)).max((0, 1)) / 9


def darker(old, new, shot, share=KEEPS):
    """Rule C, as two readers chose it blind on discs of older light in finished pictures: a light is given back only where the SHOT holds it, that is where its own level in the new picture is under
    `share` of the old one's and of the shot's too. `share` is KEEPS where the three are steps of a finished picture, and ROOT_KEEPS where they are roots of light."""
    return new < share * old and new < share * shot


def gone(old, new, shot, went):
    """The second rule, for a speck of one to three px across, whose level is mostly that of its ground: how high its brightest px stands over the ring (`tip`) in the three, and by how much that px itself
    went down. Under GONE of its height is left, of the old one's and of the shot's, and most of the loss is its own: where only the ring came up nothing is lost."""
    return min(old, shot) > 0 and new < GONE * min(old, shot) and went >= GONE * (old - new)


def narrow(p, wide=BROAD):
    """Whether the light in the middle of a square [i, j] is so small: no more than `wide` px stand over half of its height."""
    c = len(p) // 2
    i, j = np.unravel_index(p[c - 1:c + 2, c - 1:c + 2].argmax(), (3, 3))
    return bool((p[c + i - 3:c + i + 2, c + j - 3:c + j + 2] > p[c - 1:c + 2, c - 1:c + 2].max() - tip(p) / 2).sum() <= wide)


def wanted(old, new, shot):
    """Whether a mend of a finished picture shall give the old light back in one colour: three squares about it, [i, j] of 13 px or more, in steps of 255, the sharp shot through the same finish. The
    same two rules by which fold(w, inside=...) gives back; there the planes are asked besides whether the light is a thing at all."""
    top = lambda p: float(p[len(p) // 2 - 1:len(p) // 2 + 2, len(p) // 2 - 1:len(p) // 2 + 2].max())
    return darker(*map(level, (old, new, shot)), KEEPS) or narrow(old) and gone(*map(tip, (old, new, shot)), top(old) - top(new))


def steps(merge, finished):
    """Takes the root of a merge's light to the steps of its finished picture, near one light: by a rising fit over two squares round it, [i, j] each."""
    x, y = (cv2.blur(np.ascontiguousarray(v, np.float32), (3, 3)).ravel() for v in (merge, finished))
    order, grid = np.argsort(x), np.quantile(x, np.linspace(0, 1, 60))
    y, at = y[order], np.searchsorted(x[order], grid).clip(0, len(x) - 1)
    up = np.maximum.accumulate([np.median(y[max(q - 15, 0):q + 16]) for q in at])
    return lambda v: float(np.interp(v, grid, up))


def specks(before, after, on, least, share=FELL, wide=SPECK):
    """[(row, column, colour, height before, after, whether it stands clear)] of the lights of no more than `wide` px whose brightest px went down and holds less than `share` of its height, `least` at the
    least. The mean within 1.3 px cannot tell these from their own smear. Clear: `after` has no brighter px within 3 px than `before` had there, so it is no piece of a ring whose glint is sharp now."""
    high = most(after)
    top = (before >= most(before)) & on[..., None] & (before - high > (1 - share) / 2 * least)
    top[:6] = top[-6:] = False
    top[:, :6] = top[:, -6:] = False
    out, at = [], np.argwhere(top)
    ring, near = np.argwhere(ROUND_IT) - 6, np.argwhere(np.ones((5, 5), bool)) - 2
    for q in range(0, len(at), 20000):
        i, j, c = at[q:q + 20000].T
        of = lambda v, some: v[i[:, None] + some[:, 0], j[:, None] + some[:, 1], c[:, None]]
        own = before[i, j, c]
        has = own - np.median(of(before, ring), 1)
        good = np.flatnonzero(has > least)
        i, j, c, own, has = (v[good] for v in (i, j, c, own, has))
        lacks = high[i, j, c] - np.median(of(after, ring), 1)
        good = (lacks < share * has) & ((of(before, near) > (own - has / 2)[:, None]).sum(1) <= wide)
        for k in np.flatnonzero(good):
            r = np.s_[max(i[k] - 3, 0):i[k] + 4, max(j[k] - 3, 0):j[k] + 4, c[k]]
            if not any(a == i[k] and b == j[k] - 1 and e == c[k] for a, b, e, *_ in out[-3:]):          # two px alike are one light
                out.append((int(i[k]), int(j[k]), int(c[k]), float(has[k]), float(lacks[k]), bool(after[r].max() <= 1.1 * before[r].max())))
    return out


def holds(tips, grain):
    """The plane, counted from 0, in which a light of a few px stands as a thing: at OVER times that plane's grain, at SHOWS of that in a plane beside it, for a hit on the sensor is in one
    alone, and FAR planes away on both sides at less than half. None where no plane does."""
    n = len(tips)
    for k in np.argsort(-tips)[:5].tolist():
        v = tips[k]
        if v >= OVER * grain[k] and max(tips[max(k - 1, 0):k].max(initial=0), tips[k + 1:k + 2].max(initial=0)) >= SHOWS * v and all(tips[q] < NEARLY * v for q in (k - FAR, k + FAR) if 0 <= q < n):
            return k
    return None


def patch(a, i, j, half=HALF):
    """The square about a pixel, `half` to each side; past the edge the edge goes on."""
    rows, cols = (np.clip(np.arange(c - half, c + half + 1), 0, n - 1) for c, n in zip((i, j), a.shape))
    return a[np.ix_(rows, cols)]


def _corner(half):
    return np.s_[HALF - half:HALF + half + 1, HALF - half:HALF + half + 1]


def _band(p, half):
    v = (_blur(p, .6) - _blur(p, 3.))[_corner(half)]
    return v - v.mean((0, 1))


def _like(own, band):
    return (own * band).sum((0, 1)) / np.sqrt((own * own).sum((0, 1)) * (band * band).sum((0, 1)) + 1e-9)


def _round(p):
    """The weaker curvature over the stronger at the middle: 1 for a round top, about 0 on a line, under 0 on a saddle."""
    g, c = _blur(p, 1.), HALF
    a, d = g[c, c + 1] + g[c, c - 1] - 2 * g[c, c], g[c + 1, c] + g[c - 1, c] - 2 * g[c, c]
    e = (g[c + 1, c + 1] + g[c - 1, c - 1] - g[c + 1, c - 1] - g[c - 1, c + 1]) / 4
    m, r = (a + d) / 2, np.hypot((a - d) / 2, e)
    return (m + r) / np.minimum(m - r, -1e-6)


def _beside(h):
    """How much higher the highest within 3 px stands than the light in the middle, whose top may lie 1 px off."""
    return h[_corner(3)].max((0, 1)) / np.maximum(h[_corner(1)].max((0, 1)), 1e-6)


def _stands(high, like, turn, noise, line, beside=1.):
    """What the planes say of one light, of [plane] each: its height and the highest near it, how like the picture it is, how round, the noise in its height. `beside`: how
    much higher the highest near it stood in the picture itself, 1 for none: a neighbour that was there before is no glint in the place of a ring.
    (plane counted from 0, height there, whether it is there as itself), or None where no plane has it."""
    good = ((high[:, 0] * (beside * 1.1 if beside > 1 else 1) >= high[:, 1] - 1e-6) | line) & (like > SOME) & (high[:, 0] > OVER * noise) & (line | (turn > ROUND))
    if not good.any():
        return None
    there = np.where(good, high[:, 0], 0)
    k, n = int(there.argmax()), len(there)
    away = max(there[k - FAR] if k >= FAR else 0, there[k + FAR] if k + FAR < n else 0)
    return k, float(high[k, 0]), bool(like[k] >= LIKE and away < FALLS * high[k, 0])


def asked(w, at, picture, lines=None, other=None):
    """What the planes say of each light [(row, column, colour)] over the place of a window: (plane counted from 0, height there, whether it is there as itself), or None where
    no plane has it. Every plane is read once, and three are held. `picture`: what had the lights: the root of light over the place, or a function that gives the square
    about (row, column, colour). `lines`: which of them are pieces of lines, and need not be round.
    `other`: the same of the picture that has them no more. Then beside each answer (like, plane) of the first picture, (like, plane) of the other, how alike the two are with the
    plane that is most like them round the light, 1 for the same drawing; the plane where `sharpest` finds anything sharpest there, None for grain; and whether the plane of the
    answer may bear witness; and how high the light stands: in the first picture, in the other, in the plane that is most like the first, in the one most like the other; and whether any plane at all shows it; and of its brightest px the height in the first picture, in the other, and in each
    plane, and the grain of each, and `level` of each. Only planes may that have a tenth of the drawing there that the sharpest has: a far blurred one can look like a ring by
    chance. And only those that have half of it are held against what lies round the light: one that is out of focus is alike with every smear."""
    from .sharpest import GRAIN, bands
    if len(at) == 1:                                                            # OpenCV drops a layer that is alone
        return asked(w, list(at) * 2, picture, list(lines) * 2 if lines else None, other)[:1]
    at = [tuple(q) for q in at]
    n, square = len(w.numbers), lambda what: what if callable(what) else lambda i, j, c: patch(what[..., c], i, j)
    groups = [g.tolist() for g in np.array_split(np.arange(len(at)), -(-len(at) // 500))] if len(at) else []         # and takes 512 at once
    pile = lambda what: [np.stack([square(what)(*at[q]) for q in g], 2).astype(np.float32) for g in groups]
    has = pile(picture)
    near = [_band(v, 4) for v in has]
    beside = np.concatenate([_beside(height(v)) for v in has]) if len(at) else []
    second = None if other is None else pile(other)
    wide = [[_band(v, WIDE) for v in side] for side in ([has] if other is None else [has, second])]
    high, like, turn, noise = np.zeros((len(at), n, 2)), np.zeros((len(at), n)), np.zeros((len(at), n)), np.zeros((len(at), n))
    alike, times, tips, levels = np.zeros((len(at), n, 2)), *(np.zeros((len(at), n)) for _ in range(3))
    held = []
    for k in range(n + 1 if len(at) else 0):
        if k < n:
            light, spread = w._both(k)
            held = [*held, [np.stack([root(patch(light[..., at[q][2]], *at[q][:2])) for q in g], 2).astype(np.float32) for g in groups]][-3:]
            for q, p in zip(groups, held[-1]):
                noise[q, k] = np.sqrt([max(float(spread[at[v][:2]]), 0) for v in q]) / (2 * p[HALF, HALF])
                if other is not None:
                    tips[q, k], levels[q, k] = tip(p), level(p)
        if k == 0:
            continue
        now, many = k - 1, held if k < n else held[-2:]                         # with its neighbours: a thing is sharp in more than one
        for g, (q, *each) in enumerate(zip(groups, *many)):
            p, own = sum(each) / len(each), each[-2]
            h = height(p)
            high[q, now] = np.stack([h[_corner(1)].max((0, 1)), h[_corner(3)].max((0, 1))], 1)
            like[q, now], turn[q, now] = _like(near[g], _band(p, 4)), _round(p)
            if other is not None:
                band = _band(p, WIDE)
                alike[q, now] = np.stack([_like(side[g], band) for side in wide], 1)
                times[q, now] = bands(own, noise[q, now] ** 2)[0][HALF, HALF]
    count = np.array([min(k + 2, n) - max(k - 1, 0) for k in range(n)])
    out = [_stands(high[q], like[q], turn[q], noise[q] * SPREAD / np.sqrt(count), bool(lines and lines[q]), beside[q]) for q in range(len(at))]
    if other is None:
        return out
    stood = [np.concatenate([height(v)[_corner(1)].max((0, 1)) for v in side]) if len(at) else np.zeros(0) for side in (has, second)]
    peaks = [np.concatenate([tip(v) for v in side]) if len(at) else np.zeros(0) for side in (has, second)]
    shown = ((alike[..., 0] >= SHOWS) & (high[..., 0] >= HAS * stood[0][:, None]) & (times >= GRAIN)).any(1)
    may = times >= WITNESS * times.max(1, keepdims=True) if len(at) else times
    alike[~(times >= NEARLY * times.max(1, keepdims=True)) if len(at) else ~may.astype(bool)] = -1
    best = lambda v: (float(v.max()), int(v.argmax()))
    out = [(one, best(alike[q, :, 0]), best(alike[q, :, 1]), int(times[q].argmax()) if times[q].max() >= GRAIN else None, bool(one and may[q, one[0]])) for q, one in enumerate(out)]
    return [(*one, (float(stood[0][q]), float(stood[1][q]), float(high[q, one[1][1], 0]), float(high[q, one[2][1], 0]), bool(shown[q])), (*(float(v[q]) for v in peaks), tips[q], noise[q], levels[q])) for q, one in enumerate(out)]

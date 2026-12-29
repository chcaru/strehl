"""sharpest: how sharp each thing of a kept window ever gets, in which plane; and the sharpest single shot of a place, as light.

One way of asking for all who ask: `fallen`, `nearer` and whoever has a mask. Two numbers, for they answer two questions. `times` is how far the drawing at 2 to 4 px stands over
the grain of the plane: is anything there. `fine` is that drawing over the coarser one beside it, both without their grain: how sharp is it, whatever its light."""
import collections
import pathlib

import cv2
import numpy as np

from . import _same_place, _whose, closed, near
from .drawing import FLOOR, _blur, _finest
from .help import call
from .points import root

FINE, COARSE, POOL = (1., 2.5), (2.5, 6.), 4.   # pixels: the two bands, by the blurs that they lie between, and the neighbourhood whose drawing counts together
SOFT = .25                      # of `fine`: an edge 5 px wide has it, and a line 7 px wide. What stays under it in all planes was never sharp
GRAIN, DIM = 2.5, 8.            # of `times`: grain alone reads 1.8 at the best of 180 planes, so under the one nothing is there; and under the other `fine` is unsure
FULL = .9 * 14848               # sensor steps: near white a glint has no drawing left
STEP, RIM = 2, 8                # the maps have a number for each 2 x 2 px; so near to the edge of what was kept nothing is told
AWAY = 12                       # planes: what a shot is held against, in the words that say why
ROUND = 40                      # pixels past its place that a shot is laid among many: a finish reads that far round a pixel, and a mend may end 16 px past its place
WIDTHS = (2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 8), (1.84, 1.47, 1.17, .93, .75, .61, .5, .35, .2)   # a line so many px wide at half its height has so much of `fine`
LAYERS = 'all', 'red', 'green', 'blue'


def _bare(lo, hi):
    """What is left in a band of white noise of 1."""
    dot = np.zeros((61, 61), np.float32)
    dot[30, 30] = 1
    return float(((_blur(dot, lo) - _blur(dot, hi)) ** 2).sum())


KEEPS = _bare(*FINE), _bare(*COARSE)


def width(fine):
    """How wide a line of that `fine` is at half its height, px: between 2 and 8."""
    return float(np.interp(fine, WIDTHS[1][::-1], WIDTHS[0][::-1]))


def bands(v, grain, step=1):
    """`times` and `fine` of a root of light: one number for each step x step px. `grain`: its variance, a number or a map."""
    f, m = _blur(v, FINE[0]), _blur(v, FINE[1])
    pool = lambda q: _blur(cv2.resize(q, None, fx=1 / step, fy=1 / step, interpolation=cv2.INTER_AREA) if step > 1 else q, POOL / step)
    one, two = pool((f - m) ** 2), pool((m - _blur(v, COARSE[1])) ** 2)
    g = np.maximum(pool(np.broadcast_to(np.float32(grain), v.shape).copy()), 1e-9)
    return one / (KEEPS[0] * g), np.maximum(one - KEEPS[0] * g, 0) / np.maximum(two - KEEPS[1] * g, KEEPS[1] * g)


Thing = collections.namedtuple('Thing', 'answer times fine width plane why')
Thing.__doc__ = """What the planes say of one thing. `answer`: 'sharp', 'never sharp' or 'cannot tell'; `times`: how far its drawing stands over the grain, 1 for grain, in the plane where
it stands farthest; `fine`: how sharp it is there; `width`: how wide a line of that sharpness is, px; `plane`: the number of that plane; `why`: in words, with every doubt."""


class Sharpest:
    """How sharp each px of a window ever gets, over all its planes. `thing(mask, at=(x, y))`, or `thing((x, y, r))`, answers for one thing. `shot((x, y, r))` gives the
    sharpest single shot there as light. The maps have a number for each 2 x 2 px: `times[c]`, `fine[c]`, `plane[c]`, c being 'all', 'red', 'green' or 'blue';
    `told`: False where nothing can be said, `untold` says why in words with the share of each. `save('file.png')` draws the map."""

    def __init__(self, w):
        self.w, self.corner = w, w.where(0, 0)
        h, wide = (n // STEP for n in w.shape)
        self.times = {c: np.zeros((h, wide), np.float32) for c in LAYERS}
        self.fine = {c: np.zeros((h, wide), np.float32) for c in LAYERS}
        at = {c: np.zeros((h, wide), np.uint16) for c in LAYERS}
        full = np.zeros((h, wide), bool)
        s = np.s_[:h * STEP, :wide * STEP]
        for k in range(len(w.numbers)):
            light, spread = w._both(k)
            light = light[s]
            grain = lambda v: np.maximum(spread[s], 0) / (4 * (np.maximum(_blur(v, POOL), 0) + FLOOR))
            own = [root(light[..., c]) for c in range(3)]
            each = [(c, v, grain(light[..., q])) for q, (c, v) in enumerate(zip(LAYERS[1:], own))]
            for c, v, g in [('all', sum(own) / 3, sum(e[2] for e in each) / 9), *each]:
                times, fine = bands(v, g, STEP)
                m = times > self.times[c]
                self.times[c][m], self.fine[c][m], at[c][m] = times[m], fine[m], k
                if c == 'all':
                    top = cv2.dilate(cv2.resize(light.max(2), None, fx=1 / STEP, fy=1 / STEP, interpolation=cv2.INTER_AREA), np.ones((3, 3), np.uint8)) > FULL
                    full[m] = top[m]
        numbers = np.array(w.numbers)
        self.plane = {c: numbers[v] for c, v in at.items()}
        rim, i, j = RIM // STEP, *np.indices((h, wide), sparse=True)
        self._full, self._rim = full, (i < rim) | (j < rim) | (i >= h - rim) | (j >= wide - rim)
        self._nothing = self.times['all'] < GRAIN
        self.told = ~(self._full | self._rim | self._nothing)
        self.untold = {'nothing stands over the grain': float(self._nothing.mean()), 'white in the plane where it is sharpest': float(full.mean()),
                       f'within {RIM} px of the edge of what was kept': float(self._rim.mean())}

    def _mask(self, mask, at):
        h, wide = self.told.shape
        m = np.zeros((h * STEP, wide * STEP), np.float32)
        if not isinstance(mask, np.ndarray):
            if len(mask) != 3:
                raise ValueError('a thing is a mask with at=(x, y), the address of its first px, or (x, y, r)')
            x, y, r = mask
            i, j = np.indices(m.shape, sparse=True)
            m[np.hypot(i + self.corner[1] - y, j + self.corner[0] - x) <= r] = 1
        else:
            x, y = at or self.corner
            i, j = y - self.corner[1], x - self.corner[0]
            a, b = max(i, 0), max(j, 0)
            part = np.asarray(mask, np.float32)[a - i:, b - j:][:max(m.shape[0] - a, 0), :max(m.shape[1] - b, 0)]
            m[a:a + part.shape[0], b:b + part.shape[1]] = part > 0
        return cv2.resize(m, (wide, h), interpolation=cv2.INTER_AREA) >= .5

    def thing(self, mask, at=None, colour='all'):
        """What the planes say of one thing: a mask with the address of its first pixel, or (x, y, r). `colour`: 'red', 'green' or 'blue' for that alone."""
        if colour not in LAYERS:
            raise ValueError(f'colour is one of {", ".join(LAYERS)}, not {colour!r}')
        m = self._mask(mask, at)
        if not m.any():
            return Thing('cannot tell', 0., 0., None, None, 'nothing of it lies in what this window kept')
        times, fine = float(np.median(self.times[colour][m])), float(np.median(self.fine[colour][m]))
        planes, how = np.unique(self.plane[colour][m], return_counts=True)
        plane = int(planes[how.argmax()])
        out = lambda answer, why: Thing(answer, round(times, 1), round(fine, 2), round(width(fine), 1), plane, why)
        if self._rim[m].mean() > .5:
            return out('cannot tell', f'most of it lies within {RIM} px of the edge of what was kept')
        if times < GRAIN:
            return out('cannot tell', 'nothing of it stands over the grain in any plane: it is too dim, or plain')
        if self._full[m].mean() > .5:
            return out('cannot tell', 'most of it is white where it is sharpest, and white has no drawing')
        doubts = [] if isinstance(mask, np.ndarray) else ['that speaks for most of the circle, and a small sharp thing in plain ground is not heard']
        if times < DIM:
            doubts.append('it is so dim that this is unsure')
        if plane in (self.w.numbers[0], self.w.numbers[-1]):
            doubts.append('that is the first or the last plane of the window, and it may get sharper beyond')
        said = f'at its best, in plane {plane}, it is as fine as a line {width(fine):.1f} px wide' if fine > WIDTHS[1][-1] else f'at its best, in plane {plane}, it is broader than a line of 8 px'
        return out('never sharp' if fine < SOFT else 'sharp', '; '.join([said, *doubts]))

    def shot(self, place):
        """The sharpest single shot of (x, y, r) as light: the same as sharpest(w, place)."""
        return Shot(self.w, place)

    def save(self, file):
        """The map as a PNG under a new name, one px for each 2 x 2: the brighter the sharper, amber where it was never sharp, blue where nothing can be told."""
        from .detail import save_png
        v = np.clip(self.fine['all'] / 1.5, 0, 1)[..., None] * np.float32((1, 1, 1))
        v[self.fine['all'] < SOFT] = 1, .7, .1
        v[~self.told] = .1, .2, .5
        return save_png((255 * v + .5).astype(np.uint8), pathlib.Path(file))

    def __repr__(self):
        soft = self.told & (self.fine['all'] < SOFT)
        n = max(int(self.told.sum()), 1)
        return (f'How sharp {self.w.shape[1]} x {self.w.shape[0]} px ever get in {len(self.w.numbers)} planes. {self.told.mean():.0%} can be told; of that {soft.sum() / n:.0%} was never sharp, '
                f'broader than a line of 7 px in every plane. Not told: ' + ', '.join(f'{q} {v:.0%}' for q, v in self.untold.items()) +
                '. .thing(mask, at=(x, y)) or .thing((x, y, r)) answers for one thing, .shot((x, y, r)) gives its sharpest shot.')


def choose(w, parts):
    """For each part of a window the plane, counted from 0, that has the most detail of a pixel or two in it, and how much each plane has: [(k, [planes])]. `parts`: [(box, mask)],
    a box being a cut of the window's place. Every plane is read once, and none is kept. The median of three planes that follow each other counts, so no single one wins by its grain."""
    has = np.zeros((len(parts), len(w.numbers)))
    for k in range(len(w.numbers) if len(parts) else 0):
        green = root(w.planes[k][..., 1])
        for q, (box, m) in enumerate(parts):
            has[q, k] = float((_finest(green[box])[m] ** 2).sum())
    n = has.shape[1]
    return [(int(np.argmax([np.median(row[max(k - 1, 0):k + 2]) for k in range(n)])), row) for row in has]


class Shot:
    """The sharpest single shot of a place, as light. `light`: [i, j, red green blue] in sensor steps, the square round the place; `corner`: the address of its first pixel;
    `plane`: its number in the stack; `why`: why this one, in words; `next`: [(plane, share)] of the planes that have most, 1 for the one that was taken.
    `through(t, ...)` lays it into a finished picture."""

    def __init__(self, w, place):
        x, y, r = place
        near.places(w, (x, y, r))                                               # refuses a place that does not lie in the window
        self.w, self.place = w, (x, y, r)
        box = near._box(w, x, y, r)
        part, at = near._part(w, [box])
        own = tuple(slice(b.start - a.start, b.stop - a.start) for a, b in zip(at, box))
        i, j = np.mgrid[box]
        m = np.hypot(i + w.where(0, 0)[1] - y, j + w.where(0, 0)[0] - x) <= r
        (k, has), = choose(part, [(own, m)])
        self.plane, self.corner = int(w.numbers[k]), w.where(box[0].start, box[1].start)
        light, spread = part._both(k)
        self.light = np.array(light[own], np.float32)
        order = np.argsort(-has)[:5]
        self.next = [(int(w.numbers[q]), round(float(has[q] / has[k]), 2)) for q in order]
        away = [has[q] for q in (k - AWAY, k + AWAY) if 0 <= q < len(has)]
        v = sum(root(self.light[..., c]) for c in range(3)) / 3
        grain = float(np.maximum(spread[own], 0)[m].mean()) / 9 * sum(1 / (4 * (max(float(self.light[..., c][m].mean()), 0) + FLOOR)) for c in range(3))
        times, fine = (float(np.median(q[m])) for q in bands(v, grain))
        self.why = (f'plane {self.plane} has the most detail of a pixel or two there'
                    + (f', {has[k] / max(max(away), 1e-9):.1f} times what the planes {AWAY} away have' if away else '')
                    + (f'. But nothing stands over the grain: no plane is sharp there' if times < GRAIN else
                       '. Most of the circle is broader than a line of 7 px, even there: look at it, and ask .thing with the px of the thing itself' if fine < SOFT else
                       f'. Most of the circle is as fine as a line {width(fine):.1f} px wide, or finer')
                    + ('. It is the first or the last plane of the window: a sharper one may lie beyond' if k in (0, len(has) - 1) else ''))

    def through(self, t, bare=False, freed=False, **more):
        """The finished picture `t`, what through(...) gave, with this shot in the place, by the finish that the picture went through. First the glint layer and the restoration, as
        finish(w, light=...) does them on the graphics card, and `more` goes to that; `bare=True` leaves them out, needs no card, and the answer says so.
        `freed=True`: also where the finish had filled, covered or toned a px, as a shot that a mend is held against."""
        whole = self.w.planes[self.w.numbers.index(self.plane)]
        if bare:
            return t.lay((self.w, self.plane, self.place), bare=True, freed=freed)
        from .finish import finish
        return t.lay((self.w, finish(self.w, light=whole, **more), self.place), freed=freed)

    def __repr__(self):
        x, y, r = self.place
        return f'The sharpest shot of {x:g}, {y:g}, {r:g} px to each side: {self.why}. Next: ' + ', '.join(f'plane {p} {s:.2f}' for p, s in self.next if p != self.plane) + '.'


class Shots:
    """The sharpest single shot of each of many places, laid into one merge. `light`: that merge with the shots in it, [i, j, red green blue] in sensor steps over the window's place;
    `laid`: where they are, 0 to 1; `places`: (x, y, r, plane) of each; `before`: the merge without them. `light` goes through finish(w, light=this) in one run, and then
    `t.lay((w, finished, this), freed=True)` is the finished picture with every shot in it: what a mend shall come near to."""

    def __init__(self, w, places, into):
        _same_place(w, into)
        self._place_of = _whose(w)
        base = w.whole if into is None else np.asarray(getattr(into, 'light', into), np.float32)
        if base.shape != (*w.shape, 3):
            raise ValueError(f'into= is a merge over the place of this window, {(*w.shape, 3)}, and this is {base.shape}')
        (x0, y0), parts = w.where(0, 0), []
        depth, who = np.full(w.shape, np.inf, np.float32), np.full(w.shape, -1, np.int32)
        for q, (x, y, r) in enumerate(places):
            near.places(w, (x, y, r))                                           # refuses a place that does not lie in the window
            box = near._box(w, x, y, r)
            i, j = np.mgrid[box]
            parts.append((box, np.hypot(i + y0 - y, j + x0 - x) <= r))
            box = near._box(w, x, y, r + ROUND)                                 # what a finish reads round a pixel is the shot's own too
            i, j = np.mgrid[box]
            d = np.float32(np.hypot(i + y0 - y, j + x0 - x) - r)
            m = (d < depth[box]) & (d < ROUND)                                  # between two places a pixel is of the one that it lies deeper in
            who[box][m] = q
            np.minimum(depth[box], d, out=depth[box])
        best = [k for k, _ in choose(w, parts)]
        self.light, self.before = np.array(base, np.float32), base
        for k in sorted(set(best)):
            m = np.isin(who, [q for q, one in enumerate(best) if one == k])
            self.light[m] = w.planes[k][m]
        self.laid, self.w = np.float32(who >= 0), w
        self.places = [(x, y, r, int(w.numbers[k])) for (x, y, r), k in zip(places, best)]

    def __len__(self):
        return len(self.places)

    def __repr__(self):
        of = sorted({p[3] for p in self.places})
        return (f'The sharpest single shots of {len(self)} places, {ROUND} px past each, laid into one merge: {len(of)} planes, {of[0]} to {of[-1]}. '
                'Take it through the finish once, finish(w, light=this), and lay it: t.lay((w, finished, this), freed=True). A shot has one depth: what lies at another one is blurred in it.')


def _places_of(at):
    """[(x, y, r)] of a fold's answer, its .near, what lost(w, at='grid') gave, or a list; None for one place."""
    at = getattr(at, 'near', None) or getattr(at, 'inside', None) or at
    if isinstance(at, near.Near) or len(at) and np.isscalar(at[0]):
        return None
    return [tuple(float(v) for v in q[:3]) for q in at]


@call
def sharpest(w, at=None, into=None):
    """Tells how sharp each thing ever gets and in which plane, or hands out the sharpest shot.

    When: Is this smudge out of focus, or was it never a sharp thing? Which single shot shows this place best, and how does it look?
    Changes: nothing. Only `.save('file.png')` writes a file, and refuses a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: was this smudge ever in focus in any frame, in which frame does the bristle get crisp, a smear or a thing, how crisp does each part get over all frames, hand me the crispest
        frame of this place as an array, the best frame for this spot
    Arguments:
        w (a window): what `window` gave. w.wide asks all that was kept.
        at (x, y, r): the middle of a place and its pixels to each side, 4 to 200: the answer is its sharpest single shot. Without it all of the window is asked. Or many places, a list of
            those, or what fold(w, inside=...) or lost(w, at='grid') gave: the shots of all of them, laid into one merge.
        into (a merge, or light over the place): with many places, the merge that they are laid into, in the place of w.whole.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=128, store=m.store)
        s = sharpest(w)
        print(s)
        print(s.thing((*m.places['mirror'], 20)))        # one thing: a circle, or a mask with the address of its first pixel
        shot = sharpest(w, at=(*m.places['mirror'], 20))
        print(shot, shot.plane)
        shot.light
    Gives: without at=, the whole window's answer. `.thing(mask, at=(x, y))` or `.thing((x, y, r))` gives .answer, sharp, never sharp or cannot tell, .plane, .width, how wide a line of that
        sharpness is, .times, how far it stands over the grain, and .why, which holds every doubt. `colour='green'` asks one colour alone: a green speck beside a red band. The maps are
        `.fine[c]`, `.times[c]` and `.plane[c]`, a number for each 2 x 2 px, c being 'all', 'red', 'green' or 'blue'; `.told` and `.untold` say where nothing can be told and
        why: grain, white, or 8 px along the edge. Never sharp: broader in every plane than a line of 7 px or an edge of 5 px. That is a name for a doubt. A dim hair may bear it: drop nothing for it.
        With at=, a shot: `.light`, sensor steps, `.corner`, `.plane`, `.why`, `.next`, the planes that come after it. `.through(t, ...)` lays it into a finished picture t of through(...),
        after the glint layer and the restoration, as finish(w, light=...) takes them, or without these with bare=True.
        With many places, one merge with every shot in it, 40 px past each: `.light`, `.laid`, `.places` with their planes. One run of the finish takes them all to the finished picture:
        s = sharpest(w, at=a, into=before); shot = t.lay((w, finish(w, light=s), s), freed=True). That is the referee of a mend in a finished picture: nearer(t, new, a, shots=w, sharp=shot).
        On one beetle, of 8 blurred things beside the animal and 180 pieces of hair, claw and leg edge by lot, all 8 and 11 of the 180 were called never sharp, and of 10 it could not tell.
    Costs: every plane is read once, one at a time. A window of 2,816 x 2,650 px and 182 planes took four minutes beside other work, and the process never held over 0.8 GB. A single shot reads the place alone, some seconds. No card.
    Cannot: tell a blurred thing from a thing that is broad and smooth by itself: neither has an edge. Tell a ring of a blurred glint from a line: rings are fine. Say that a merge has what the
        shots have: lost and drawing do. Hear a small sharp thing in a circle that is mostly plain: .thing speaks for
        most of what it was given, so give it the px of the thing. Beside something sharp a blurred thing borrows its sharpness, 4 px far. The plane of a shot is that of the most detail in the
        whole circle: of two depths in it, one; so take the circle small.
        Know where a plain array is from: as into=, a merge of another place is refused, and an array of another place of the same size is not.
    Not yet:
        profile: the light across an edge and its half slope. By hand: sharpest(w, at=...).light, and numpy along the line that crosses the edge.
    Near: lost, along, window, nearer, fallen, through
    """
    if at is None:
        if into is not None:
            raise ValueError('into= is the merge that the shots of many places are laid into: say which, at=[(x, y, r), ...]')
        return Sharpest(w)
    some = _places_of(at)
    if some is None:
        if into is not None:
            raise ValueError('into= goes with many places, at=[(x, y, r), ...]. The shot of one place is light by itself: .light, or .through(t)')
        return Shot(w, at)
    if not some:
        raise ValueError('at= names no place')
    return Shots(w, some, into)

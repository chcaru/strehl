"""near: inside a named part of a window, a merge of the planes that are sharp there and of no others.

A torn glint, or a hair that the whole merge wiped away, stands whole in a few planes that follow each other. `fold(w, inside=...)`
finds those, has the engine merge them alone, and lays that merge into the whole one with a narrow soft edge. The rule that a merge by the
single sharpest plane is no way to merge (rule 4 of the engineering ledger) binds the engine: this is for one place of one photograph, by
the engine's own fold with its noise gate, and it says so in its words."""
import collections

import cv2
import numpy as np

from . import points
from .drawing import ALIKE, FALLS, FAR, FLOOR, _band, _blur

HOLDS = .9                      # a plane belongs where it draws so much of what the two sharpest share, or more: then their merge does too
LEAST, MOST = 3, 9              # planes that are merged for one place
ASIDE = MOST // 2               # so many planes to each side of the sharpest are looked at
RIM = 12                        # pixels read round a place, for the blurs
YIELD = .7, 12                  # the edge may lie so far inside r: at this share of it, and at most so many pixels
ROOM = 16                       # a place that `lost` named may end so many pixels past its r, where the thing in it ends there
STEEP = 3                       # the edge may go in or out by so many half pixels for each px of the way round
RUN, CUT = 6, .085              # it cuts a thing where the merges differ by so much of their light along so many px of it
SIDES = 'right', 'below right', 'below', 'below left', 'left', 'above left', 'above', 'above right'
SPARED = 5                      # pixels to each side of a small light that is given back: its own size and the ring that it stands over
ABOUT = 25                      # and round it, for the steps that the finish made of the light there
WIDE = 200                      # pixels: a larger radius is refused, for no few planes are sharp all over so large a place

MARKS = 'for this photograph only', 'not timed', 'not cleared'                  # what a merge with inside= says wherever it goes

Near = collections.namedtuple('Near', 'x y r planes best sure cut', defaults=('',))
Near.__doc__ = """A place that was merged of its own planes: x, y and r, `planes`, the numbers of the stack that were merged there,
`best`, the sharpest pair's first, None where you named them, and `sure`, whether that pair stands out as something that is sharp does; True too where you
named the plane, for then nobody asked. `cut`: the sides at which something goes on past its edge, and how far the two merges differ there; '' where nothing does."""


def places(w, inside):
    """[(x, y, r, plane or None)] of what somebody gave, or None and a mask over the place."""
    if hasattr(inside, 'inside'):                                               # what lost(w, at='grid') gave
        inside = inside.inside
    if isinstance(inside, np.ndarray) and inside.ndim == 2 and inside.shape == w.shape:
        m = np.asarray(inside, np.float32)
        if not np.isfinite(m).all() or m.min() < 0 or m.max() > 1 or not m.any():
            raise ValueError('inside= as a mask is 0 to 1 over the place, and over 0 somewhere')
        return None, m
    some = list(inside)
    some = [some] if some and np.isscalar(some[0]) else some
    out = []
    for q in some:
        q = q[:3] if isinstance(q, Near) else q
        if len(q) not in (3, 4) or not all(np.isfinite(float(v)) for v in q[:3]):
            raise ValueError(f'inside= is (x, y, r), a list of those, what lost(w, at="grid") gave, or a mask {w.shape}; not {q!r}')
        x, y, r = float(q[0]), float(q[1]), float(q[2])
        plane = q[3] if len(q) == 4 else None
        if not 4 <= r <= WIDE:
            raise ValueError(f'r={r:g} at {x:g}, {y:g}: a place has 4 to {WIDE} pixels to each side. Name several places, or give a mask')
        if plane is not None and plane not in w.numbers:
            raise ValueError(f'plane {plane} at {x:g}, {y:g} is not in this window: it holds {w.numbers[0]} to {w.numbers[-1]}')
        i, j = y - w.where(0, 0)[1], x - w.where(0, 0)[0]
        if not (r <= i <= w.shape[0] - r and r <= j <= w.shape[1] - r):
            raise ValueError(f'{x:g}, {y:g} with {r:g} px about it is not inside this place, which begins at {w.where(0, 0)} and is '
                             f'{w.shape[1]} x {w.shape[0]}: w.wide shows all that was kept')
        out.append((x, y, r, None if plane is None else int(plane)))
    if not out:
        raise ValueError('inside= names no place')
    return out, None


def disc(w, x, y, r, at):
    """The place as a mask, 0 to 1, over the rows and columns `at` of the window's place. Its edge is a ramp 2 px wide."""
    x0, y0 = w.where(0, 0)
    i, j = np.mgrid[at]
    return np.clip((r - np.hypot(i + y0 - y, j + x0 - x)) / 2 + .5, 0, 1).astype(np.float32)


def way(x, y, r, before, after, corner, room=0):
    """The line round a place along which the two merges differ least, in each colour by itself, found in one go: (angles, how far out it runs, how far the two differ
    across it, each 0 to 1 of the light there and [angle, colour]). It stays within r, or goes up to `room` px farther out: a thing that goes on past r is taken whole."""
    inner = max(YIELD[0] * r, r - YIELD[1])
    a, at = np.arange(int(np.ceil(2 * np.pi * r))), np.arange(inner, r + room - .99 * (not room), .5, np.float32)
    a, i, j = a * 2 * np.pi / len(a), y - corner[1], x - corner[0]
    if len(at) < 2:
        at = np.float32([r])
    off = (_blur(after, 1.2) - _blur(before, 1.2)) / (np.maximum(_blur(np.maximum(before, after), 3.), 0) + 2 * FLOOR)
    look = lambda v, far: cv2.remap(np.ascontiguousarray(v), (j + np.cos(a)[:, None] * far).astype(np.float32), (i + np.sin(a)[:, None] * far).astype(np.float32),
                                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    cost = look(np.abs(off).max(-1), at) + 1e-3 + 1e-3 * np.abs(at - r)
    best, came, n = np.zeros(len(at)), [], len(a)
    for row in np.concatenate([cost, cost, cost]):                              # thrice round, and the middle one is kept: so it closes
        steps = np.full((2 * STEEP + 1, len(at)), np.inf)
        for d in range(-STEEP, STEEP + 1):                                      # it came from so many half pixels farther in
            steps[d + STEEP, max(d, 0):len(at) + min(d, 0)] = best[max(-d, 0):len(at) - max(d, 0)] + 2e-3 * abs(d)
        came.append(steps.argmin(0) - STEEP)
        best = steps.min(0) + row
    k, path = int(best.argmin()), []
    for back in came[::-1]:
        path.append(k)
        k -= back[k]
    radius = _blur(np.float32(at[path[::-1]])[None], 1.)[0, n:2 * n]
    three = np.stack([look(off, (radius + d)[:, None])[:, 0] for d in (-2, 0, 2)])
    goes_on = (np.sign(three) == np.sign(three[1])).all(0)                      # what lies on the line alone is no thing that it cuts
    return a, radius, np.where(goes_on, np.abs(three).min(0), 0)


def edge(m, x, y, r, before, after, corner, line=None):
    """The place's mask again, its edge moved to where the two merges differ least: `line`, as `way` gives it."""
    a, radius, _ = line or way(x, y, r, before, after, corner)
    if (radius == r).all():
        return m
    p, q = np.indices(m.shape)
    p, q = p - (y - corner[1]), q - (x - corner[0])
    far = np.interp(np.arctan2(p, q) % (2 * np.pi), np.r_[a, 2 * np.pi], np.r_[radius, radius[0]])
    return np.clip((far - np.hypot(p, q)) / 2 + .5, 0, 1).astype(np.float32)


def cut(a, radius, off):
    """The sides at which something goes on past the edge of a place, the worst first, two at most: 'left 21 %, below 9 %', in shares of the light there."""
    wide = max(int(round(RUN * len(a) / (2 * np.pi * float(radius.mean())))), 1)
    step = np.mean([np.roll(off, -d, 0) for d in range(wide)], 0).max(-1)       # over RUN px of the edge, from each on
    side = ((a + wide / 2 * (a[1] if len(a) > 1 else 0)) / (np.pi / 4) + .5).astype(int) % 8
    found = sorted(((float(step[side == q].max()), q) for q in range(8) if (side == q).any()), reverse=True)
    out = []
    for v, q in found:
        if v >= CUT and len(out) < 2 and all(min((q - o) % 8, (o - q) % 8) > 1 for _, o in out):
            out.append((v, q))
    return ', '.join(f'{SIDES[q]} {100 * v:.0f} %' for v, q in out)


def sharp(w, cuts, about=None):
    """[place, d, k]: for each (rows and columns, mask) the drawing that planes k and k + d share there, d from 0 to ASIDE. Two shots share no
    noise, so only d = 0 holds any. Every plane's green is read once, for all places together. `about`: of a place whose sharp pair is known
    already its first plane, counted from 0, or None: only what lies near it is looked at."""
    from .judge import _green
    n = len(w.numbers)
    if n < 2:
        raise ValueError('what is sharp is what two planes share, and this window holds one')
    x, y = (w._place[q] - w._rect[q] for q in (0, 1))
    top, left = {0: (y, x), 1: (w._rect[2] - x - w._place[2], y), 2: (w._rect[3] - y - w._place[3], w._rect[2] - x - w._place[2]),
                 3: (x, w._rect[3] - y - w._place[3])}[w.turn]
    out, before = np.zeros((len(cuts), ASIDE + 1, n)), [collections.deque(maxlen=ASIDE + 1) for _ in cuts]
    asks = lambda q, k: about is None or about[q] is None or -ASIDE - 1 <= k - about[q] <= ASIDE + 2
    for k in range(n):
        some = [q for q in range(len(cuts)) if asks(q, k)]
        green = _green(w, k) if some else None
        for q in some:
            (rows, cols), m = cuts[q]
            v = green[top + rows.start:top + rows.stop, left + cols.start:left + cols.stop]
            before[q].appendleft((_band(v), _blur(v, 3.)))
            band, light = before[q][0]
            for d, (its, was) in enumerate(before[q]):
                out[q, d, k - d] = float((band * its * m / (np.maximum((light + was) / 2, 0) + FLOOR)).sum()) / m.sum()
    return out


def run(shared, best=None):
    """(first, last, best, sure) of the planes that are sharp, from what the planes share there: the pair k, k + 1 that shares most among those
    that are sharp for a while only, for the rim of a blurred glint is there far away too; and round it each plane that holds HOLDS of it."""
    n = shared.shape[1]
    pair = shared[1, :n - 1]
    root = np.sqrt(np.maximum(pair, 0))
    alike = pair / np.sqrt(np.maximum(shared[0, :-1] * shared[0, 1:], 1e-12))
    there = lambda k: root[k] if 0 <= k < n - 1 else 0.
    only = np.array([alike[k] >= ALIKE and max(there(k - FAR), there(k + FAR)) < FALLS * root[k] for k in range(n - 1)])
    if best is not None:
        only = np.ones(1, bool)
    else:
        best = int(np.where(only, pair, -np.inf).argmax()) if only.any() else int(pair.argmax())

    def holds(j):                                                               # how much of what the best pair draws plane j draws too
        got = [shared[abs(j - k), min(j, k)] for k in (best, best + 1) if j != k and abs(j - k) <= ASIDE]
        return np.mean(got) / max(pair[best], 1e-12) if 0 <= j < n and got else -np.inf
    a, b = best, best + 1
    while b - a + 1 < min(MOST, n):
        left, right = holds(a - 1), holds(b + 1)
        if max(left, right) < HOLDS and b - a + 1 >= LEAST:
            break
        if max(left, right) == -np.inf:
            break
        a, b = (a - 1, b) if left >= right else (a, b + 1)
    return a, b, best, bool(only.any())


def _fewer(want, numbers):
    """The same places in fewer merges, for each costs seconds: of many, a place takes the planes of another one where these hold its own two
    sharpest and go no more than one plane beyond its own, or stay one short, at either end."""
    of = {n: k for k, n in enumerate(numbers)}
    left, out = {n.planes for n in want if n.best is not None}, {}
    ends = lambda s: (of[s[0]], of[s[-1]])
    near = lambda n, s: max(abs(a - b) for a, b in zip(ends(n.planes), ends(s))) <= 1 and ends(s)[0] <= of[n.best] and of[n.best] + 1 <= ends(s)[1]
    todo = [k for k, n in enumerate(want) if n.best is not None]
    while todo:                                                                 # the set that serves most of those that are left, again and again
        serves = {s: [k for k in todo if near(want[k], s)] for s in left}
        s = max(sorted(serves), key=lambda q: len(serves[q]))
        out |= dict.fromkeys(serves[s], s)
        todo = [k for k in todo if k not in out]
        left.discard(s)
    return [n._replace(planes=out.get(k, n.planes)) for k, n in enumerate(want)]


def _box(w, x, y, r):
    i, j = y - w.where(0, 0)[1], x - w.where(0, 0)[0]
    return tuple(slice(max(int(np.floor(c - r)) - RIM, 0), min(int(np.ceil(c + r)) + RIM + 1, n)) for c, n in zip((i, j), w.shape))


def _part(w, boxes):
    """The window again, no wider than these places and what the cells of `lost` want round them, and where that lies in its place."""
    from . import Window, _upright
    from .grid import CELL
    low = [max(min(b[q].start for b in boxes) - 2 * CELL, 0) for q in (0, 1)]
    high = [min(max(b[q].stop for b in boxes) + 2 * CELL, w.shape[q]) for q in (0, 1)]
    x, y = w.where(*low)
    size = w._size[::-1] if w.turn % 2 else w._size
    v = Window(w.folder, w.program, w.store, w.turn, list(_upright((x, y, high[1] - low[1], high[0] - low[0]), size, -w.turn)))
    return v, tuple(slice(a, b) for a, b in zip(low, high))


def _took(w, before, light, laid, finished=None):
    """The small lights that a mend dimmed though the planes show them, at whatever depth: (those that get the old light back, those that do not, with `sure` where a plane has them as things of
    their own, how many others fell). None is a light that the merge holds as the plane does: there only a glow over it went.
    By two rules, and both ask what the SHOT holds. `points.darker`: the light itself is darker now than it was, and than its shot. In the steps of the finished picture, read off `finished` round
    the light, or without one in the root of light. And of a speck of one to three px across, whose level is mostly that of its ground: under half of its height is left, of the old one and of the shot's,
    two planes that follow each other hold it, by its brightest px or by its mean, and its own px went down and not only the ring came up."""
    on = cv2.dilate((laid > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    was = points.root(before)
    is_ = points.root(light)
    at, a, b = points.fell(was, is_, on, points.LEAST, points.DIMMED)
    had, now, sure, doubt, others = points.height(was), points.height(is_), [], [], 0
    small = points.specks(was, is_, on, points.TIPS * points.LEAST, points.GONE, points.BROAD)
    at = at.tolist() + [list(q[:3]) for q in small if not any(q[2] == c and abs(q[0] - i) <= 2 and abs(q[1] - j) <= 2 for i, j, c in at)]
    of = lambda i, j, c: next((q for q in small if q[2] == c and abs(q[0] - i) <= 2 and abs(q[1] - j) <= 2), None)
    for (i, j, c), (told, *_, (tip1, tip2, tips, grain, levels)) in zip(at, points.asked(w, at, was, other=is_)):
        speck = of(i, j, c)
        k = points.holds(tips, grain) if speck and speck[5] and told else None
        if k is None or abs(told[0] - k) > points.AGREE or not .7 < tips[k] / tip1 < 1.5:       # a px that the next plane has blurred is seen there by its mean
            k = told[0] if speck and speck[5] and told and told[2] and .7 < told[1] / max(a[i, j, c], 1e-6) < 1.5 else None
        if k is not None and points.gone(tip1, tip2, tips[k], float(points.patch(was[..., c], i, j, 1).max() - points.patch(is_[..., c], i, j, 1).max())):
            sure.append(points.Light(*w.where(i, j), points.COLOURS[c], *(round(float(v), 2) for v in (tip1, tip2)), w.numbers[k], round(float(tips[k]), 2), True, small=True))
            continue
        if told is None or b[i, j, c] >= points.DIMMED * told[1]:
            others += told is None
            continue
        k, high, itself = told
        # A ring round a glint is a thing in some plane too. Where the glint is sharp now it stands in the ring's place, higher than it and than all that was there.
        round_ = np.s_[max(i - 3, 0):i + 4, max(j - 3, 0):j + 4, c]
        itself &= .7 < high / a[i, j, c] < 1.5 and now[round_].max() <= max(high, had[round_].max())
        one = points.Light(*w.where(i, j), points.COLOURS[c], *(round(float(v), 2) for v in (a[i, j, c], b[i, j, c])), w.numbers[k], round(high, 2), itself)
        three = [float(points.level(points.patch(v[..., c], i, j))) for v in (was, is_)] + [float(levels[k])]
        if finished is not None:
            rows, cols = (slice(max(q - ABOUT, 0), min(q + ABOUT + 1, n)) for q, n in zip((i, j), w.shape))
            x, y = (at - its for at, its in zip(w.where(rows.start, cols.start), finished.corner))
            fit = points.steps(was[rows, cols, c], finished.cut(np.s_[y:y + rows.stop - rows.start, x:x + cols.stop - cols.start])[..., c])
            three = [fit(v) for v in three]
        (sure if itself and points.darker(*three, points.KEEPS if finished is not None else points.ROOT_KEEPS) else doubt).append(one)
    return sure, doubt, others


def _spared(w, inside, boxes, before, light, laid, give, finished=None):
    """A mended merge once more, with what the mend took of another depth given back, and the lists of the small lights: (light, laid, spared, dimmed, how many others
    fell, how many cells of drawing are lost that were not). Not `give`: somebody named the planes, and nothing is given back."""
    from .grid import CELL, Grid
    v, at = _part(w, boxes)
    if hasattr(inside, 'spared'):
        grid, v, at = inside, w, np.s_[0:w.shape[0], 0:w.shape[1]]
    elif min(v.shape) >= 2 * CELL:
        grid = Grid(v, before[at], CELL, 0)
    else:
        grid = None
    light, laid, lost = light.copy(), laid.copy(), 0
    if grid is not None and give:
        light[at], laid[at] = grid.spared(v, before[at], light[at], laid[at])
    spared = []
    v, at = _part(w, boxes)
    for _ in range(3 if give else 1):                                           # what was given back may itself lay an edge over a light beside it
        sure, dimmed, others = _took(v, before[at], light[at], laid[at], finished)
        if not give:
            break
        mine = [s for s in sure if s[:3] not in {q[:3] for q in spared}]
        if not mine:
            break
        spared += mine
        for s in mine:
            i, j = s.y - w.where(0, 0)[1], s.x - w.where(0, 0)[0]
            c = tuple(slice(max(q - SPARED - 2, 0), q + SPARED + 3) for q in (i, j))
            m = disc(w, s.x, s.y, SPARED, tuple(slice(q.start, min(q.stop, n)) for q, n in zip(c, w.shape)))
            light[c] += m[..., None] * (before[c] - light[c])
            laid[c] *= 1 - m
    dimmed = sure + dimmed
    if grid is not None and not give:
        had = {c[:2] for c in grid.cells}
        g = Grid(v, light[at], grid.cell, 0)
        lost = sum(c[:2] not in had for c in g.cells)
    return light, laid, spared, dimmed, others, lost


def _says(a, give, by_steps=False):
    """What a mend gave back and what it dimmed, in lines for the print."""
    one = lambda s: f'{s.x}, {s.y} {s.colour} ({s.before:g}, else {s.after:g}; plane {s.plane}: {s.shot:g})'
    some = lambda q: '; '.join(map(one, q[:6])) + (f'; and {len(q) - 6} more' if len(q) > 6 else '')
    many = lambda q, words, word: f'{len(q)} small light{"s" * (len(q) > 1)} {words if len(q) > 1 else word}'
    out = []
    if a.spared:
        out.append(many(a.spared, 'in its places are', 'in its places is') + f' sharp at another depth and kept the light from before, .spared: {some(a.spared)}.')
    if give and (a.spared or a.dimmed):
        out.append('Given back is what its own shot holds and the mend made darker by a fifth, ' + ('in steps read off the finished picture that you gave' if by_steps else
                   'taken as .87 of the root of light, for no finished picture was given: in the brightest light too much, in the dark too little') + ', or a speck of one to three px across that is all but gone.')
    sure, doubt = [s for s in a.dimmed if s.sure], [s for s in a.dimmed if not s.sure]
    if sure:
        out.append(many(sure, 'that are sharp at another depth stand lower now', 'that is sharp at another depth stands lower now') + (
            ', for you named the planes' if not give else ' over what lies round, and nothing was given back: by themselves they are hardly darker, or their shot is no brighter')
            + f', .dimmed: {some(sure)}.')
    if doubt:
        out.append(many(doubt, 'more stand', 'more stands') + f' lower now, and may be a piece of a blurred glint or a thing: look, .dimmed: {some(doubt)}.')
    if a.others:
        out.append(f'{a.others} other{"s" * (a.others > 1)} fell that no plane shows: pieces of smears, or grain.')
    if a.taken:
        out.append(f'{a.taken} cells of 16 px lost drawing that the merge had held: you named the planes, and nothing was given back.')
    return out


class Nears(list):
    """The places of a mend, a `Near` each. `laid`: the mask that the mend used, [i, j] over the window's place. A mend may end past its r, or inside it: so what is
    laid elsewhere by these takes the mask, and a part of the list, which has none, is refused there."""

    def __init__(self, some, laid):
        super().__init__(some)
        self.laid = laid


def masked(inside):
    """The mask of what somebody gave as places, where it has one: the answer of fold(w, inside=...), its .near, or what sharpest(w, at=[...], into=...) gave. None for circles."""
    laid = getattr(inside, 'laid', None)
    if isinstance(laid, np.ndarray):
        return laid
    if isinstance(inside, Near) or isinstance(inside, (list, tuple)) and any(isinstance(q, Near) for q in inside):
        raise ValueError('a part of .near has no mask, and a mend may end up to 16 px past its r: a circle of r would cut it there. Give the answer of fold itself, '
                         'a.laid, or a mask of your own; or (x, y, r) if you mean the circle')
    return None


def folded(w, recipe, inside, planes, into, how, finished=None):
    """fold(w, recipe, inside=..., planes=..., into=...): see its page."""
    from . import _same_place, _spans, fold
    some, mask = places(w, inside)
    room = ROOM if hasattr(inside, 'spared') else 0                             # a place of your own ends where you said
    if mask is None:
        cuts = [(at := _box(w, x, y, r + room), disc(w, x, y, r, at)) for x, y, r, _ in some]
    else:
        i, j = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
        at = tuple(slice(max(int(v[0]) - RIM, 0), min(int(v[-1]) + RIM + 1, n)) for v, n in zip((i, j), w.shape))
        some, cuts = [(*w.where((i[0] + i[-1]) / 2, (j[0] + j[-1]) / 2), max(np.ptp(i), np.ptp(j)) / 2, None)], [(at, mask[at])]
    named = None if planes is None else sorted({planes} if isinstance(planes, (int, np.integer)) else set(planes))
    want, found = [], [q for q in range(len(some)) if named is None]
    known = [None if p[3] is None else min(w.numbers.index(p[3]), len(w.numbers) - 2) for p in some]
    told = dict(zip(found, sharp(w, [cuts[q] for q in found], [known[q] for q in found]))) if found else {}
    for q, (x, y, r, plane) in enumerate(some):
        if named is not None:
            want.append(Near(x, y, r, tuple(named), None, True))
        else:
            a, b, best, sure = run(told[q], known[q])
            want.append(Near(x, y, r, tuple(w.numbers[a:b + 1]), w.numbers[best], sure))
    want = _fewer(want, w.numbers)
    base = fold(w, recipe, **how) if into is None else into
    _same_place(w, base)
    before = np.asarray(getattr(base, 'light', base), np.float32)
    if before.shape != (*w.shape, 3):
        raise ValueError(f'into= is a merge over the place of this window, {(*w.shape, 3)}, and this is {before.shape}')
    light, laid, first = before.copy(), np.zeros(w.shape, np.float32), None
    x0, y0 = w.where(0, 0)
    depth = np.full(w.shape, np.inf, np.float32)                                # how far a pixel lies inside the place that it is deepest in
    if mask is None:
        off = [np.float32(np.hypot(i + y0 - n.y, j + x0 - n.x) - n.r) for n, (at, _) in zip(want, cuts) for i, j in [np.mgrid[at]]]
        for (at, _), d in zip(cuts, off):
            np.minimum(depth[at], d, out=depth[at])
    for group in sorted({n.planes for n in want}):
        one = fold(w, recipe, planes=group, **how)
        first = first or one
        for q, (n, (at, m)) in enumerate(zip(want, cuts)):
            if n.planes == group:
                if mask is None:                                                # where two places overlap, the one that a pixel lies deeper in has it
                    corner = w.where(at[0].start, at[1].start)
                    line = way(n.x, n.y, n.r, before[at], one.light[at], corner, room)
                    m, want[q] = edge(m, n.x, n.y, n.r, before[at], one.light[at], corner, line), n._replace(cut=cut(*line))
                    m = m * np.clip(1 - (off[q] - depth[at]) / 2, 0, 1)
                light[at] += m[..., None] * (one.light[at] - light[at])
                np.maximum(laid[at], m, out=laid[at])
    give = named is None
    light, laid, *told = _spared(w, inside, [at for at, _ in cuts], before, light, laid, give, finished)
    a = first
    a.light, a.laid, a.near, a.before = light, laid, Nears(want, laid), before
    a.near._place_of = a._place_of
    a.spared, a.dimmed, a.others, a.taken = told
    a._took = _says(a, give, finished is not None)
    ends = [n for n in want if n.cut]
    if ends:
        a._took.append(f'{len(ends)} of its {len(want)} places {"end" if len(ends) > 1 else "ends"} in the middle of something, .near[k].cut: ' + '; '.join(
            f'{n.x:g}, {n.y:g} {n.cut}' for n in sorted(ends, key=lambda n: -int(n.cut.split(" %")[0].split()[-1]))[:6]) + '. Look there, and take a larger place or a mask.')
    a.chosen = a.winner = a.sure = a.equal = None                              # those were of one merge of a few planes
    a._numbers = a.numbers = list(getattr(base, 'numbers', None) or w.numbers)
    a._of, a._plain = len(w.numbers), None
    whose = getattr(base, '_merged', 'merge that was handed in')
    a._how = ''
    a._whose = f'{whose}, and in {len(want)} place{"s" * (len(want) > 1)} of its own planes alone ({", ".join(_spans(n.planes) for n in want[:4])}' + (
        ' and so on' if len(want) > 4 else '') + '), ' + ', '.join(MARKS)
    a.warnings = list(dict.fromkeys([*getattr(base, 'warnings', []), *a.warnings]))
    a.rule = getattr(base, 'rule', None)
    return a

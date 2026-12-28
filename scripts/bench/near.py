"""near: inside a named part of a window, a merge of the planes that are sharp there and of no others.

A torn glint, or a hair that the whole merge wiped away, stands whole in a few planes that follow each other. `fold(w, inside=...)`
finds those, has the engine merge them alone, and lays that merge into the whole one with a narrow soft edge. The rule that a merge by the
single sharpest plane is no way to merge (rule 4 of the engineering ledger) binds the engine: this is for one place of one photograph, by
the engine's own fold with its noise gate, and it says so in its words."""
import collections

import cv2
import numpy as np

from .drawing import ALIKE, FALLS, FAR, FLOOR, _band, _blur

HOLDS = .9                      # a plane belongs where it draws so much of what the two sharpest share, or more: then their merge does too
LEAST, MOST = 3, 9              # planes that are merged for one place
ASIDE = MOST // 2               # so many planes to each side of the sharpest are looked at
RIM = 12                        # pixels read round a place, for the blurs
YIELD = .7, 12                  # the edge may lie so far inside r: at this share of it, and at most so many pixels
WIDE = 200                      # pixels: a larger radius is refused, for no few planes are sharp all over so large a place

MARKS = 'for this photograph only', 'not timed', 'not cleared'                  # what a merge with inside= says wherever it goes

Near = collections.namedtuple('Near', 'x y r planes best sure')
Near.__doc__ = """A place that was merged of its own planes: x, y and r, `planes`, the numbers of the stack that were merged there,
`best`, the sharpest pair's first, None where you named them, and `sure`, whether that pair stands out as something that is sharp does; True too where you
named the plane, for then nobody asked."""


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
    some = [some] if some and np.ndim(some[0]) == 0 else some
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


def edge(m, x, y, r, before, after, corner):
    """The place's mask again, its edge moved inwards to where the two merges differ least: a line round the middle, found in one go."""
    inner = max(YIELD[0] * r, r - YIELD[1])
    n, at = int(np.ceil(2 * np.pi * r)), np.arange(inner, r - .99, .5, np.float32)
    if len(at) < 2:
        return m
    a = np.arange(n) * 2 * np.pi / n
    i, j = y - corner[1], x - corner[0]
    off = np.abs(after - before).sum(-1) / (np.maximum(_blur((before + after).sum(-1) / 2, 3.), 0) + 3 * FLOOR)
    cost = cv2.remap(_blur(off, .7), (j + np.cos(a)[:, None] * at).astype(np.float32), (i + np.sin(a)[:, None] * at).astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) + 1e-3
    best, came = np.zeros(len(at)), []
    for row in np.concatenate([cost, cost, cost]):                              # thrice round, and the middle one is kept: so it closes
        three = np.stack([np.r_[np.inf, best[:-1]] + 1e-3, best, np.r_[best[1:], np.inf] + 1e-3])
        came.append(three.argmin(0) - 1)
        best = three.min(0) + row
    k, path = int(best.argmin()), []
    for back in came[::-1]:
        path.append(k)
        k += back[k]
    radius = _blur(np.float32(at[path[::-1]])[None], 1.)[0, n:2 * n]
    p, q = np.indices(m.shape)
    p, q = p - i, q - j
    far = np.interp(np.arctan2(p, q) % (2 * np.pi), np.r_[a, 2 * np.pi], np.r_[radius, radius[0]])
    return np.clip((far - np.hypot(p, q)) / 2 + .5, 0, 1).astype(np.float32)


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


def folded(w, recipe, inside, planes, into, how):
    """fold(w, recipe, inside=..., planes=..., into=...): see its page."""
    from . import _same_place, _spans, fold
    some, mask = places(w, inside)
    if mask is None:
        cuts = [(at := _box(w, x, y, r), disc(w, x, y, r, at)) for x, y, r, _ in some]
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
                    m = edge(m, n.x, n.y, n.r, before[at], one.light[at], w.where(at[0].start, at[1].start))
                    m = m * np.clip(1 - (off[q] - depth[at]) / 2, 0, 1)
                light[at] += m[..., None] * (one.light[at] - light[at])
                np.maximum(laid[at], m, out=laid[at])
    if hasattr(inside, 'spared'):
        light, laid = inside.spared(w, before, light, laid)
    a = first
    a.light, a.laid, a.near = light, laid, want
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

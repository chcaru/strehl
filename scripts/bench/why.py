"""w.why(x, y): one pixel of the merge in words, from the shots to the last clamp of the merge."""
import numpy as np

from .detail import band, expected, steady
from .help import call

REACH = 12                      # pixels round the place in which a plane's fine detail is measured
SPREAD = 0.2                    # by how much noise alone spreads that measure, as a logarithm: 0.12, and room
BESIDE = 0.2                    # a second hill of planes is told of when it is this high beside the first


def fine(light, variance, at):
    """The fine detail of one plane round the row and column `at`, over its own noise, whose `variance`
    the merge knows: how much the light changes in the direction in which it changes least, and in the
    one in which it changes most. Grain changes in both. The rim of a blurred glint changes in one,
    however bright it is, and so does a hair."""
    r = REACH + 10                                      # the blurs' own reach, and the slope's
    top, left = (max(q - r, 0) for q in at)
    cut = np.s_[top:at[0] + r + 1, left:at[1] + r + 1]
    near = light[cut]
    i, j = at[0] - top, at[1] - left
    here = np.s_[max(i - REACH, 0):i + REACH + 1, max(j - REACH, 0):j + REACH + 1]
    down, across = (slope[here] for slope in np.gradient(band(steady(near))))
    a, b, c = (down * down).mean(), (across * across).mean(), (down * across).mean()
    half = np.hypot((a - b) / 2, c)
    # `steady` made a variance of 1 of the noise that a shot of this light has; this plane's is so many times that.
    noise = max(float(np.median(variance[cut][here] / expected(near[here]))), 1e-9)
    return ((a + b) / 2 - half) / noise, ((a + b) / 2 + half) / noise


class Sharp:
    """Which plane is the sharp one at a place, out of `fine` of each. `plane` is its number, None where
    no plane stands out of the noise; `one_way` whether its detail runs one way only, as a hair or an
    edge; `beside` another plane with a hill of its own, or None; `detail[k]` what was compared."""

    def __init__(self, measured, numbers):
        measured = np.array(measured)
        # Of many planes of noise the highest stands further out than of few, so the line grows with them.
        line = np.exp(SPREAD * (np.sqrt(2 * np.log(len(measured))) + 1))
        clear = [d.max() > line * np.median(d) for d in measured.T]
        self.one_way = bool(clear[1] and not clear[0])
        self.detail = measured[:, 1 if self.one_way else 0]
        best = int(self.detail.argmax())
        self.plane = numbers[best] if any(clear) else None
        edge = measured[:, 1]
        other = [k for k in range(len(edge)) if edge[k] > max(BESIDE * edge.max(), line * np.median(edge))
                 and edge[min(k, best):max(k, best) + 1].min() < 0.5 * min(edge[k], edge[best])]
        self.beside = numbers[max(other, key=lambda k: edge[k])] if other and any(clear) else None


def written(folded, plain):
    """Who wrote each value: an index into `Folded.WRITERS`, [i, j, colour]. `plain` is the same fold
    without its clamp, which is the merge's last step: where the two differ the clamp wrote."""
    chose = np.zeros(folded.light.shape[:2], bool)
    for judged in folded.chosen:
        if judged is not None:
            chose |= judged >= 0.5
    if folded.light.ndim == 3:
        chose = chose[..., None]
    out = np.where(np.broadcast_to(chose, folded.light.shape), 0, 1).astype(np.uint8)
    out[folded.light > plain.light] = 2
    out[folded.light < plain.light] = 3
    return out


def clamped_to(folded, planes, numbers):
    """The plane whose value the clamp wrote, [i, j, colour]: the darkest or the brightest there, the
    first where several hold it; -1 where no clamp acted."""
    by = folded.written_by
    out = np.full(by.shape, -1, np.int32)
    low, high = np.full(by.shape, np.inf, np.float32), np.full(by.shape, -np.inf, np.float32)
    for k, number in enumerate(numbers):
        p = planes[k]
        darker, brighter = p < low, p > high
        out[darker & (by == 2)] = number
        out[brighter & (by == 3)] = number
        low, high = np.where(darker, p, low), np.where(brighter, p, high)
    return out


@call
def written_by(a):
    """Names who wrote each value of a merge: its weights, an average, or its last clamp.

    When: It looks painted there. Did the merge find that light, or did its last clamp write it?
    Changes: nothing. It never asks.
    Group: See
    Asked as: who wrote it, painted, flat fill, clamp, clamped, darkest plane, brightest plane, cut off, limited, moved by
        the clamp, by how much, average of all
    Arguments:
        a (a merge that was folded): what `fold` gave, with nothing left out.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
        a = fold(w)
        who = written_by(a)
        low = who == 2                                   # what the lower clamp wrote
        print(low.mean(), numpy.median(a.moved[low]))    # its share, and how far it moved those values, sensor steps
        numpy.hstack([(who == k).astype(float) for k in range(4)])       # white where each of the four wrote,
                                                         # a colour where it wrote only some colours
    Gives: an array of the shape of a.light, the same as a.written_by, a number for each value: 0 the weights; 1 the
        average of all planes, where at no size of detail planes were chosen; 2 the lower clamp, which wrote
        the darkest plane's value; 3 the upper clamp, which wrote the brightest's. a.WRITERS holds these names.
        a.moved is how far the clamp moved each value, in sensor steps: over 0 where it lifted, under 0 where it
        lowered, 0 where it did nothing. a.clamped_to is the plane of the stack whose value it wrote, the first
        where several hold it, -1 where it did nothing. Where the clamp wrote, the number hides who made the sum
        under it: a.chosen tells.
    Costs: at the first asking, one more fold of the window, without the clamp; a.moved uses the same one.
        a.clamped_to also reads every plane, once. It does not take this PC's lock, as `fold` does not.
    Cannot: say that a value is wrong. In 800 x 800 pixels of a beetle the lower clamp wrote 47 % of all values, so
        look at a.moved too, and compare with skin that is good. It is refused for a merge with a part left out,
        and under any STREHL_HULL but input-range, where the clamp is not the merge's last step: fold(w, recipe)
        without that switch can be asked. Where planes might be chosen and none had any weight it says 0, though the
        light there is an average too: why(w, x, y) sees that, one pixel at a time. Nor was a.moved ever
        compared with a whole render: w.worst compares after the clamp.
    Near: fold, why, window
    """
    return a.written_by


@call
def why(w, x, y, recipe=None, *, filled_by=None):
    """Tells one pixel of the merge in words: the top plane at each size, and the last clamp.

    When: This pixel is wrong. Which planes did the merge take it from, and did the clamp write it?
    Changes: nothing. It never asks.
    Group: See
    Asked as: why is this pixel, explain, story of a pixel, which planes were used, which planes went into it, where does
        this light come from, wrong plane, weights, share, who won, reason, why is a glint torn, why is there a hole
    Arguments:
        w (a window): what `window` gave.
        x (pixels): across, in the full-size picture standing upright.
        y (pixels): down, in the same picture.
        recipe (engine switches, {name: value}): tells the merge under these, the whole list, as `fold` takes it.
            Without one, those that the window was filled under.
        filled_by (a build's name): tells a window that another build filled, for a look only: w.build is its name.
            Without it such a window is refused.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        x, y = m.places['pit']                           # a pit beside a bright mirror
        w = window(m.stack, at=(x, y), size=200, store=m.store)
        told = why(w, x, y)                              # w.why(x, y) is the same
        print(told)
        numpy.hstack([w.planes[w.numbers.index(told.sharpest)], w.whole])       # the plane it names, and the merge
    Gives: words, when it is printed. For each size of detail .took holds (size in pixels, the plane with the most
        weight or -1 where none had any, its share of the weight, whether planes were chosen or all averaged). The last
        size holds all that is larger. For each colour .writer names who wrote the value, .moved how far the clamp
        moved it, in sensor steps, and .clamped_to the plane whose value that is, the first where several hold it, None
        where no clamp acted. .light is the merge there and .values[n] is the light of plane .numbers[n].
        Sizes, weights and clamp are what the engine did. Only the sharp plane is a guess: .sharpest is the plane
        with the most fine detail within 12 pixels, None where no plane is clearly sharp; .beside is another plane
        with a hill of detail of its own, or None; .one_way is True where the detail runs one way only.
        .recipe is the switches it is told under. Where they are not those of the fill, print says which differ.
    Costs: at the first asking of a window, two folds on the processor, and again whenever the recipe is
        another than the last; every asking reads each plane once. For 131 planes at size 800 it held about
        13 GB of memory. It does not take this PC's lock, as `fold` does not.
    Cannot: know that the sharp plane is missing. Look at the plane it names before you trust the distances from it.
        Nor tell what came after the merge: the glint layer, the restoration, the tone. A pixel outside the place is
        refused; w.wide holds what was kept round it. A window that another build filled is refused without
        filled_by=w.build; what it tells then is this build's merge of the other's planes.
    Near: window, by_size, written_by, along, lost
    """
    from . import NotTold, fold
    left, top = w.where(0, 0)
    i, j = int(round(y)) - top, int(round(x)) - left
    if not (0 <= i < w.shape[0] and 0 <= j < w.shape[1]):
        raise ValueError(f'{x}, {y} is outside this window, which begins at {left}, {top} and is '
                         f'{w.shape[1]} x {w.shape[0]} pixels: open one there, window(stack, at=({x}, {y}))')
    asked = (None if recipe is None or recipe == w.recipe else dict(recipe)), filled_by
    if w._told is None or w._told_for != asked:
        w._told = None                                  # one merge at a time: each holds much memory
        a = fold(w, recipe, on='processor', filled_by=filled_by)
        try:
            w._told = a, a.written_by, a.moved
        except NotTold:
            w._told = a, None, None
        w._told_for = asked
    a, writers, moved = w._told
    values, measured = [], []
    for k in range(len(w.planes)):
        p, variance = w._both(k)
        values.append(np.atleast_1d(p[i, j]))
        measured.append(fine(p if p.ndim == 2 else p[..., 1], variance, (i, j)))
    return Why(w, a, (int(round(x)), int(round(y))), (i, j), np.array(values), Sharp(measured, w.numbers),
               None if writers is None else np.atleast_1d(writers[i, j]),
               None if moved is None else np.atleast_1d(moved[i, j]), recipe)


def _numbers(values):
    """Light in DN, a number a colour; under 1 DN it takes two places to tell it from nothing."""
    return ', '.join(f'{v:.1f}' if abs(v) >= 1 or v == 0 else f'{v:.2f}' for v in values)


def _differ(now, then):
    """In which switches the recipe `now` is not `then`, in words. One that a recipe does not name stands at the
    engine's default."""
    return ', '.join([f'{n}={v}' for n, v in now.items() if then.get(n) != v]
                     + [f'{n} at its default' for n in then if n not in now])


class Why:
    """Why the merge made a pixel what it is. Print it. `light` is the merge there and `values[k]` plane
    k's own light, in DN, a number a colour. `detail[k]` is how much fine detail plane k has within 12
    pixels, and `sharpest` the plane of the stack with the most: None where none is clearly sharp.
    `beside` is another plane that is sharp there too, or holds the blurred rim of something bright.
    `took` lists (size in pixels, plane with the most weight or -1, its share, whether planes were chosen
    there or all averaged). `at` is the pixel, `numbers` the planes of the stack in the order of `values`;
    `one_way` says that the detail of the sharpest plane runs one way only. For each colour `writer`
    says who wrote the value, `moved` how many DN the clamp moved it, and `clamped_to` the plane whose value
    that is, the first where several hold it, None where no clamp acted. `recipe` is the engine switches that
    the merge was made under."""

    def __init__(self, w, a, at, ij, values, sharp, writer, moved, recipe=None):
        self.at, self.values, self.detail = at, values, sharp.detail
        self.light = np.atleast_1d(a.light[ij])
        self.sharpest, self.beside, self.one_way = sharp.plane, sharp.beside, sharp.one_way
        self.took = []
        for k, size in enumerate(w.sizes):
            chosen = a.chosen[k] if k < len(a.chosen) else None
            self.took.append((size, int(a.winner[k][ij]), float(a.sure[k][ij]),
                              None if chosen is None else bool(chosen[ij] >= 0.5)))
        if writer is not None and not any(chosen and plane >= 0 for _, plane, _, chosen in self.took):
            writer = [1 if c == 0 else c for c in writer]           # planes might be chosen, and none had any weight
        self.writer = None if writer is None else [a.WRITERS[c] for c in writer]
        self.moved = moved
        self.numbers = w.numbers
        low, high = values.argmin(0), values.argmax(0)
        self.clamped_to = None if writer is None else [
            w.numbers[low[c]] if n == 2 else w.numbers[high[c]] if n == 3 else None for c, n in enumerate(writer)]
        self.recipe = dict(w.recipe if recipe is None else recipe)
        self._other = _differ(self.recipe, w.recipe)
        self._look = not a.same_build
        self._hull = a._hull
        self._fill = w._told_of_the_fill() if w.refused != [] or w.warnings else []

    def _sharp(self):
        """What is said of the sharp plane."""
        if self.sharpest is None:
            return [f'At {self.at[0]}, {self.at[1]} no plane is clearly sharp here: none has more fine '
                    'detail than the noise of so many planes can feign.']
        out = [f'At {self.at[0]}, {self.at[1]} the finest detail is in plane {self.sharpest}.']
        if self.one_way:
            out.append('It runs one way only: a hair or an edge in focus, or the blurred rim of something '
                       'bright. Look.')
        if self.beside is not None:
            out.append(f'Plane {self.beside} has a hill of detail of its own: another surface, or the '
                       'blurred rim of something bright. Look at both planes before you trust the first.')
        return out

    def _clamps(self):
        """Who wrote the value."""
        if self.writer is None:
            return ['Who wrote the value cannot be told: this merge was made under '
                    f'STREHL_HULL={self._hull}.']
        out = []
        names = ('red', 'green', 'blue') if len(self.writer) == 3 else ('its colour',)
        for writer in dict.fromkeys(self.writer):
            mine = [c for c, one in enumerate(self.writer) if one == writer]
            which = 'every colour' if len(mine) == 3 else ' and '.join(names[c] for c in mine)
            if writer not in ('the lower clamp', 'the upper clamp'):
                out.append(f'In {which} no clamp acted: {writer} wrote the value.')
                continue
            fell, end = ('fell', 'darkest') if writer == 'the lower clamp' else ('rose', 'brightest')
            planes = [str(self.clamped_to[c]) for c in mine]
            planes = (f'the {end}, plane {planes[0]}.' if len(set(planes)) == 1 else
                      f'the {end} of each, planes {", ".join(planes[:-1])} and {planes[-1]}.')
            out.append(f'In {which} the sum of these {fell} {_numbers(np.abs(self.moved[mine]))} DN '
                       f'{"below" if fell == "fell" else "above"} every plane, so {writer} wrote the value of '
                       + planes)
        return out

    def __str__(self):
        out = self._sharp()
        if self._other:
            out.append(f'The merge is told under other switches than the window was filled with: {self._other}.')
        if self._look:
            out.append('For a look only: another build filled this window.')
        # Sizes that did the same are told together.
        runs = []
        for size, plane, share, chosen in self.took:
            kind = 'base' if chosen is None else 'averaged' if not chosen else 'none' if plane < 0 else 'chosen'
            if runs and runs[-1][0] == kind and (kind != 'chosen' or runs[-1][1] == plane):
                runs[-1][2].append(size)
                runs[-1][3].append(share)
            else:
                runs.append((kind, plane, [size], [share]))
        for kind, plane, sizes, shares in runs:
            if sizes[-1] == self.took[-1][0]:           # the last size holds all that is larger
                what = f'Detail larger than {sizes[0] // 2} px' if len(sizes) == 1 else f'Detail of {sizes[0]} px and larger'
            else:
                what = 'Detail of ' + (f'{sizes[0]} px' if len(sizes) == 1 else f'{sizes[0]} to {sizes[-1]} px')
            if kind == 'averaged':
                out.append(f'{what}: no plane stood out, so all were averaged.')
            elif kind == 'none':
                out.append(f'{what}: no plane had any weight, so all were averaged.')
            elif kind == 'base':
                out.append(f'What is larger than {sizes[0] // 2} px: a mean of all planes, by weight.')
            else:
                off = None if self.sharpest is None else abs(plane - self.sharpest)
                far = ('' if off is None else ', the sharp one' if off == 0 else
                       f', {off} plane{"s" * (off > 1)} from the sharp one')
                share = (f'{shares[0]:.0%}' if len(shares) == 1 or round(100 * min(shares)) == round(100 * max(shares))
                         else f'{min(shares):.0%} to {max(shares):.0%}')
                out.append(f'{what}: most from plane {plane}{far}, with {share} of the weight.')
        out += self._clamps()
        out.append(f'The merge: {_numbers(self.light)} DN.')
        if self.sharpest is not None:
            out[-1] += f' The sharp plane: {_numbers(self.values[self.numbers.index(self.sharpest)])} DN.'
        out += self._fill
        out.append('What came after the merge (glints, restoration, Develop) is not told here yet.')
        return '\n'.join(out)

    __repr__ = __str__

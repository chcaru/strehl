"""by_size(w, at, size): a piece of the merge taken apart into its sizes of detail."""
import numpy as np

from .help import call


class BySize:
    """A piece of the merge, size of detail by size. Print it. `sizes[s]` is size s in pixels, the last one
    holding all that is larger too. `light[s]`, [i, j, red green blue], is what that size puts into the sum,
    in sensor steps (DN): added up they are the `total`, the sum before the last clamp. `parts[s]` says for
    every plane, in the order of `numbers`, how much of size s it gave, 1 in all, the averaged samples
    counted in; `took[s]` lists the first few as (plane of the stack, its part), and `together[s]` is what
    those hold in all. `chosen[s]` is how far planes were chosen there and not averaged, 0 to 1, None
    without the gate. `low` and `high` are the darkest and the brightest plane, `final` the merge after the
    clamp. `where` is the piece, (x, y, width, height). With a plane to compare, `plane` is its number,
    `beside[s]` its own light at that size, and `kept[s]` how much of its pattern the merge holds: 1 all, 0
    none, over 1 too strong, under 0 upside down; without one they are None."""

    def __init__(self, a, at, size, first, plane):
        from . import _picture
        w, m = a._w, a._m
        self.sizes, self.numbers = w.sizes, w.numbers
        left, top = w.where(0, 0)
        if at is None:
            i, j, h, v = 0, 0, *w.shape
        else:
            h = v = int(size or 32)
            i, j = int(round(at[1])) - top - h // 2, int(round(at[0])) - left - v // 2
        if i < 0 or j < 0 or i + h > w.shape[0] or j + v > w.shape[1] or min(h, v) < 1:
            raise ValueError(f'the piece reaches outside the place, which begins at {left}, {top} and is '
                             f'{w.shape[1]} x {w.shape[0]} pixels')
        self.where = left + j, top + i, v, h
        cut = np.s_[i:i + h, j:j + v]

        def alone(levels, s):
            """What one size puts into the sum, over the piece: the sum is linear."""
            one = [lv if k == s else np.zeros_like(lv) for k, lv in enumerate(levels)]
            return np.array(w._stand(_picture(w, m.total(one)))[cut])

        every = range(len(self.sizes))
        self.light = [alone(a._levels, s) for s in every]
        self.total, self.low, self.high, self.final = (np.array(v[cut]) for v in (a.total, a.low, a.high, a.light))
        self.parts, self.took, self.together, self.chosen = [], [], [], []
        for s in every:
            x, y = a._sizes.at(s)
            near = [np.flatnonzero((c >= lo - 0.5) & (c < lo + n - 0.5)) for c, lo, n in
                    ((y[:, 0], self.where[1], h), (x[0], self.where[0], v))]
            near = [q if len(q) else [np.abs(c - lo - n / 2).argmin()] for q, c, lo, n in
                    zip(near, (y[:, 0], x[0]), self.where[1::-1], (h, v))]
            part, chosen = a._parts(s, np.ix_(*near))
            order = part.argsort()[::-1][:first]
            self.parts.append(part)
            self.took.append([(self.numbers[k], float(part[k])) for k in order])
            self.together.append(float(part[order].sum()))
            self.chosen.append(chosen)
        self.plane, self.beside, self.kept = plane, None, None
        if plane is not None:
            from .replay import differences, gaussian, lifted
            own = lifted(m.w._read(self.numbers.index(plane))[:-1])
            own = [np.array(q) for q in zip(*(differences(gaussian(site, m.bands)) for site in own))]
            self.beside = [alone(own, s) for s in every]
            self.kept = [_held(mine, its) for mine, its in zip(self.light, self.beside)]

    def __str__(self):
        x, y, v, h = self.where
        out = [f'{v} x {h} pixels from {x}, {y}. In sensor steps: red, green, blue on average, and the spread of green.',
               '     size            light it adds   spread  chosen  planes, and their part of that light']
        for s, size in enumerate(self.sizes):
            name = f'{size} px' if s + 1 < len(self.sizes) else 'larger'
            took = ', '.join(f'{p} {q:.0%}' for p, q in self.took[s])
            chosen = '   all' if self.chosen[s] is None else f'{self.chosen[s]:6.0%}'
            out.append(f'{name:>9}{_mean(self.light[s])} {_spread(self.light[s]):8.1f}  {chosen}  {took}: '
                       f'{self.together[s]:.0%}')
            if self.plane is not None:
                kept = '' if self.kept[s] is None else f'   of its pattern the merge holds {self.kept[s]:.2f}'
                out.append(f'{"":>9}{_mean(self.beside[s])} {_spread(self.beside[s]):8.1f}  is what plane {self.plane} has'
                           f'{kept}')
        moved = np.abs(self.final - self.total)
        out += [f'the sum  {_mean(self.total)} {_spread(self.total):8.1f}  before the clamp',
                f'darkest  {_mean(self.low)}           brightest{_mean(self.high)}',
                f'the merge{_mean(self.final)} {_spread(self.final):8.1f}']
        some = moved > 0.01
        out.append('The clamp did nothing here.' if not some.any() else
                   f'The clamp moved {some.mean():.0%} of the values, half of those by over {np.median(moved[some]):.1f}.')
        return '\n'.join(out)

    __repr__ = __str__


def _green(a):
    return a if a.ndim == 2 else a[..., 1]


def _spread(a):
    return float(_green(a).std())


def _mean(a):
    return ''.join(f'{v:9.1f}' for v in np.atleast_1d(a.reshape(-1, *a.shape[2:]).mean(0)))


def _held(mine, its):
    a, b = (_green(v) - _green(v).mean() for v in (mine, its))
    power = float((b * b).mean())
    return float((a * b).mean() / power) if power > 0 else None


@call
def by_size(w, at=None, size=None, *, plane=None, first=4, recipe=None, on='card', filled_by=None):
    """Takes a piece of the merge apart: at each size of detail, its light and its planes.

    When: This patch is flat or too dark. At which size of detail was the light lost, and which planes did
        it come from?
    Changes: nothing. It never asks.
    Group: See
    Asked as: which planes, weights, how much of the weight, at which size, coarse, fine, scale, level, frequency, sum before the
        clamp, below every plane, why is this patch dark, where does the light come from, area, region, take apart
    Arguments:
        w (a window, or a merge from `replay`): of a merge from replay it tells what your functions made.
        at (x, y in pixels): the middle of the piece, in the full-size picture standing upright. Without it,
            the whole place.
        size (pixels): the side of the piece; 32 where nothing is said. Take the piece no larger than the
            patch: a larger one tells of the skin round it. A pit some 18 px wide looked well at 32, and its
            fault showed at 12: measure the patch first, and ask at two sizes.
        plane (a plane of the stack): sets its own light beside that of the merge, size by size.
        first (a count): how many planes are named at each size.
        recipe (engine switches, {name: value}): as for `replay`, where w is a window.
        on ('card', 'processor' or 'both'): as for `replay`.
        filled_by (a build's name): as for `fold`, for a window that another build filled.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        x, y = m.places['pit']
        w = window(m.stack, at=(x, y), size=200, store=m.store)
        t = by_size(w, (x, y), 40, plane=m.sharp['pit'])  # the floor of a pit, beside the plane that is sharp there
        print(t)
        numpy.hstack([light - light.min() for light in t.light])        # what each size adds, from 2 px on
    Gives: a table, when it is printed: for each size of detail the light it adds, how far planes were
        chosen there and not averaged, the planes with the greatest part of it and what those hold together;
        then the sum before the clamp, the darkest and the brightest plane, and the merge. The same as
        arrays: .light, .took, .together, .total and more; help(t) says what each is. A part counts what an
        averaged sample takes from every plane, so it is smaller than the share of the weight that why(w, x,
        y) names. kept, with plane=: 1 says that the merge holds that plane's pattern at that size whole, 0
        that it holds none; over 1 it is too strong, under 0 upside down; a foreign pattern on top is not
        told.
    Costs: as `replay`, whose page has the figures: memory for all that the window kept, and two folds at the first asking of
        a window; then seconds. The folds do not take this PC's lock, as `fold` does not.
    Cannot: say which plane is right: name one that you have looked at, plane=. Near the edge of a piece a
        large size takes its light from far outside it: size 256 px reaches some 500 px. It tells the merge
        only, not the glint layer or the restoration. It is made in numpy, and refused where that is not the
        engine's merge to 0.02 sensor steps. A single pixel: why(w, x, y).
    Near: why, replay, written_by, fold
    """
    from .replay import Replayed, replay
    if isinstance(w, Replayed):
        if recipe is not None:
            raise ValueError('a merge from replay has its recipe already: leave recipe out')
        a = w
    else:
        a = replay(w, recipe, on=on, filled_by=filled_by)
    if plane is not None and plane not in a._w.numbers:
        raise ValueError(f'plane {plane} is not in this window: it holds {a._w.numbers[0]} to {a._w.numbers[-1]}')
    return BySize(a, at, size, first, plane)

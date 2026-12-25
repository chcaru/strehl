"""w.why(x, y): one pixel of the merge in words, from the shots to the last clamp of the merge."""
import numpy as np

from .detail import band, expected, steady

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
    """The plane whose value the clamp wrote, [i, j, colour]: the darkest or the brightest there; -1
    where no clamp acted."""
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


def why(w, x, y):
    """The story of the pixel (x, y), upright and full size, for `Window.why`."""
    from . import NotTold, fold
    left, top = w.where(0, 0)
    i, j = int(round(y)) - top, int(round(x)) - left
    if not (0 <= i < w.shape[0] and 0 <= j < w.shape[1]):
        raise ValueError(f'{x}, {y} is outside this window, which begins at {left}, {top} and is '
                         f'{w.shape[1]} x {w.shape[0]} pixels: open one there, window(stack, at=({x}, {y}))')
    if w._told is None:
        a = fold(w, on='processor')
        try:
            w._told = a, a.written_by, a.moved
        except NotTold:
            w._told = a, None, None
    a, writers, moved = w._told
    values, measured = [], []
    for k in range(len(w.planes)):
        p, variance = w._both(k)
        values.append(np.atleast_1d(p[i, j]))
        measured.append(fine(p if p.ndim == 2 else p[..., 1], variance, (i, j)))
    return Why(w, a, (int(round(x)), int(round(y))), (i, j), np.array(values), Sharp(measured, w.numbers),
               None if writers is None else np.atleast_1d(writers[i, j]),
               None if moved is None else np.atleast_1d(moved[i, j]))


def _numbers(values):
    """Light in DN, a number a colour; under 1 DN it takes two places to tell it from nothing."""
    return ', '.join(f'{v:.1f}' if abs(v) >= 1 or v == 0 else f'{v:.2f}' for v in values)


class Why:
    """Why the merge made a pixel what it is. Print it. `light` is the merge there and `values[k]` plane
    k's own light, in DN, a number a colour. `detail[k]` is how much fine detail plane k has within 12
    pixels, and `sharpest` the plane of the stack with the most: None where none is clearly sharp.
    `beside` is another plane that is sharp there too, or holds the blurred rim of something bright.
    `took` lists (size in pixels, plane with the most weight or -1, its share, whether planes were chosen
    there or all averaged). For each colour `writer` says who wrote the value, `moved` how many DN the
    clamp moved it, and `clamped_to` the plane whose value that is, or None."""

    def __init__(self, w, a, at, ij, values, sharp, writer, moved):
        self.at, self.values, self.detail = at, values, sharp.detail
        self.light = np.atleast_1d(a.light[ij])
        self.sharpest, self.beside, self.one_way = sharp.plane, sharp.beside, sharp.one_way
        self.took = []
        for k, size in enumerate(w.sizes):
            chosen = a.chosen[k] if k < len(a.chosen) else None
            self.took.append((size, int(a.winner[k][ij]), float(a.sure[k][ij]),
                              None if chosen is None else bool(chosen[ij] >= 0.5)))
        self.writer = None if writer is None else [a.WRITERS[c] for c in writer]
        self.moved = moved
        self.numbers = w.numbers
        low, high = values.argmin(0), values.argmax(0)
        self.clamped_to = None if writer is None else [
            w.numbers[low[c]] if n == 2 else w.numbers[high[c]] if n == 3 else None for c, n in enumerate(writer)]
        self._hull = a._hull
        self._fill = w._told_of_the_fill() if w.refused != [] else []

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
            return ['Who wrote the value cannot be told: this window was filled under '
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

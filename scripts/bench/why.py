"""w.why(x, y): one pixel of the merge in words, from the shots to the last clamp of the merge."""
import numpy as np

from .detail import band, steady

CLEAR = 1.5                     # the sharpest plane has this many times the detail of the middle one
REACH = 8                       # pixels round the place in which a plane's fine detail is measured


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


def why(w, x, y):
    """The story of the pixel (x, y), upright and full size, for `Window.why`."""
    from . import fold
    left, top = w.where(0, 0)
    i, j = int(round(y)) - top, int(round(x)) - left
    if not (0 <= i < w.shape[0] and 0 <= j < w.shape[1]):
        raise ValueError(f'{x}, {y} is outside this window, which begins at {left}, {top} and is '
                         f'{w.shape[1]} x {w.shape[0]} pixels: open one there, window(stack, at=({x}, {y}))')
    if w._told is None:
        a = fold(w, on='processor')
        w._told = a, a.written_by
    a, writers = w._told
    near = np.s_[max(i - 3 * REACH, 0):i + 3 * REACH + 1, max(j - 3 * REACH, 0):j + 3 * REACH + 1]
    values, detail = [], []
    for k in range(len(w.planes)):
        p = w.planes[k]
        values.append(np.atleast_1d(p[i, j]))
        light = p[near] if p.ndim == 2 else p[near][..., 1]
        d = band(steady(light))
        ii, jj = i - near[0].start, j - near[1].start
        d = d[max(ii - REACH, 0):ii + REACH + 1, max(jj - REACH, 0):jj + REACH + 1]
        detail.append(float(d.var()))
    return Why(w, a, (int(round(x)), int(round(y))), (i, j), np.array(values), np.array(detail),
               np.atleast_1d(writers[i, j]))


class Why:
    """Why the merge made a pixel what it is. Print it. `light` is the merge there and `values[k]` plane
    k's own light, in DN, a number a colour; `detail[k]` how much fine detail plane k has round it;
    `sharpest` the plane of the stack with the most, None where none stands out; `took` lists (size in pixels, plane with the most
    weight or -1, its share, whether planes were chosen there or all averaged); `writer` says for each
    colour who wrote the value."""

    def __init__(self, w, a, at, ij, values, detail, writer):
        self.at, self.values, self.detail = at, values, detail
        self.light = np.atleast_1d(a.light[ij])
        clear = detail.max() > CLEAR * np.median(detail)
        self.sharpest = w.numbers[int(np.argmax(detail))] if clear else None
        self.took = []
        for k, size in enumerate(w.sizes):
            chosen = a.chosen[k] if k < len(a.chosen) else None
            self.took.append((size, int(a.winner[k][ij]), float(a.sure[k][ij]),
                              None if chosen is None else bool(chosen[ij] >= 0.5)))
        self.writer = [a.WRITERS[c] for c in writer]
        self.numbers = w.numbers
        self._fill = w._told_of_the_fill() if w.refused != [] else []

    def __str__(self):
        out = [f'At {self.at[0]}, {self.at[1]} ' + (
            f'the finest detail is in plane {self.sharpest}.' if self.sharpest is not None else
            'nothing is in focus. No plane has more fine detail than the others.')]
        # Sizes that did the same are told together.
        runs = []
        for size, plane, share, chosen in self.took:
            kind = 'chosen' if chosen else 'averaged' if chosen is False else 'base'
            if runs and runs[-1][0] == kind and (kind != 'chosen' or runs[-1][1] == plane):
                runs[-1][2].append(size)
                runs[-1][3].append(share)
            else:
                runs.append((kind, plane, [size], [share]))
        for kind, plane, sizes, shares in runs:
            what = 'Detail of ' + (f'{sizes[0]} px' if len(sizes) == 1 else f'{sizes[0]} to {sizes[-1]} px')
            if kind == 'averaged':
                out.append(f'{what}: no plane stood out, so all were averaged.')
            elif kind == 'base':
                out.append(f'What is larger than {sizes[0] // 2} px: a mean of all planes, by weight.')
            else:
                off = None if self.sharpest is None else abs(plane - self.sharpest)
                far = ('' if off is None else ', the sharp one' if off == 0 else
                       f', {off} plane{"s" * (off > 1)} from the sharp one')
                share = (f'{shares[0]:.0%}' if len(shares) == 1 or round(100 * min(shares)) == round(100 * max(shares))
                         else f'{min(shares):.0%} to {max(shares):.0%}')
                out.append(f'{what}: most from plane {plane}{far}, with {share} of the weight.')
        names = ('red', 'green', 'blue') if len(self.writer) == 3 else ('its colour',)
        for writer in dict.fromkeys(self.writer):
            which = ' and '.join(n for n, one in zip(names, self.writer) if one == writer)
            which = 'every colour' if len(self.writer) == 3 and len(set(self.writer)) == 1 else which
            if writer == 'the lower clamp':
                out.append(f'In {which} the sum of these fell below every plane, so the lower clamp wrote the '
                           'darkest plane\'s value: a flat fill.')
            elif writer == 'the upper clamp':
                out.append(f'In {which} the sum of these rose above every plane, so the upper clamp wrote the '
                           'brightest plane\'s value.')
            else:
                out.append(f'In {which} no clamp acted: {writer} wrote the value.')
        light = ', '.join(f'{v:.1f}' for v in self.light)
        out.append(f'The merge: {light} DN.')
        if self.sharpest is not None:
            sharp = ', '.join(f'{v:.1f}' for v in self.values[self.numbers.index(self.sharpest)])
            out[-1] += f' The sharp plane: {sharp} DN.'
        out += self._fill
        out.append('What came after the merge (glints, restoration, Develop) is not told here yet.')
        return '\n'.join(out)

    __repr__ = __str__

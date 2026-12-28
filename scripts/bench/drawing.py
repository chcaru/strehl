"""drawing: where a merge lost fine drawing that the planes hold, and where it stands at the least of all planes.

The measure is the one by which the review of the lost drawing was made (experiments/quality-fixes-2026-12-18, reviews,
`extent.py`): what a plane draws is what it shares with the next one. Two shots share no noise, so grain counts for nothing."""
import functools
import pathlib

import cv2
import numpy as np

from .detail import save_png
from .help import call
from .measure import _light_of
from .strength import Strength

CELL = 40                       # pixels: a cell
FINE, WIDE = 0.8, 2.5           # the band: a blur of the one less a blur of the other, pixels
OVER, ALIKE = 3.0, 0.7          # drawing: its shared part over so many times the noise; the two planes so much alike
FAR, FALLS = 10, 0.5            # and so many planes before and behind it has less than this of it
LOST, BACK = 0.5, 0.8           # kept under this is lost; kept and alike of this or more is back
FLOOR = 4.5                     # DN added to the light under whose root drawing is weighed, or black ground would weigh most
LEAST = 0.9                     # a cell stands at the least of all planes with this share of its pixels
EDGE = 500                      # pixels from a cut edge within which a merge folded anew is not judged


def _blur(a, sigma):
    return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), sigma, borderType=cv2.BORDER_REPLICATE)


def _band(a):
    return _blur(a, FINE) - _blur(a, WIDE)


def _finest(a):
    """Detail of a pixel or two, which stands under the band. A disc of blurred light has next to none of it."""
    return _blur(a, .5) - _blur(a, 1.)


@functools.lru_cache
def _white():
    """The spread that white noise of 1 has in the band."""
    dot = np.zeros((41, 41), np.float32)
    dot[20, 20] = 1
    return float(np.sqrt((_band(dot) ** 2).sum()))


def _in_cells(a, c):
    """[row, column, pixel] of whole cells of `c` pixels; what is left over at the far edges is dropped."""
    ny, nx = a.shape[0] // c, a.shape[1] // c
    return a[:ny * c, :nx * c].reshape(ny, c, nx, c).swapaxes(1, 2).reshape(ny, nx, c * c)


def _mean(a, c):
    return _in_cells(a, c).mean(-1)


def _off_the_cut(w, c, begin=(0, 0)):
    """Which cells have their middle EDGE pixels or more from a cut edge of what was kept. The picture's own edge is no cut."""
    from . import _upright
    ny, nx = ((n - b) // c for n, b in zip(w.shape, begin))
    x, y = (at + np.arange(n) * c + c // 2 for at, n in zip(w.where(*begin), (nx, ny)))
    left, top, wide, high = _upright(w._rect, w._size, w.turn)
    W, H = w._size[::-1] if w.turn % 2 else w._size
    fits = lambda v, a, b, end: ((a <= 0) | (v - a >= EDGE)) & ((b >= end) | (b - v >= EDGE))
    return fits(y, top, top + high, H)[:, None] & fits(x, left, left + wide, W)[None]


class _Drawn:
    """What the planes of a window draw, cell by cell."""

    @classmethod
    def read(cls, w, c, nets=((0, 0),), finest=False):
        """One for each net, with one reading of the planes for all. `nets`: where the first cell of each begins, row and column. `finest`: asks too how much
        of what the pair shares is finest detail, `.crisp`."""
        if min(w.shape) < c + max(map(max, nets)):
            raise ValueError(f'the place is smaller than a cell of {c} pixels')
        if len(w.numbers) < 2:
            raise ValueError('drawing is what two planes share, and this window holds one')
        all_ = [cls() for _ in nets]
        least = np.full(w.shape, np.inf, np.float32)
        for d, (i, j) in zip(all_, nets):
            d._begin(len(w.numbers), (w.shape[0] - i, w.shape[1] - j), c)
        last = None
        for k in range(len(w.numbers)):
            light, spread = w._both(k)
            green = light[..., 1] if light.ndim == 3 else _light_of(w, light)       # which refuses one colour a pixel
            np.minimum(least, green, out=least)
            now = _band(green), _blur(green, 3.), spread, *([_finest(green)] if finest else [])
            if last is not None:
                weight = np.maximum((now[1] + last[1]) / 2, 0) + FLOOR
                for d, (i, j) in zip(all_, nets):
                    d._take(k - 1, weight[i:, j:], *([v[i:, j:] for v in q] for q in (last, now)))
            last = now
        for d, (i, j) in zip(all_, nets):
            d.least = least[i:, j:]
            d._end(_off_the_cut(w, c, (i, j)))
        return all_

    def _begin(self, n, shape, c):
        full = np.zeros(shape, np.float32)
        # The pair's bands, its smooth light, by which each pixel weighs less where light is bright, and its noise variance. The two
        # are not one: in a glint past the clip the noise is that of the short shots, 40 times more, and a torn glint would weigh nothing.
        self.first, self.second, self.weight, self.noise = full, full.copy(), full + 1, full + 1
        shape = shape[0] // c, shape[1] // c
        self._c, self._best, self.crisp = c, np.full(shape, -np.inf, np.float32), np.zeros(shape, np.float32)
        self._shared, self._alike, self._plain = (np.zeros((n - 1, *shape), np.float32) for _ in range(3))

    def _take(self, k, weight, last, now):
        """Planes k and k + 1, each its band, its smooth light, its noise variance and, where it is asked for, its finest detail."""
        c, best = self._c, self._best
        e = _mean(now[0] * last[0] / weight, c)
        self._shared[k], self._plain[k] = e, _mean(now[0] * last[0], c)
        self._alike[k] = e / np.sqrt(np.maximum(_mean(now[0] ** 2 / weight, c) * _mean(last[0] ** 2 / weight, c), 1e-12))
        better = e > best
        best[better] = e[better]
        if len(now) > 3:
            self.crisp[better] = (_mean(now[3] * last[3], c) / np.maximum(self._plain[k], 1e-9))[better]
        here = better.repeat(c, 0).repeat(c, 1)
        for to, v in ((self.first, last[0]), (self.second, now[0]), (self.weight, weight), (self.noise, (now[2] + last[2]) / 2)):
            np.copyto(to[:here.shape[0], :here.shape[1]], v[:here.shape[0], :here.shape[1]], where=here)

    def _end(self, inside):
        c, shared, alike, plain = self._c, self._shared, self._alike, self._plain
        n, shape = len(shared) + 1, self._best.shape
        del self._shared, self._alike, self._plain, self._best
        self.pair = q = shared.argmax(0)
        i, j = np.indices(shape)
        top = np.sqrt(np.maximum(shared[q, i, j], 0))

        def beside(d, shared=shared):
            there, best = (q + d >= 0) & (q + d < n - 1), np.sqrt(np.maximum(shared[q, i, j], 0))
            return np.where(there, np.sqrt(np.maximum(shared[np.clip(q + d, 0, n - 2), i, j], 0)), 0) < FALLS * best
        self.top = top / (_white() * np.sqrt(np.maximum(_mean(self.noise / self.weight, c), 1e-9)))         # in spreads of the noise
        self.strong = (self.top > OVER) & (alike[q, i, j] >= ALIKE)
        self.real = self.strong & beside(-FAR) & beside(FAR)
        # The same without the weight: out of focus a glint is wide and dim, its rim weighs much by its own light, and a glint would count as none.
        self.falls = self.strong & beside(-FAR, plain) & beside(FAR, plain)
        self.inside = inside


def _drawn(w, c):
    kept = w.__dict__.setdefault('_measured', {})
    if ('drawn', c) not in kept:
        kept['drawn', c], = _Drawn.read(w, c)
    return kept['drawn', c]


def _held(b, first, second, weight, c):
    """How much of what two planes share a picture's band holds, and how alike it is to their mean."""
    both = (first + second) / 2
    mine, own = _in_cells(b * both / weight, c).sum(-1), _in_cells(first * second / weight, c).sum(-1)
    size = _in_cells(b * b / weight, c).sum(-1) * _in_cells(both * both / weight, c).sum(-1)
    return mine / np.maximum(own, 1e-9), mine / np.sqrt(np.maximum(size, 1e-12))


def _numbers(w, light, which):
    """`light`, if every value of it is a number: one that is none answers no to every question, and so would pass as sound."""
    bad = ~np.isfinite(light)
    if bad.any():
        i, j = np.argwhere(bad)[0][:2]
        raise ValueError(f'{which} holds {int(bad.sum())} values that are no number, the first at {", ".join(map(str, map(int, w.where(i, j))))}: '
                         'nothing can be judged there')
    return light


def _apart(order, far):
    """Places in this order, none nearer to one before it than `far` cells."""
    out = []
    for i, j in order:
        if all(max(abs(i - a), abs(j - b)) > far for a, b in out):
            out.append((int(i), int(j)))
    return out


def _under(light, cell, colours):
    """A merge in grey, 0 to 1, with cells of a colour laid over it: `colours` {colour: which cells}."""
    grey = np.sqrt(np.clip(light / max(float(np.percentile(light, 99)), 1e-9), 0, 1))
    out = np.repeat(grey[..., None], 3, 2).astype(np.float32) * .8
    for colour, which in colours.items():
        m = np.zeros(light.shape, bool)
        full = which.repeat(cell, 0).repeat(cell, 1)
        m[:full.shape[0], :full.shape[1]] = full
        out[m] = .45 * out[m] + .55 * np.array(colour, np.float32)
    return out


class Drawing:
    """What a merge kept of the drawing that the planes hold, a number for each cell of `cell` pixels. `kept`: how much of
    what the two sharpest planes share is in the merge, 1 all, 0 none. `alike`: how alike the merge is to them, 1 the same.
    `real`: where planes hold drawing that counts; `lost`: the real cells that keep under a half. `least`: the share of a
    cell's pixels at which the merge stands at the least of all planes, in green; `at_least`: where that is 0.9 or more.
    `plane`: the first of the two sharpest planes, a number of the stack. `judged`: the cells that are 500 px or more from a cut
    edge. `worst`: up to twelve lost cells, (x, y, kept, plane), the least kept first. `map`: the merge in grey, [i, j, red green
    blue], with red on lost cells at the least of all planes, amber on other lost cells, blue on cells at the least where nothing
    counts as lost."""

    def __init__(self, w, a, cell):
        self.cell, self._w, self._corner = cell, w, w.where(0, 0)
        self._light = _numbers(w, _light_of(w, a), 'the merge')
        self._found = d = _drawn(w, cell)
        self.kept, self.alike = _held(_band(self._light), d.first, d.second, d.weight, cell)
        self.least = _mean((self._light <= d.least).astype(np.float32), cell)
        self.plane = np.array(w.numbers)[d.pair]
        self.judged, self.real = d.inside, d.real & d.inside
        self.lost = self.real & (self.kept < LOST)
        self.at_least = self.judged & (self.least >= LEAST)
        order = sorted(np.argwhere(self.lost), key=lambda q: self.kept[tuple(q)])
        self.worst = [(*self.where(i, j), round(float(self.kept[i, j]), 2), int(self.plane[i, j])) for i, j in _apart(order, 1)[:12]]

    def where(self, i, j):
        """The middle of cell i, j: (x, y) in the full-size upright picture."""
        return tuple(int(c + n * self.cell + self.cell // 2) for c, n in zip(self._corner, (j, i)))

    def at(self, x, y, size=None, plane=None):
        """The same figures for one square of `size` pixels round x, y, wherever the cells lie: a dict of kept, alike, least,
        plane and light. It is held against the planes of the cell that x, y lies in, or against `plane` and the next one."""
        w, r = self._w, int(size or self.cell) // 2
        j, i = int(round(x)) - self._corner[0], int(round(y)) - self._corner[1]
        if min(i, j) < r or i + r > w.shape[0] or j + r > w.shape[1]:
            raise ValueError(f'{2 * r} pixels round {x}, {y} are not all in this place, which begins at {self._corner}')
        if plane is None:
            shape = self.plane.shape
            plane = int(self.plane[min(i // self.cell, shape[0] - 1), min(j // self.cell, shape[1] - 1)])
        if plane not in w.numbers:
            raise ValueError(f'plane {plane} is not in this window: it holds {w.numbers[0]} to {w.numbers[-1]}')
        k = min(w.numbers.index(plane), len(w.numbers) - 2)
        rim = 24                                        # for the blurs
        top, left = max(i - r - rim, 0), max(j - r - rim, 0)
        cut, inner = np.s_[top:i + r + rim, left:j + r + rim], np.s_[i - r - top:i + r - top, j - r - left:j + r - left]
        first, second, weight = None, None, FLOOR
        for q in (k, k + 1):
            light = w.planes[q]
            first, second = second, _band(light[cut][..., 1])[inner]
            weight = weight + np.maximum(_blur(light[cut][..., 1], 3.)[inner], 0) / 2
        kept, alike = _held(_band(self._light[cut])[inner], first, second, weight, 2 * r)
        mine = self._light[cut][inner]
        return {'kept': round(float(kept[0, 0]), 2), 'alike': round(float(alike[0, 0]), 2),
                'least': round(float((mine <= self._found.least[cut][inner]).mean()), 2), 'plane': w.numbers[k],
                'light': round(float(np.median(mine)), 1)}

    def back(self, before):
        """Against the drawing of another merge of the same place, `before`: (lost before, how many of them are back, newly lost),
        cells. Back is kept and alike of 0.8 or more. Newly lost kept a half before and does not now."""
        if before._corner != self._corner or before.kept.shape != self.kept.shape:
            raise ValueError('the two are not of the same place and size of cell')
        return (int(before.lost.sum()), int((before.lost & (self.kept >= BACK) & (self.alike >= BACK)).sum()),
                int((self.lost & ~before.lost).sum()))

    @property
    def map(self):
        """The merge in grey with its cells marked, [i, j, red green blue], 0 to 1."""
        return _under(self._light, self.cell, {(.1, .35, 1): self.at_least & ~self.lost, (1, .7, .1): self.lost & ~self.at_least,
                                               (1, .1, .1): self.lost & self.at_least})

    def save(self, file):
        """Draw the map as a PNG under a new name."""
        return save_png((self.map * 255 + .5).astype(np.uint8), pathlib.Path(file))

    def __repr__(self):
        n, lost = int(self.real.sum()), int(self.lost.sum())
        if not self.judged.any():
            return (f'Nothing was judged: every cell lies within {EDGE} px of a cut edge of what was kept, where a merge folded '
                    'anew is not true.')
        out = [f'{n} of {self.judged.sum()} cells of {self.cell} px hold drawing that counts.']
        if n:
            out[0] += (f' The merge keeps {np.median(self.kept[self.real]):.2f} of it at the middle cell; {lost} cells '
                       f'({100 * lost / n:.1f} %) are lost, under a half, and {int((self.real & (self.kept < LOST / 2)).sum())} '
                       'keep under a quarter.')
        out.append(f'{int(self.at_least.sum())} cells ({100 * self.at_least.sum() / self.judged.sum():.1f} %) stand at the least '
                   f'of all planes' + (f', and {int((self.at_least & self.lost).sum())} of the lost are among them.' if n else '.'))
        if self.worst:
            out.append('The worst: ' + '; '.join(f'{x}, {y} (kept {max(k, 0):.2f}, plane {p})' for x, y, k, p in self.worst[:5]) + '.')
        return '\n'.join(out)


@call
def drawing(w, a, cell=CELL, *, sizes=False, glints=True):
    """Maps the fine drawing that a merge lost, or measures how strongly pictures draw, by size.

    When: The shots hold hairs and scales that the picture lacks. Where, how much of the place, and did the last
        clamp wipe them? Or: how strongly does this picture draw against its own single shots, and which arm draws more?
    Changes: nothing. Only `.save('file.png')` writes a file, and refuses a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: where did the drawing go, drawing lost, lost drawing, map of what is lost, detail lost, hairs lost, veins
        lost, wiped away, fine detail, how much of the picture is lost, least of all planes, darkest plane, at the
        clamp, a map, drawing kept, how strongly it draws, strength of the drawing, strength by size, by size of detail, against the
        single shots, against its own shots, wave length, modulation by band, mtf, contrast of fine detail, how sharp is the merge, sharpness of an arm,
        glints left out, clipped light, finest detail weaker, softer than the frames, softer than the shots, is the picture soft, frames it was made from
    Arguments:
        w (a window): what `window` gave.
        a (a merge, or a picture): what `fold` or `replay` gave, or an array [i, j, red green blue] over the window's
            place, in sensor steps and in the camera's own colours, as fold gives it. The light of a master has other colours,
            its green is a mixture, and the map refuses it. With sizes=True a master is taken, as stack opened it or as a path, and
            what finish gave: their colours are led back. Then several may be given at once, {name: picture}, or what arms gave.
        cell (pixels): the side of a cell.
        sizes (True or False): gives the strength of the drawing by size of detail in the place of the map. A dict asks for it by itself.
        glints (True or False): False leaves glints out, all over 4 times the light round them and 10 px about, and chooses the
            sharp shots anew on what is left. It asks for sizes by itself.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['plain skin'], size=400, store=m.store)
        flat = w.whole.copy()
        flat[80:240, 80:240] = flat[80:240, 80:240].mean((0, 1))        # drawing wiped away on purpose
        before, after = drawing(w, flat), drawing(w, fold(w))
        print(before)
        print(after.back(before))                        # lost before, back of these, newly lost
        d = drawing(w, {'wiped': flat, 'today': fold(w)}, cell=20)      # how strongly each draws, by size
        print(d)
        before.map
    Gives: for each cell .kept, how much of the drawing the merge has, 1 all, 0 none; .alike, how alike it is; .plane,
        the sharp plane; .real, whether planes hold drawing there that counts; .lost, real and under a half; .least, the
        share of its pixels at the least of all planes; .worst, places to look at; .map and .save(file), a picture:
        red is lost and at the least of all planes, amber lost otherwise, blue at the least and not lost.
        .at(x, y, size=40) tells one square, .back(before) counts what another merge brought back.
        Drawing is what two planes that follow each other share in detail of about 2 to 6 px: they share no noise. It
        counts where it is over 3 times the noise, where the two are alike by 0.7, and where 10 planes before and
        behind it is under a half, which the edge of blurred light is not. .kept is a slope: grain added to a merge
        does not raise it, nor does a plane far away: both read 0 % back in the test, as in the review that the
        measure comes from.
        At the least of all planes, or under it, a merge with its clamp has the darkest plane's value: the sum lay below every
        plane. Then fold(w, planes=...) with the planes round the sharp one shows whether planes far away did it. Ask that
        merge with .at(x, y) at the place itself: elsewhere it lacks the planes that are sharp, and counts as lost.
        With sizes=True: a table. In each cell the two neighbouring shots that share the most drawing are the measure. The figure is the power that
        the picture shares with the two, over the power that they share with each other, so the noise of the shots falls out: 1 draws as they do.
        It is told at the middle cell, and for all cells together, where the strongest drawing rules; and apart for cells without and
        with light over the sensor's white. The sizes are blurs, not waves: finest is what a blur of 0.8 px takes away, fine 0.8 to 1.6, middle 1.6 to 3.2,
        judge's the band that judge reads. Their filters weigh most at waves of 2.0, 5.2, 10.5 and 6.9 px. What they weighed at this place is
        measured and stands under each name: on five real windows half lay over some 4, 7, 13 and 9 px.
        Five controls run each time on the same cells: flat grain must read 0, the shots blurred by 0.7 px less, with grain added no more, drawn 1.1 times as
        strongly 1.1, and their own mean no more than 1.1. A size whose control fails is WITHHELD, and .withheld says why. Its
        figures still stand cell by cell in .kept: do not read them.
        It says which shots it took and how they compare, and warns where the two differ much or the focus steps are coarse.
    Costs: every plane is read once at the first asking of a window and size of cell, and once more for sizes; then seconds. No card. 151
        planes of 4,344 x 2,478 pixels took under 2.5 GB of memory.
    Cannot: say that a lost cell is a fault: plain dark skin and black ground stand at the least by nature. Look at
        .worst. Compare two merges whose planes were laid otherwise: a shift of one pixel reads as drawing lost. It sees no drawing that is sharp in more than some 20 planes, nor
        two surfaces in one cell. It is fooled by the rim of a disc of light that grows by 1 to 2 px a plane, and so
        sweeps through a cell: that passes for drawing. In a cell with a
        glint the glint weighs most, and .plane is its plane: such a cell is lost where the glint is torn, hairs or no hairs. Cells within
        500 px of a cut edge are not judged, for a merge folded anew is not true there. It judges green alone. A picture
        after the restoration is sharpened: its .kept flatters it. It does not see that grain was added: noise_in does. A window of single shots is refused.
        texture holds a picture against one plane, noise and all, cell by cell.
        By sizes, it says how strongly and never how well. It is fooled UPWARDS by any sharpening, as the restoration is; by grain that the picture took
        over from the two shots themselves, some 0.01 to 0.09 in the finest size; and by shots that both miss the best focus. So hold two
        pictures of one place against each other, and not a beetle against a scarab. It is fooled DOWNWARDS by the rim of blurred light, which is
        left out where 10 planes away still a quarter of it stands, and by a picture that was laid otherwise. It cannot see what the placing of the planes took: the shots have
        lost that too. It judges a whole render up to the cut edge, and anything else 500 px inside, all pictures on the same cells.
    Near: arms, price, judge, fold, texture, lost, why, written_by
    """
    if sizes or not glints or isinstance(a, dict):
        pictures = a if isinstance(a, dict) else {'the picture': a}
        if not pictures:
            raise ValueError('a= names no picture')
        return Strength(w, pictures, int(cell), bool(glints))
    return Drawing(w, a, int(cell))

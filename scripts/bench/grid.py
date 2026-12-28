"""lost(w, at='grid'): a whole window is asked where the shots hold drawing that the merge has not. The answer is places.

The measure is that of `drawing`: what two planes that follow each other share, and how much of it a merge holds. Its cells are smaller, for a
hair is lost in 16 px where 40 still keep the skin beside it, and they lie four times over, half a cell apart, so none is cut in two by a net."""
import collections
import copy
import pathlib

import numpy as np

from .detail import save_png
from .drawing import EDGE, LOST, _band, _blur, _Drawn, _held, _numbers, _under
from .measure import _light_of

CELL = 16                       # pixels: a cell
REACH, PLANES = 12, 3           # cells whose middles lie so near to each other, in pixels and in planes, are one place
SOFT, CRISP = .12, .2           # finest detail in what a cell draws: under the one it is a blurred disc or a wide soft hair, and is not named; from the other on it comes first
MOST, APART = 20, 40            # so many places are named, none nearer to one that is worse than so many pixels: one glint may not fill the list
GROW = 12                       # pixels round a place's cells, for the edge of what is laid in there


Place = collections.namedtuple('Place', 'x y r plane kept strength crisp')
Place.__doc__ = """A place where a merge lacks drawing: its middle and its half width in pixels of the full-size upright picture, the first of the two planes that are
sharp there, how much of what these share the merge holds, 1 all, 0 none, under 0 where it draws the opposite, and how strongly the lost part is drawn, in
spreads of the noise. `crisp`: how much of that drawing is detail of a pixel or two. Under 0.12 it is soft: a blurred glint, or a wide hair."""


class Grid:
    """Where a merge lacks drawing that the planes hold. `places`: the worst twenty, or as many as you asked for, the worst first; each has .x, .y, .r,
    .plane, .kept, .strength and .crisp. The worst is what is drawn most strongly and is gone, crisp drawing first. None is soft, and none lies within 40 px of a worse one.
    `all`: every place in the same order, those beside a worse one too, and the soft ones last. `inside`: `places` as fold(w, inside=this) takes them. `cells`: (x, y, plane, kept, strength,
    crisp) of each lost cell, `asked`: how many cells hold drawing that counts. `map`: the merge in grey, [i, j, red green blue], amber on what is lost."""

    def __init__(self, w, a, cell, most=MOST):
        half = cell // 2
        nets = [(i, j) for i in (0, half) for j in (0, half)]
        kept = w.__dict__.setdefault('_measured', {})
        if ('nets', cell) not in kept:
            kept['nets', cell] = _Drawn.read(w, cell, nets, finest=True)
        self._light, self.cell, self.most = _numbers(w, _light_of(w, a), 'the merge'), cell, most
        band, corner, numbers = _band(self._light), w.where(0, 0), np.array(w.numbers)
        self.asked, self.judged, cells = 0, 0, []
        for (i, j), d in zip(nets, kept['nets', cell]):
            held = _held(band[i:, j:], d.first, d.second, d.weight, cell)[0]
            real = (d.real | d.falls) & d.inside
            self.asked, self.judged = self.asked + int(real.sum()), self.judged + int(d.inside.sum())
            cells += [(int(corner[0] + j + q * cell + half), int(corner[1] + i + p * cell + half), int(numbers[d.pair[p, q]]), float(held[p, q]),
                       float(d.top[p, q] * (1 - max(held[p, q], 0))), float(d.crisp[p, q]))
                      for p, q in np.argwhere(real & (held < LOST))]
        self.cells = sorted(cells, key=lambda c: ((c[5] < CRISP) + (c[5] < SOFT), -c[4]))
        self._corner = corner
        self.all, self.places = self._joined(self.cells, cell), []
        for p in self.all:
            if most is None or len(self.places) < most and p.crisp >= SOFT and all(np.hypot(p.x - q.x, p.y - q.y) >= APART for q in self.places):
                self.places.append(p)
        (x0, y0), (h, wide) = corner, self._light.shape
        self.inside = [(p.x, p.y, min(p.r + GROW, p.x - x0, p.y - y0, x0 + wide - p.x, y0 + h - p.y), p.plane) for p in self.places]

    @staticmethod
    def _joined(cells, cell):
        """Lost cells that lie together, in planes that lie together, are one place, no wider than one merge of a few planes can be."""
        if not cells:
            return []
        c = np.array(cells)
        left, places = np.ones(len(c), bool), []
        for k in range(len(c)):
            if left[k]:
                mine = left & (np.hypot(*(c[:, :2] - c[k, :2]).T) <= REACH) & (np.abs(c[:, 2] - c[k, 2]) <= PLANES)
                left &= ~mine
                low, high = c[mine, :2].min(0), c[mine, :2].max(0)
                x, y = (low + high) / 2
                r = np.hypot(*(c[mine, :2] - (x, y)).T).max() + cell / np.sqrt(2)
                places.append(Place(int(round(x)), int(round(y)), int(np.ceil(r)), int(c[k, 2]), round(float(c[k, 3]), 2), round(float(c[k, 4]), 1), round(float(c[k, 5]), 2)))
        return places

    def only(self, *which):
        """The same answer with these of its places alone, by their numbers in the print, for fold(w, inside=...): the ones that you looked at and want."""
        if not which or not all(isinstance(k, (int, np.integer)) and 0 <= k < len(self.places) for k in which):
            raise ValueError(f'only takes the numbers of places, 0 to {len(self.places) - 1}, and {which} was given')
        out = copy.copy(self)
        out.places, out.inside = [self.places[k] for k in which], [self.inside[k] for k in which]
        return out

    def _over(self, cells):
        m = np.zeros(self._light.shape, bool)
        for x, y, *_ in cells:
            i, j, h = y - self._corner[1], x - self._corner[0], self.cell // 2
            m[i - h:i + h, j - h:j + h] = True
        return m

    def spared(self, w, before, light, laid):
        """A mended merge once more, with the light from before wherever the mending took drawing that the merge had held: beside a place of one depth
        stands a hair of another. Never where drawing was lost before. `fold` asks it."""
        mine, had = self._over(self.cells), {c[:2] for c in self.cells}
        for _ in range(3):
            new = [c for c in Grid(w, light, self.cell).cells if c[:2] not in had]
            m = _blur((self._over(new) & ~mine).astype(np.float32), .7)
            if not new or not (m * laid).any():
                break
            light, laid = light + m[..., None] * (before - light), laid * (1 - m)
        return light, laid

    @property
    def map(self):
        """The merge in grey with its lost cells in amber, [i, j, red green blue], 0 to 1."""
        return _under(self._light, 1, {(1, .7, .1): self._over(self.cells)})

    def save(self, file):
        """Draw the map as a PNG under a new name."""
        return save_png((self.map * 255 + .5).astype(np.uint8), pathlib.Path(file))

    def __iter__(self):
        return iter(self.places)

    def __len__(self):
        return len(self.places)

    def __repr__(self):
        if not self.judged:
            return f'Nothing was judged: every cell lies within {EDGE} px of a cut edge of what was kept, where a merge folded anew is not true.'
        if not self.asked:
            return 'The planes hold no drawing here that counts: there is nothing to lose.'
        said = f'{len(self.all)} place{"s" * (len(self.all) != 1)} where the merge holds under half of the drawing of the planes'
        said += f': {len(self.cells)} of {self.asked} cells of {self.cell} px, laid four times over.'
        soft = sum(p.crisp < SOFT for p in self.all)
        if soft:
            said += f' {soft} of them are soft, a blurred glint or a wide hair, and are not named here: .all has them last.'
        if self.places:
            some = self.places[:MOST]
            said += (' The one named:' if len(some) == 1 else f' The worst {len(some)}, what is drawn most strongly and is gone first:')
            said += ''.join(f'\n  {k}: {p.x}, {p.y}  plane {p.plane}, strength {p.strength:.0f}, kept {p.kept:.2f}' for k, p in enumerate(some))
            said += ('\nLook at each beside its plane before you mend: lost(w, (x, y), size=60, plane=..., shots=False). A mend at the rim of a blurred glint lays a blurred '
                     'disc over a sharp one. fold(w, inside=this.only(0, 3)) mends the ones that you chose.'
                     '\nA lost hair stands far down in .all: near it, x and y its place, type [p for p in this.all if (p.x - x)**2 + (p.y - y)**2 < 150**2][:20]')
        return said

"""lost(w, at='grid'): a whole window is asked where the shots hold drawing that the merge has not. The answer is places.

The measure is that of `drawing`: what two planes that follow each other share, and how much of it a merge holds. Its cells are smaller, for a
hair is lost in 16 px where 40 still keep the skin beside it, and they lie four times over, half a cell apart, so none is cut in two by a net."""
import pathlib

import numpy as np

from .detail import save_png
from .drawing import EDGE, LOST, _band, _blur, _Drawn, _held, _numbers, _under
from .measure import _light_of

CELL = 16                       # pixels: a cell
REACH, PLANES = 12, 3           # cells whose middles lie so near to each other, in pixels and in planes, are one place
GROW = 12                       # pixels round a place's cells, for the edge of what is laid in there


class Grid:
    """Where a merge lacks drawing that the planes hold. `places`: (x, y, r, plane, kept), the least kept first: the middle and the half
    width of a place in pixels of the full-size upright picture, the first of the two planes that are sharp there, and how much of what these
    share the merge holds, 1 all, 0 none. `inside`: the same places as fold(w, inside=this) takes them. `cells`: (x, y, plane, kept) of each lost cell,
    `asked`: how many cells hold drawing that counts. `map`: the merge in grey, [i, j, red green blue], amber on what is lost."""

    def __init__(self, w, a, cell):
        half = cell // 2
        nets = [(i, j) for i in (0, half) for j in (0, half)]
        kept = w.__dict__.setdefault('_measured', {})
        if ('nets', cell) not in kept:
            kept['nets', cell] = _Drawn.read(w, cell, nets)
        self._light, self.cell = _numbers(w, _light_of(w, a), 'the merge'), cell
        band, corner, numbers = _band(self._light), w.where(0, 0), np.array(w.numbers)
        self.asked, self.judged, cells = 0, 0, []
        for (i, j), d in zip(nets, kept['nets', cell]):
            held = _held(band[i:, j:], d.first, d.second, d.weight, cell)[0]
            real = (d.real | d.falls) & d.inside
            self.asked, self.judged = self.asked + int(real.sum()), self.judged + int(d.inside.sum())
            cells += [(int(corner[0] + j + q * cell + half), int(corner[1] + i + p * cell + half), int(numbers[d.pair[p, q]]), float(held[p, q]))
                      for p, q in np.argwhere(real & (held < LOST))]
        self.cells = sorted(cells, key=lambda c: c[3])
        self._corner = corner
        self.places, self.inside = self._joined()

    def _joined(self):
        """Lost cells that lie together, in planes that lie together, are one place, no wider than one merge of a few planes can be."""
        if not self.cells:
            return [], []
        c = np.array(self.cells)
        left, places = np.ones(len(c), bool), []
        for k in range(len(c)):
            if left[k]:
                mine = left & (np.hypot(*(c[:, :2] - c[k, :2]).T) <= REACH) & (np.abs(c[:, 2] - c[k, 2]) <= PLANES)
                left &= ~mine
                low, high = c[mine, :2].min(0), c[mine, :2].max(0)
                x, y = (low + high) / 2
                r = np.hypot(*(c[mine, :2] - (x, y)).T).max() + self.cell / np.sqrt(2)
                places.append((int(round(x)), int(round(y)), int(np.ceil(r)), int(c[k, 2]), round(float(c[k, 3]), 2)))
        (x0, y0), (h, wide) = self._corner, self._light.shape
        return places, [(x, y, min(r + GROW, x - x0, y - y0, x0 + wide - x, y0 + h - y), plane) for x, y, r, plane, _ in places]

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
        said = f'{len(self.places)} place{"s" * (len(self.places) != 1)} where the merge holds under half of the drawing of the planes'
        said += f': {len(self.cells)} of {self.asked} cells of {self.cell} px, laid four times over.'
        if self.places:
            said += ' The worst: ' + '; '.join(f'{x}, {y} (kept {max(k, 0):.2f}, plane {p})' for x, y, _, p, k in self.places[:5]) + '.'
            said += '\nLook at them beside the plane before you mend: lost(w, (x, y), size=60, plane=..., shots=False). fold(w, inside=this) mends them all.'
        return said

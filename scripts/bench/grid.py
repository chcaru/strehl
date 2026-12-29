"""lost(w, at='grid'): a whole window is asked where the shots hold drawing that the merge has not. The answer is places.

The measure is that of `drawing`: what two planes that follow each other share, and how much of it a merge holds. Its cells are smaller, for a
hair is lost in 16 px where 40 still keep the skin beside it, and they lie four times over, half a cell apart, so none is cut in two by a net."""
import collections
import contextlib
import copy
import hashlib
import os
import pathlib

import cv2
import numpy as np

from . import closed, near
from .detail import picture, save_png
from .drawing import EDGE, LOST, _band, _blur, _Drawn, _held, _numbers, _under
from .measure import _light_of

CELL = 16                       # pixels: a cell
REACH, PLANES = 12, 3           # cells whose middles lie so near to each other, in pixels and in planes, are one place
SOFT, CRISP = .12, .2           # finest detail in what a cell draws: under the one it is a blurred disc or a wide soft hair, and is not named; from the other on it comes first
MOST, APART = 20, 40            # so many places are named, none nearer to one that is worse than so many pixels: one glint may not fill the list
GROW = 12                       # pixels round a place's cells, for the edge of what is laid in there
LARGE = 5e7                     # pixels in all planes: a smaller window is read in seconds, and nothing of it is kept


Place = collections.namedtuple('Place', 'x y r plane kept strength crisp doubt cut', defaults=('', ''))
Place.__doc__ = """A place where a merge lacks drawing: its middle and its half width in pixels of the full-size upright picture, the first of the two planes that are
sharp there, how much of what these share the merge holds, 1 all, 0 none, under 0 where it draws the opposite, and how strongly the lost part is drawn, in
spreads of the noise. `crisp`: how much of that drawing is detail of a pixel or two. Under 0.12 it is soft: a blurred glint, or a wide hair.
`doubt`: 'a disc\'s rim' for such a soft one, else ''. `cut`: of a place that is named, the sides at which something goes on past the edge that its mend would have,
and how far the two differ there, of their light: 'left 21 %'. '' where nothing does."""


NEEDS = 'first', 'second', 'weight', 'pair', 'top', 'crisp', 'real', 'falls', 'inside'      # of a reading: what a grid asks of it


def _reading(w, cell, nets, keep):
    """What the planes of a window draw, cell by cell. With `keep`, and where BENCH_STORE is set, it lies there from the first time on: it hangs on the window and on the code that read it,
    and on no merge, so every merge of that window is asked with it, today and in the next program. One is kept for each place, and an older code's goes."""
    if not keep or not os.environ.get('BENCH_STORE') or w.shape[0] * w.shape[1] * len(w.numbers) < LARGE:
        return _Drawn.read(w, cell, nets, finest=True)
    here = pathlib.Path(__file__).parent
    code = hashlib.sha256(b''.join((here / f'{n}.py').read_bytes() for n in ('grid', 'drawing', 'measure', '__init__')) + f'{np.__version__} {cv2.__version__}'.encode()).hexdigest()[:12]
    of = hashlib.sha256((w.folder / 'window.json').read_bytes() + repr((list(w._place), w.turn, cell)).encode()).hexdigest()[:20]
    file = closed.home() / 'readings' / f'{of}-{code}.npz'
    if file.is_file():
        try:
            with open(file, 'rb') as f, np.load(f) as z:                        # a broken file is shut too, or Windows would not let it go
                out = [_Drawn() for _ in nets]
                for n, d in enumerate(out):
                    d._c = cell
                    for name in NEEDS:
                        setattr(d, name, z[f'{name}{n}'])
            return out
        except (OSError, ValueError, KeyError, EOFError, __import__('zipfile').BadZipFile):       # half a file, or none of ours
            with contextlib.suppress(OSError):
                file.unlink()
    out = _Drawn.read(w, cell, nets, finest=True)
    with contextlib.suppress(OSError):                                          # a full disk costs the next run its time, and this one nothing
        file.parent.mkdir(exist_ok=True)
        closed.keep(file, lambda f: np.savez(f, **{f'{name}{n}': getattr(d, name) for n, d in enumerate(out) for name in NEEDS}))
        for old in file.parent.glob(f'{of}-*.npz'):
            if old != file:
                old.unlink()
    return out


class Grid:
    """Where a merge lacks drawing that the planes hold. `places`: the worst twenty, or as many as you asked for, the worst first; each has .x, .y, .r,
    .plane, .kept, .strength and .crisp. The worst is what is drawn most strongly and is gone, crisp drawing first. None is soft, and none lies within 40 px of a worse one.
    `all`: every place in the same order, those beside a worse one too, and the soft ones last. `inside`: `places` as fold(w, inside=this) takes them. `cells`: (x, y, plane, kept, strength,
    crisp) of each lost cell, `asked`: how many cells hold drawing that counts. `map`: the merge in grey, [i, j, red green blue], amber on what is lost."""

    def __init__(self, w, a, cell, most=MOST, keep=False):
        half = cell // 2
        nets = [(i, j) for i in (0, half) for j in (0, half)]
        kept = w.__dict__.setdefault('_measured', {})
        if ('nets', cell) not in kept:
            kept['nets', cell] = _reading(w, cell, nets, keep)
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
        self._corner, self._w, self._rgb = corner, w, np.asarray(getattr(a, 'light', a))
        self.all, self.places = self._joined(self.cells, cell), []
        for p in self.all:                                                      # `all` may be long, and the colours of the planes are read for the named ones alone
            if most is None or len(self.places) < most and p.crisp >= SOFT and all(np.hypot(p.x - q.x, p.y - q.y) >= APART for q in self.places):
                self.places.append(p)
        (x0, y0), (h, wide) = corner, self._light.shape
        self.inside = [(p.x, p.y, min(p.r + GROW, p.x - x0, p.y - y0, x0 + wide - p.x, y0 + h - p.y), p.plane) for p in self.places]
        self._ends(w, getattr(a, 'light', a))

    def _ends(self, w, light):
        """Where something goes on past the edge that the mend of a named place would have: the two sharp planes stand for that mend."""
        light, of = np.asarray(light), {n: k for k, n in enumerate(w.numbers)}
        if light.shape != (*w.shape, 3) or not self.places:
            return
        box = [near._box(w, x, y, r + near.ROOM) for x, y, r, _ in self.inside]
        two = [np.zeros((b[0].stop - b[0].start, b[1].stop - b[1].start, 3), np.float32) for b in box]
        for k in sorted({of[p.plane] + d for p in self.places for d in (0, 1)}):
            v = w.planes[k]
            for p, b, t in zip(self.places, box, two):
                if k - of[p.plane] in (0, 1):
                    t += v[b] / 2
        told = {}
        for p, b, t, (x, y, r, _) in zip(self.places, box, two, self.inside):
            told[p] = p._replace(cut=near.cut(*near.way(x, y, r, np.asarray(light[b], np.float32), t, w.where(b[0].start, b[1].start), near.ROOM)))
        self.places, self.all = [told[p] for p in self.places], [told.get(p, p) for p in self.all]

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
                places.append(Place(int(round(x)), int(round(y)), int(np.ceil(r)), int(c[k, 2]), round(float(c[k, 3]), 2), round(float(c[k, 4]), 1), round(float(c[k, 5]), 2),
                                    "a disc's rim" if c[k, 5] < SOFT else ''))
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
            new = [c for c in Grid(w, light, self.cell, 0).cells if c[:2] not in had]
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

    def sheet(self, file, after=None):
        """The named places as rows on a PNG under a new name: the sharp plane, the merge that was asked, `after`, a merge that mends them, as fold(w, inside=this) gave it, or
        what finish(w, light=...) gave; and the last picture again with the edge of the part on it: the mask that the mend used, or without a mend the circle that is asked for.
        All of a row are brightened alike. Sixty places at most: take only(...) of a longer list."""
        w, box = self._w, []
        closed.refuse(file)
        if pathlib.Path(file).exists():
            raise FileExistsError(f'{file} is there already, and nothing is written over: name another')
        if not self.places or len(self.places) > 60:
            raise ValueError(f'a sheet has 1 to 60 places, and here are {len(self.places)}: only(0, 3) takes some of them')
        light = None if after is None else np.asarray(getattr(after, 'light', after))
        for v in (self._rgb, *(() if light is None else (light,))):
            if v.shape != (*w.shape, 3):
                raise ValueError(f'the merges on a sheet are light over the place of the window, {(*w.shape, 3)}, and this is {v.shape}')
        half = min(int(max(q[2] for q in self.inside)) + near.ROOM + 4, 90)
        times, laid = max(180 // (2 * half + 1), 1), getattr(after, 'laid', None)
        for p in self.places:
            i, j = p.y - self._corner[1], p.x - self._corner[0]
            box.append((np.arange(i - half, i + half + 1), np.arange(j - half, j + half + 1)))
        cut = lambda v, b: np.asarray(v[max(b[0][0], 0):b[0][-1] + 1, max(b[1][0], 0):b[1][-1] + 1])
        pad = lambda v, b: np.pad(v, [(max(-int(q[0]), 0), len(q) - n - max(-int(q[0]), 0)) for q, n in zip(b, v.shape)] + [(0, 0)] * (v.ndim - 2))
        shots, of = {}, {n: k for k, n in enumerate(w.numbers)}
        for n in sorted({p.plane for p in self.places}):
            v = w.planes[of[n]]
            shots |= {k: np.array(cut(v, b)) for k, (p, b) in enumerate(zip(self.places, box)) if p.plane == n}
        rows = []
        for k, (p, b, q) in enumerate(zip(self.places, box, self.inside)):
            some = [pad(np.asarray(v, np.float32), b) for v in (shots[k], cut(self._rgb, b), *(() if light is None else (cut(light, b),)))]
            white = max(float(np.percentile(np.stack(some[:2]), 99)), 1)
            some = [cv2.resize(picture(v, 0, white), None, fx=times, fy=times, interpolation=cv2.INTER_NEAREST) for v in some]
            r = np.hypot(b[0][:, None] + self._corner[1] - q[1], b[1] + self._corner[0] - q[0])
            m = (r <= q[2]) if laid is None else pad(cut(laid, b), b) > .5
            m = cv2.resize(m.astype(np.uint8), None, fx=times, fy=times, interpolation=cv2.INTER_NEAREST)
            edge = some[-1].copy()
            cv2.drawContours(edge, cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 255, 0), 1)
            row = np.pad(np.concatenate([np.pad(v, ((0, 0), (0, 4), (0, 0))) for v in (*some, edge)], 1), ((18, 4), (0, 0), (0, 0)))
            words = f'{k}: {p.x},{p.y}  plane {p.plane} | merge' + (' | after' if light is not None else '') + ' | edge' + (f'  cut: {p.cut}' if p.cut else '') + ('  DOUBTFUL' if p.doubt else '')
            cv2.putText(row, words, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
            rows.append(np.ascontiguousarray(row))
        across = max(int(1600 // rows[0].shape[1]), 1)
        rows += [rows[0] * 0] * (-len(rows) % across)
        return save_png(np.concatenate([np.concatenate(rows[k:k + across], 1) for k in range(0, len(rows), across)]), pathlib.Path(file))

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
            said += f' {soft} of them are soft, a blurred glint or a wide hair, and are ' + ('named doubtful.' if any(p.doubt for p in self.places) else 'not named here: .all has them last.')
        if self.places:
            some = self.places[:MOST]
            said += (' The one named:' if len(some) == 1 else f' The worst {len(some)}, what is drawn most strongly and is gone first:')
            said += ''.join(f'\n  {k}: {p.x}, {p.y}  plane {p.plane}, strength {p.strength:.0f}, kept {p.kept:.2f}' + (f'  DOUBTFUL: {p.doubt}' if p.doubt else '') + (f'  cut: {p.cut}' if p.cut else '') for k, p in enumerate(some))
            said += ('\nLook at each beside its plane before you mend: lost(w, (x, y), size=60, plane=..., shots=False). A mend at the rim of a blurred glint lays a blurred '
                     'disc over a sharp one. fold(w, inside=this.only(0, 3)) mends the ones that you chose. this.sheet(\'file.png\') draws them all, after=that fold too.'
                     '\nA lost hair stands far down in .all: near it, x and y its place, type [p for p in this.all if (p.x - x)**2 + (p.y - y)**2 < 150**2][:20]')
        return said

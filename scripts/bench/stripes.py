"""stripes: a grid of lines two pixels apart, found in a finished picture or in a master, with nothing beside it.

The merge writes it beside bright glints: neighbouring sites of the sensor end a little apart, one px on and one off.
`nets.py` finds the same fault with the planes of a window in hand, as a pattern that no plane holds. A finished picture
has no planes. So here the pattern itself is the measure: light that goes one up, one down, and keeps step over ten px or
more. Its record: `experiments/quality-fixes-2026-12-18/qf-stripes`."""
import pathlib

import cv2
import numpy as np

from . import closed, photograph as ph
from .help import call

CELL = 8                                            # px: a cell; it is asked at its four quarters
OVER = 2.                                           # %: from what strength on a cell counts
# A field: px along the alternation, px across it, and how pure the grid must be there: the mean of what goes up and
# down in step, over the root of the mean square of all that is so fine. Of the two the small one finds narrow grids,
# and the large one grids on skin with drawing of its own. Noise of 10 % reached neither in 20,164 cells.
FIELDS = ((10, 8, .82), (18, 16, .55))
CHEQUER = .09                                       # so much purer a chequer must be: the two greens of a shot write one
GROWS = .7                                          # a cell that touches a found one, or another such, counts from so pure on
EVEN, LINES = .35, .87                              # and so many of the lines (the second) must each have so much of that mean
                                                    # (the first): beside two hairs four px apart only six or eight of ten have
LEAST, ROUGH = .001, .003                           # and from how much of white, in the root of the light: a third of one step
                                                    # of 255; and in a picture of 8 bits, whose own rounding makes less
DIM = .03                                           # root of the light, 1 is white: darker cells are not looked at
KINDS = ('columns', 'rows', 'chequer')
ROWS, EDGE = 512, 32                                # rows of the file at a time, and px beside them
WHITE = 97.                                         # %: of a master's px so many are darker than its white
ROOM, TIMES, SHEET, TALL = 64, 4, 1240, 2400        # px of a place on a sheet, how many times as large, and the sheet
INK, AMBER = (230, 224, 212), (237, 153, 31)


def _step(v, axis):
    """What is left of the light when its slope is off: half of the pixel less the mean of its two neighbours. An alternation of a gives a."""
    k = np.float32([-.25, .5, -.25])
    return cv2.sepFilter2D(v, -1, k if axis else np.float32([1]), np.float32([1]) if axis else k, borderType=cv2.BORDER_REFLECT_101)


def _turned(kind, shape, x=0, y=0):
    """+1 and -1, as the kind goes, for a piece whose first px is x, y."""
    i, j = (1 - 2 * ((np.arange(n) + k) % 2).astype(np.float32) for n, k in zip(shape, (y, x)))
    return [np.broadcast_to(j, shape), np.broadcast_to(i[:, None], shape), i[:, None] * j][kind]


def _light(v, i, j):
    return np.maximum(cv2.boxFilter(v.max(2), -1, (10, 10))[np.ix_(i, j)], 1e-6)


def grid(v, i, j, over=OVER, least=LEAST):
    """At the px of rows i and columns j, 16 px or more from the rim: (the strength of each kind, % of the light there,
    [.., .., 3], 0 where there is none; where it is pure enough to be found by itself; where lines stand as pure and even,
    but change step in the middle). `v`: the root of the light, [y, x, colours], 1 is white. The third is what chance gives
    as often: it does not know which px is even."""
    v = np.maximum(np.asarray(v, np.float32), 0)
    light = _light(v, i, j)
    least = np.maximum(over / 100 * light, least)
    out, found, chance = np.zeros((len(i), len(j), 3), np.float32), np.zeros((len(i), len(j)), bool), np.zeros((len(i), len(j)), bool)
    colours = [v[..., c] for c in range(v.shape[2])] + ([v.mean(2)] if v.shape[2] > 1 else [])
    for kind in range(3):
        turned, down, more = _turned(kind, v.shape[:2]), kind == 1, CHEQUER if kind == 2 else 0
        for c in colours:
            d = _step(c, 0 if down else 1)
            d = (_step(d, 0) if kind == 2 else d) * turned
            for small, (long, side, pure) in zip((True, False), FIELDS):
                box = lambda a, along: cv2.boxFilter(a, -1, (side, along) if down else (along, side), borderType=cv2.BORDER_REFLECT_101)
                lines = box(d, 1)                                       # each line, over `side` px of it
                e = np.stack([lines[np.ix_(i + k, j)] if down else lines[np.ix_(i, j + k)] for k in range(-(long // 2), long - long // 2)], -1)
                all_ = np.sqrt(np.maximum(box(d * d, long)[np.ix_(i, j)], 0))
                for slips in (False, True):
                    u = e * np.repeat(np.float32([1, -1]), long // 2) if slips else e
                    m = np.abs(u.mean(-1))
                    sure = (m >= least) & (m >= ((GROWS if small and not slips else pure) + more) * all_)
                    if not sure.any():
                        continue
                    sure &= (u * np.sign(u.mean(-1))[..., None] >= EVEN * m[..., None]).mean(-1) >= LINES
                    if slips:
                        chance |= sure
                    else:
                        out[..., kind] = np.maximum(out[..., kind], np.where(sure, 100 * m / light, 0))
                        found |= sure & (m >= (pure + more) * all_)
    return out, found, chance


def _file(what):
    path = pathlib.Path(getattr(what, 'master', what))
    return path / 'master.tiff' if path.is_dir() else path


class _Read:
    """A picture in strips of upright px, as the root of its light, 1 for white. `size`, upright; `strips(rows, edge)`; `cut(x, y, wide, high)`."""

    def __init__(self, what, white=None):
        self.turn, self.master, a = 0, False, what
        if isinstance(what, np.ndarray) or isinstance(getattr(what, 'light', None), np.ndarray) and not hasattr(what, 'master'):
            a = what if isinstance(what, np.ndarray) else what.light       # an array, or what fold and finish gave
        elif hasattr(what, 'crop'):
            a = what.whole()                                                # what develop gave
        else:
            path = _file(what)
            if not path.is_file():
                raise FileNotFoundError('there is no picture there: give a file, the folder of a master, a photograph, a picture or an array')
            if path.suffix.lower() in ('.tif', '.tiff'):
                a, self.master = ph.opened(path), ph.is_master(path)
                if self.master:
                    self.turn = what.turn if hasattr(what, 'turn') else ph.Stack(*ph._named(str(path))).turn
            else:
                a = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_ANYDEPTH)
                if a is None:
                    raise ValueError('that file is no picture that can be read: give a TIFF, a JPEG or a PNG')
                a = a[..., ::-1]
        if a.ndim == 2:
            a = a[..., None]
        if a.ndim != 3 or a.shape[2] not in (1, 3):
            raise ValueError(f'a picture is [y, x] or [y, x, 3], and this one is {a.shape}')
        if min(a.shape[:2]) < 2 * EDGE:
            raise ValueError(f'a picture of {a.shape[1]} x {a.shape[0]} px is too small: {2 * EDGE} px a side at least')
        self.a, self.coded = a, a.dtype.kind in 'ui'
        self.least = ROUGH if a.dtype == np.uint8 else LEAST
        self.size = a.shape[:2] if self.turn % 2 else a.shape[1::-1]
        if self.coded:
            self.white = float(np.iinfo(a.dtype).max)
        else:
            some = np.asarray(a[::max(len(a) // 400, 1), ::max(a.shape[1] // 400, 1)], np.float32)
            self.white = float(white or np.nanpercentile(some.max(2), WHITE))
            if not self.white > 0:
                raise ValueError('that picture has no light')

    def root(self, a):
        a = np.maximum(np.nan_to_num(np.asarray(a, np.float32)), 0) / self.white
        return a ** 1.1 if self.coded else np.sqrt(a)       # codes are light to the power of 1/2.2 already

    def strips(self, rows=ROWS, edge=EDGE):
        """(the piece, x and y of its first px, x0, y0, x1, y1 of what of it is new)."""
        n, (w, h), k = len(self.a), self.size, self.turn % 4
        for lo in range(0, n, rows):
            hi = min(lo + rows, n)
            a, b = max(lo - edge, 0), min(hi + edge, n)
            at = lambda s, e: [(0, s, w, e), (s, 0, e, h), (0, h - e, w, h - s), (w - e, 0, w - s, h)][k]       # x0, y0, x1, y1 upright
            yield self.root(np.ascontiguousarray(np.rot90(self.a[a:b], k))), *at(a, b)[:2], *at(lo, hi)

    def cut(self, x, y, wide, high):
        w, h = self.a.shape[1], self.a.shape[0]
        a, b, c, d = [(y, y + high, x, x + wide), (x, x + wide, w - y - high, w - y), (h - y - high, h - y, w - x - wide, w - x),
                      (h - x - wide, h - x, y, y + high)][self.turn % 4]
        return np.ascontiguousarray(np.rot90(np.asarray(self.a[a:b, c:d]), self.turn))


class Stripes:
    """Where a picture has lines two px apart. `count`, how many cells of 8 px; `looked`, how many were bright enough to be asked; `share`, the one over the other;
    `chance`, in how many the lines stand as even but change step in the middle, which is as often as chance gives a false
    cell; `cells`, one dict a cell, the strongest first: 'x' and 'y', its middle, 'kind', 'columns', 'rows' or 'chequer',
    'strength', how far a line stands from the middle between two, % of the light there, in the root of the light, and
    'steps', the same of 255 from black to white: under one nobody sees it; `faint`, how many cells have less than one step;
    `places`, cells that touch, as one: 'x' and 'y' of its strongest cell, 'cells', 'kind', 'strength'; `middle`, the
    strength of the middle cell; `size`, wide and high; `files`, the sheets and the map."""

    def __init__(self, **what):
        self.__dict__.update(what)

    def __repr__(self):
        out = [f'{self.count} cells of {CELL} px have lines two px apart, of {self.looked} looked at ({self.share:.3%}), in {len(self.places)} places. '
               f'By chance some {self.chance} would.']
        if self.count:
            n = {k: sum(c['kind'] == k for c in self.cells) for k in KINDS}
            out.append(f'  The strength is {self.middle:.1f} % of the light at the middle cell and {self.cells[0]["strength"]:.1f} % at the most; '
                       + ', '.join(f'{v} {k}' for k, v in n.items() if v) + '.' + (f' In {self.faint} the line is less than one step of 255.' if self.faint else ''))
        out += [f'  {p["x"]}, {p["y"]}: {p["cells"]} cells, {p["kind"]}, {p["strength"]:.1f} %' for p in self.places[:8]]
        if len(self.places) > 8:
            out.append(f'  and {len(self.places) - 8} more: .places has them all.')
        if self.files:
            out.append(f'  {len(self.files)} files: {self.files[0].name} and on.')
        return '\n'.join(out)

    def mask(self, grow=12, soft=4):
        """How much of another master goes in there, for `mix`: 255 at each cell and `grow` px about it, with a soft edge of `soft` px outside that."""
        w, h = self.size
        off = np.full((h, w), 255, np.uint8)
        for c in self.cells:
            off[max(c['y'] - CELL // 2, 0):c['y'] + CELL // 2, max(c['x'] - CELL // 2, 0):c['x'] + CELL // 2] = 0
        if not self.count:
            return np.zeros((h, w), np.uint8)
        far = cv2.distanceTransform(off, cv2.DIST_L2, 5)
        return (np.clip((grow + soft - far) / max(soft, 1e-6), 0, 1) * 255).astype(np.uint8)

    def also(self, other, move=(0, 0)):
        """The cells that another picture has too, in the same cell or one beside it. `move`: what is added to x, y of this one to come to the other's, where the frames part."""
        there = {(c['x'] // CELL, c['y'] // CELL) for c in other.cells}
        near = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        return [c for c in self.cells if any(((c['x'] + move[0]) // CELL + i, (c['y'] + move[1]) // CELL + j) in there for i, j in near)]


def _joined(cells):
    """Lists of cells that touch, also by a corner; in each they stand as they stood."""
    if not cells:
        return []
    ij = np.array([(c['y'] // CELL, c['x'] // CELL) for c in cells])
    m = np.zeros(ij.max(0) + 1, np.uint8)
    m[tuple(ij.T)] = 1
    _, labels = cv2.connectedComponents(m, None, 8, cv2.CV_32S)
    out = {}
    for c, n in zip(cells, labels[tuple(ij.T)]):
        out.setdefault(int(n), []).append(c)
    return list(out.values())


def _places(cells):
    """Cells that touch, as one place: its strongest cell, which comes first, and how many they are."""
    return sorted(({**p[0], 'cells': len(p)} for p in _joined(cells)), key=lambda p: (-p['cells'], -p['strength']))


def without(v):
    """The picture less the grid, and nothing else: at each px what goes one up, one down there, averaged over some 12 px, is taken off. `v`: [y, x, colours],
    any scale. What is finer than that, or keeps no step, stays."""
    v = np.array(v, np.float32)
    for kind in range(3):
        turned = _turned(kind, v.shape[:2])
        for c in range(v.shape[2]):
            d = _step(v[..., c], 0 if kind == 1 else 1)
            d = (_step(d, 0) if kind == 2 else d) * turned
            v[..., c] -= turned * cv2.GaussianBlur(d, (0, 0), 3)
    return v


def _tile(read, x, y):
    w, h = read.size
    x, y = int(np.clip(x - ROOM // 2, 0, w - ROOM)), int(np.clip(y - ROOM // 2, 0, h - ROOM))
    a = read.root(read.cut(x, y, ROOM, ROOM))
    a = np.broadcast_to(a, (*a.shape[:2], 3))
    a = np.clip(a / max(float(np.quantile(a, .99)), .05), 0, 1) ** (1 / 1.1)
    return (a * 255).round().astype(np.uint8).repeat(TIMES, 0).repeat(TIMES, 1)


def _draw(s, pictures, folder, most):
    """The places, the largest first, each in every picture; and a map."""
    from .look import save
    side, line, files = ROOM * TIMES, 22, []
    text = lambda p, words, x, y, size=.45: cv2.putText(p, str(words).encode('ascii', 'replace').decode(), (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, INK, 1, cv2.LINE_AA)
    across = max(1, (SHEET - 10) // (len(pictures) * (side + 2) + 10))
    down = (TALL - 40) // (side + line + 8)
    todo = s.places[:most]
    for n in range(0, len(todo), across * down):
        some = todo[n:n + across * down]
        page = np.full((40 + -(-len(some) // across) * (side + line + 8), SHEET, 3), 24, np.uint8)
        text(page, ' | '.join(pictures) + f'   {TIMES} times as large, each place as bright as it can be', 10, 26, .5)
        for k, p in enumerate(some):
            x, y = 10 + k % across * (len(pictures) * (side + 2) + 10), 40 + k // across * (side + line + 8)
            text(page, f'{p["x"]},{p["y"]}: {p["cells"]} cells, {p["kind"]}, {p["strength"]:.1f} %', x, y + 15)
            for i, r in enumerate(pictures.values()):
                page[y + line:y + line + side, x + i * (side + 2):x + i * (side + 2) + side] = _tile(r, p['x'], p['y'])[:, :SHEET - x - i * (side + 2)]
        files.append(folder / f'stripes-{len(files) + 1:02d}.png')
        with closed.new(files[-1]) as f:
            save(f, page)
    first, (w, h) = next(iter(pictures.values())), s.size
    k = max(1, -(-max(w, h) // 1400))
    small = np.zeros((-(-h // k), -(-w // k), 3), np.float32)
    for v, x, y, x0, y0, x1, y1 in first.strips():
        i, j = np.arange(-(-y0 // k), -(-y1 // k)), np.arange(-(-x0 // k), -(-x1 // k))
        small[np.ix_(i, j)] = v[np.ix_(i * k - y, j * k - x)]
    small = (np.clip(small, 0, 1) * 150 + 10).astype(np.uint8)
    for c in s.cells:
        cv2.circle(small, (c['x'] // k, c['y'] // k), 3, AMBER, -1)
    files.append(folder / 'map.png')
    with closed.new(files[-1]) as f:
        save(f, small)
    return files


@call
def stripes(picture, out=None, *, beside=None, inside=None, over=OVER, white=None, most=60):
    """Finds a fine grid in a picture: lines of light two pixels apart, that no shot has.

    When: At three times I see little grids beside the bright bumps, like woven cloth. Where are they all, and does my newer picture still have them?
    Changes: nothing without out=. With it, sheets and a map go into a new folder. Delete it, and nothing is left. It never asks.
    Group: Beside the calls
    Asked as: fine grid, grid of lines, lines two pixels apart, stripes, striped, mesh, net, glint net, zipper, woven, cloth, fabric, chequerboard, checkerboard, every other
        pixel, one pixel on and one off, comb, moire, screen door, pattern beside glints, count the grid, does the finished picture have a grid
    Arguments:
        picture (a master, a finished picture, a photograph or an array): what is searched: a file, a folder that holds a master.tiff, what stack, develop, fold
            or finish gave, or [y, x, 3]. Whole numbers are taken for a finished picture, others for light.
        out (a new folder): where the sheets go: stripes-01.png and on, each place four times as large, the largest first, and map.png, the whole
            with a dot for each cell.
        beside ({name: picture}): more pictures of the same frame, shown beside each place on the sheets. out= needs to be given.
        inside (a mask of the picture): only cells whose middle lies in it are asked. [y, x], over half is in.
        over (%): from what strength on a cell counts. 2 finds the grid of the green scarab, whose middle strength is 3.5.
        white (light): what counts as white in light. Without it 97 % of the px are darker, near what the finishes of three
            animals showed as white. It sets only how dark is too dark to be asked.
        most (a number): how many places the sheets show.
    Example:
        import numpy
        a = numpy.full((200, 240, 3), .2, numpy.float32)          # smooth skin in light
        a *= 1 + .1 * numpy.random.default_rng(1).normal(size=(200, 240, 1)).astype('f4') ** 2
        a[80:112, 60:100] *= numpy.where(numpy.arange(40) % 2, 1.2, .8)[None, :, None]        # columns planted, two px apart
        s = stripes(a)
        print(s)
        s.places[0]
    Gives: .count, .share, .cells, .places, .middle, .chance and .files. help(s) says what each is. s.mask(grow=12) is what
        mix takes, to lay another master over those places. s.also(t) names the cells that another picture has too. A cell
        is named where the light goes one px up and one px down, in step, over 10 px along and 8 across, or over 18 and 16:
        by over 2 % of the root of the light there, in nine lines of ten, and as most of all that is so fine there. Each
        colour is asked by itself, and their mean.
    Costs: reads the picture once, in strips, and holds a packed file whole: 0.4 GB for 60 million px. No card.
    Cannot: tell who wrote the grid. UPWARDS it is fooled by real scales or hairs that stand two px apart, level, upright or
        up to eight degrees off, over ten px, and by a picture that was enlarged twice without smoothing; .chance does not
        count those. DOWNWARDS it misses much: a small patch (of 60 planted, 8 px wide, it finds none; 12 px 45, 16 px 52,
        24 px 60), a grid weaker than 2 %, one on skin whose own fine drawing is stronger, and every grid in a picture that
        was made smaller. So 0 means no plain grid, and no more. Its count is no other measure's: it asks each colour by
        itself, and takes weaker cells beside a sure one, so one that asks the mean of the colours gives other cells.
        A single shot has a few false or true chequers of its own. Say whether an eye sees it: blind does. With the planes
        of a window in hand price finds the same fault as a pattern that no plane holds.
    Near: mix, pieces, price, look, sheet
    """
    if beside and out is None:
        raise ValueError('beside= is for the sheets: give out=, a new folder, too')
    if not over > 0:
        raise ValueError(f'over= is a strength in %, more than 0, and {over} is not')
    read = _Read(picture, white)
    w, h = read.size
    others = {str(n): _Read(p) for n, p in (beside or {}).items()}
    for n, r in others.items():
        if r.size != read.size:
            raise ValueError(f'the picture {n!r} is {r.size[0]} x {r.size[1]} px, and the one that is searched {w} x {h}: they must be of one frame')
    if inside is not None:
        inside = np.asarray(inside)
        if inside.shape != (h, w):
            raise ValueError(f'inside= is {inside.shape[::-1]}, and the picture {w} x {h}: it must have each px')
        inside = inside > (127 if inside.dtype == np.uint8 and inside.max() > 1 else .5 if inside.dtype != bool else False)
    cells, looked, chance = [], 0, 0
    for v, x, y, x0, y0, x1, y1 in read.strips():
        i, j = (np.arange(-(-lo // CELL), -(-hi // CELL)) for lo, hi in ((y0, y1), (x0, x1)))        # the cells that begin in this strip
        i, j = i[(i >= EDGE // CELL) & (i < (h - EDGE) // CELL)], j[(j >= EDGE // CELL) & (j < (w - EDGE) // CELL)]
        if not len(i) or not len(j):
            continue
        middle = lambda k: k * CELL + CELL // 2
        light = _light(v, middle(i) - y, middle(j) - x)
        lit = light > DIM
        if inside is not None:
            lit &= inside[np.ix_(middle(i), middle(j))]
        looked += int(lit.sum())
        if not lit.any():
            continue
        quarters = lambda k: (k[:, None] * CELL + np.array([CELL // 4, 3 * CELL // 4])).ravel()
        a, found, odd = grid(v, quarters(i) - y, quarters(j) - x, over, read.least)
        a = a.reshape(len(i), 2, len(j), 2, 3).max((1, 3)) * lit[..., None]
        found, odd = (b.reshape(len(i), 2, len(j), 2).any((1, 3)) & lit for b in (found, odd))
        chance += int(odd.sum())
        for p, q in zip(*np.nonzero(a.max(2))):
            most = float(a[p, q].max())
            cells.append({'x': int(middle(j[q])), 'y': int(middle(i[p])), 'kind': KINDS[int(a[p, q].argmax())], 'strength': round(most, 2),
                          'steps': round(most / 100 * float(light[p, q]) * 255, 1), 'found': bool(found[p, q])})
    cells = [{k: v for k, v in c.items() if k != 'found'} for p in _joined(cells) if any(c['found'] for c in p) for c in p]
    cells.sort(key=lambda c: -c['strength'])
    s = Stripes(count=len(cells), looked=looked, share=len(cells) / max(looked, 1), chance=chance, cells=cells,
                places=_places(cells), size=(w, h), files=[], faint=sum(c['steps'] < 1 for c in cells),
                middle=float(np.median([c['strength'] for c in cells])) if cells else 0.)
    if out is not None:
        folder = closed.folder(pathlib.Path(out))
        folder.mkdir(parents=True, exist_ok=True)
        if any(folder.iterdir()):
            raise FileExistsError('that folder holds something already: take a new name')
        s.files = _draw(s, {'the picture': read, **others}, folder, int(most))
    return s

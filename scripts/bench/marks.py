"""What lies on a page: the pen that an agent's code draws with, and the marks that every writer takes. No call lives here.

A pen's marks are kept as lines, areas and words, in the numbers they were drawn in, so that a hand can move one while no
code runs. `Line`, `Area`, `Words` and `Image` are the same marks laid out: millimetres of the page, nothing left to decide.
"""
from typing import NamedTuple

import numpy as np

from .faces import FACES

COLOURS = {                                         # sRGB; the first is for a dark page, the second for a light one
    'ink': ((230, 224, 212), (28, 27, 25)), 'dim': ((158, 155, 148), (112, 109, 103)), 'hair': ((128, 128, 122), (140, 138, 132)),
    'amber': ((237, 153, 31), (190, 110, 0)), 'blue': ((104, 164, 232), (32, 92, 168)), 'white': ((255, 255, 255),) * 2,
    'black': ((0, 0, 0),) * 2}


class Line(NamedTuple):
    points: np.ndarray                              # [n, x y] in mm
    width: float
    rgb: tuple
    strength: float
    dash: tuple | None
    pane: str
    key: str


class Area(NamedTuple):
    points: np.ndarray
    rgb: tuple
    strength: float
    pane: str
    key: str


class Words(NamedTuple):
    at: tuple                                       # the beginning of the line, on the line that letters stand on
    text: str
    line: list                                      # (letter, x in mm from there)
    wide: float
    size: float                                     # points
    face: str
    rgb: tuple
    strength: float
    turn: float                                     # degrees, clockwise
    pane: str
    key: str


class Image(NamedTuple):
    box: tuple                                      # left, top, width, height
    codes: np.ndarray                               # sRGB, 16 bits
    cover: np.ndarray | None                        # 0 to 1, how much of each pixel it hides; None: all
    strength: float
    pane: str
    key: str


class Sheet(NamedTuple):
    """All that one pane, or some, lay on a page, seen from the side: `way`, six numbers that lead a place of the page to one of the
    drawing, X = a x + b y + c and Y = d x + e y + f, in mm."""
    marks: list
    way: tuple
    size: tuple                                     # of the page that they lie on, in mm
    pane: str
    key: str


def colour(what):
    """A colour as somebody typed it, checked: a name, '#ed991f', or red, green, blue from 0 to 1."""
    if isinstance(what, str):
        if what in COLOURS:
            return what
        if len(what) == 7 and what[0] == '#':
            int(what[1:], 16)
            return what.lower()
        raise ValueError(f'no colour is called {what!r}. There are {", ".join(COLOURS)}, "#ed991f", or three numbers from 0 to 1')
    three = [float(v) for v in what]
    if len(three) != 3 or not all(0 <= v <= 1 for v in three):
        raise ValueError('a colour of numbers is red, green, blue, each from 0 to 1')
    return '#' + ''.join(f'{round(v * 255):02x}' for v in three)


def rgb(what, light=False):
    """A checked colour as three numbers from 0 to 1. `light` for a page that is pale: ink is dark there."""
    if what in COLOURS:
        return tuple(v / 255 for v in COLOURS[what][light])
    return tuple(int(what[i:i + 2], 16) / 255 for i in (1, 3, 5))


def source(what):
    """Where a word comes from, checked."""
    if what is None or what in ('seen', 'open'):
        return what
    kind, _, who = str(what).partition(':')
    if kind in ('record', 'given') and who.strip():
        return f'{kind}: {who.strip()}'
    raise ValueError(f"source={what!r}: a word is 'seen' (read off the picture, unchecked), 'record: which one', 'given: by whom', "
                     "or 'open' (nobody has said yet). A title needs none")


def points(what, least=1):
    out = np.asarray(what, np.float64)
    if out.ndim != 2 or out.shape[1] != 2 or len(out) < least or not np.isfinite(out).all():
        raise ValueError(f'a list of {least} or more x, y is wanted, [(x, y), ...]')
    if np.abs(out).max() > 1e6:
        raise ValueError(f'a place at {np.abs(out).max():.3g} lies far outside every picture and every page')
    return [[float(x), float(y)] for x, y in out]


def number(what, name, least=0.0, most=float('inf')):
    v = float(what)
    if not least <= v <= most:
        raise ValueError(f'{name} is a number from {least:g}' + (f' to {most:g}' if np.isfinite(most) else ' on') + f', not {what}')
    return v


def one_of(what, name, known):
    if what not in known:
        raise ValueError(f'{name}={what!r}: it is one of {", ".join(map(repr, known))}')
    return what


class Pen:
    """What a function of yours draws with. Hung on a picture, a place is the master's x, y; else millimetres of the page.
    Widths are always mm, and type is in points. Every mark may have a `name=`: then a hand's change stays with it
    even when your code draws in another order. `S`, the photograph; `box`, left, top, width, height of the pane in mm; `at(x, y)`,
    where a place lies on the page, in mm."""

    _called = 'pen'

    def __init__(self, page, on):
        self._page, self._on, self.marks, self._many = page, on, {}, {}
        self.S = page.S

    @property
    def box(self):
        """Left, top, width, height in mm: of the picture that this pane hangs on, or of the page."""
        return self._page.box(self._on) if self._on else (0.0, 0.0, *self._page.size)

    def at(self, x, y):
        """Where a place lies on the page, in mm."""
        return self._page.at(self._on, x, y) if self._on else (x, y)

    def _add(self, name, mark):
        kind = mark['mark']
        n = self._many[kind] = self._many.get(kind, 0) + 1
        key = str(name) if name else f'{kind} {n}'
        if key in self.marks:
            raise ValueError(f'two marks of one pane are called {key!r}')
        self.marks[key] = mark | ({'named': True} if name else {})
        return key

    def line(self, points, width=0.1, colour='amber', *, dash=None, closed=False, ends=None, strength=1, name=None):
        """A line through `points`, [(x, y), ...]. `width` and `dash=(line, gap)` in mm, `closed=True` joins its ends,
        `ends='arrow'` gives its last one a point."""
        return self._add(name, {'mark': 'line', 'points': _points(points, 2), 'width': number(width, 'width', .01, 50),
                                'colour': _colour(colour), 'closed': bool(closed),
                                'dash': [number(v, 'dash', .01) for v in dash] if dash else None,
                                'ends': one_of(ends, 'ends', (None, 'arrow')), 'strength': number(strength, 'strength', 0, 1)})

    def area(self, where, colour='amber', strength=0.3, *, values=None, name=None):
        """A place filled: `where` is a list of points or a mask. `values=`, an array, makes a map of it: the more, the
        denser; below zero in blue."""
        mark = {'mark': 'area', 'colour': _colour(colour), 'strength': number(strength, 'strength', 0, 1)} | self._where(where)
        if values is not None:
            mark['values'] = self._page.shelve(values, 'values', keep=True)
        return self._add(name, mark)

    def words(self, text, at, *, size=8, face='serif', colour='ink', turn=0, align='left', source=None, name=None):
        """Words that begin at `at`, on the line that letters stand on. `size` in points, `face` one of serif, italic,
        narrow, narrow bold; `turn` in degrees, clockwise; `source` says where they come from."""
        return self._add(name, {'mark': 'words', 'text': str(text), 'at': points([at])[0], 'size': self._page.type_size(size),
                                'face': one_of(face, 'face', tuple(FACES)), 'colour': _colour(colour), 'turn': float(turn),
                                'align': one_of(align, 'align', ('left', 'middle', 'right')), 'source': _source(source)})

    def picture(self, what, box, *, at=None, size=None, name=None):
        """A picture in `box`, left, top, width, height in mm of the page: the photograph, a kept name, a file or an array;
        with `at=` and `size=` one place of it, `size` pixels of the master wide."""
        self._page._fits({'kind': 'picture', 'box': _box(box, 3)})
        return self._add(name, {'mark': 'picture', 'of': self._page.shown(what), 'box': _box(box, 3),
                                'at': at and points([at])[0], 'size': size and number(size, 'size', 1)})

    def behind(self, where, *, gain=1.0, tint=None, name=None):
        """The light under this pane, at a place: `gain` times as much of it, `tint` a colour that it passes through. The
        photograph itself is not touched."""
        if not self._on:
            raise ValueError('behind changes the light of a picture: hang the pane on one, on=')
        return self._add(name, {'mark': 'behind', 'gain': number(gain, 'gain', 0, 1000), 'tint': tint and _colour(tint)}
                         | self._where(where))

    def _where(self, where):
        if isinstance(where, np.ndarray) and where.ndim == 2 and where.shape[1] != 2:
            if not self._on:
                raise ValueError('a mask lies on a picture: hang the pane on one, on=')
            return {'mask': self._page.shelve(where, 'mask')}
        return {'points': points(where, 3)}


_colour, _source, _points = colour, source, points   # the pen's own arguments have these names


def _box(what, least=2):
    box = [float(v) for v in what]
    if not least <= len(box) <= 4 or not np.isfinite(box).all() or any(v <= 0 for v in box[2:]):
        raise ValueError(f'box={tuple(what)}: left, top, width, height in mm' + ('' if least > 2 else '; for words left and top do'))
    if np.abs(box).max() > 1e5:
        raise ValueError(f'box={tuple(what)} lies far outside every page: it is in millimetres')
    return box


box = _box

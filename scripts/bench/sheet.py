"""sheet: titled rows of small pictures for a telephone, the same place in every column, one display for a row."""
import pathlib
import re

import numpy as np

from . import _same_place, closed, draw, faces
from . import page as leaf
from .detail import blur
from .help import call
from .look import _curve, _shown, _side, save
from .marks import Image, Words

LEAST = 60                                          # pixels: a column no narrower
WIDE, GAP = 1224, 12                                # pixels: what a telephone shows without making it smaller, three across
K = 1 / faces.PT                                    # pixels a millimetre of the writer, so that a type of 20 points is 20 pixels
INK, DIM, TITLE = (.92, .92, .92), (.66, .66, .66), (.96, .82, .43)
HOW = {'as it is': 0, '2 stops brighter': 2, '2 stops darker': -2}
ARRAY = 'an array of light'                         # which cannot say what it is
KEPT_OFF = ', whose own words are kept off this sheet'
MERGE, SEEN = 'a merge, before the glint layer, the restoration and the tone', 'as Strehl develops it'
HELD = 'finished pictures, each as it was made'    # one display with SEEN: what `through` gave and files, which no Develop made whole


class Told(str):
    """What a sheet says of a picture; `full`, what the picture says of itself, with names that must not leave the house."""

    def __new__(cls, words, full):
        self = super().__new__(cls, words)
        self.full = full
        return self


class _Column:
    """One column: its name, and for each row what stands there."""

    def __init__(self, name, what, rows):
        self.name = name
        self.sides = list(what) if isinstance(what, (list, tuple)) else [what] * rows
        if len(self.sides) != rows:
            raise ValueError(f'the column {name!r} is a list of {len(self.sides)}, and there are {rows} rows: give one for each, or one for all')


class _Bare:
    """Light that a window's place has: a merge or a plane, cut at its own x, y."""

    def __init__(self, a, w, said):
        self.a, self.w, self.words, self.flat, self.coded, self.white, self.picture = a, w, said, False, False, 1.0, None

    def crop(self, rect):
        x, y, wide, high = rect
        x0, y0 = self.w.where(0, 0)
        i, j = y - y0, x - x0
        if min(i, j) < 0 or i + high > self.a.shape[0] or j + wide > self.a.shape[1]:
            raise ValueError(f'{wide} x {high} px at {x}, {y} are not all in the window\'s place, which begins at {x0}, {y0} and is '
                             f'{self.a.shape[1]} x {self.a.shape[0]}: open it larger, or take a smaller size=')
        cut = self.a[i:i + high, j:j + wide]
        if not np.isfinite(cut).all():                  # one such value would make the white of the row none, and every column black
            raise ValueError(f'holds {int((~np.isfinite(cut)).sum())} values that are no number in the {wide} x {high} px at {x}, {y}')
        return cut


class _Through:
    """What `through` gave: a finished picture that knows the address of its first pixel. Beyond it, to the edge of the photograph, it is black."""
    S, flat, coded, kind = None, False, True, HELD

    def __init__(self, t):
        self.t, self.picture = t, self

    def size(self):
        return tuple(self.t.S.size)

    def crop(self, rect):
        x, y, wide, high = rect
        i, j, codes, out = y - self.t.corner[1], x - self.t.corner[0], self.t.codes, np.zeros((high, wide, 3), np.uint16)
        part = codes[max(i, 0):max(i + high, 0), max(j, 0):max(j + wide, 0)]
        out[max(-i, 0):max(-i, 0) + part.shape[0], max(-j, 0):max(-j, 0) + part.shape[1]] = part
        return out

    def words(self):
        t = self.t
        plain = 'a finished picture' + (f' with other light laid in: {len(t.laid)} part{"s" * (len(t.laid) != 1)}' if t.laid else '')
        return _may_leave('; '.join([plain, *t.marks]), plain + KEPT_OFF, t.S)


class Cuts:
    """Squares of finished pictures that were cut out before, as a deck of `judge` keeps them: {(x, y) of the middle: codes of 16 bits}.
    `words`: what the foot says of the picture they are from; `kind`: how they were made ready for the eye; `note`: what the foot says
    of all columns, where that is not one light."""
    S = None
    flat, coded = False, True

    def __init__(self, cuts, size, words, kind, note=None):
        self.cuts, self._size, self.words, self.kind, self.picture = cuts, size, words, kind, self
        self.note = note or 'All columns of a row show the same x, y in one light.'

    def size(self):
        return self._size

    def crop(self, rect):
        x, y, wide, high = rect
        for (a, b), c in self.cuts.items():
            i, j = y - (b - c.shape[0] // 2), x - (a - c.shape[1] // 2)
            if min(i, j) >= 0 and i + high <= c.shape[0] and j + wide <= c.shape[1]:
                return c[i:i + high, j:j + wide]
        raise ValueError(f'{wide} x {high} px at {x}, {y} were not kept')


def _names(S):
    """The names of the folders that the photograph lies in, and of its masters."""
    paths = [pathlib.PurePath(p) for p in [S.master, S.folder, *S.renders, S.entry.get('path')] if p]
    return {n for p in paths for n in (*p.parent.parts, p.stem) if len(n) > 4 and n != 'master'}


def _named(words, S):
    """Whether words hold the name of a folder that a photograph lies in, or of its master."""
    return S is not None and any(re.search(rf'(?<![\w-]){re.escape(part)}(?![\w-])', words, re.I) for part in _names(S))


def _may_leave(words, instead, S=None):
    """The words, or others where these hold what must not leave the house: the value of a switch may be a path."""
    try:
        leaf.check_words(S, words=words)
        if _named(words, S):
            raise ValueError
        return words
    except ValueError:
        return Told(instead, words)


def its_light(what, placed=False):
    """What was done to the light of a picture, a photograph or a file, and what it still owes, in words that may leave the house; ''
    for nothing. `placed`: a finished place, which lies over the photograph's own master, so that one's marks are not its. The figures of
    a hash look like a serial number: they stay in the picture's record."""
    from . import history
    from .develop import Finished, Picture, _owed, as_it_is, develop, marks_of
    from .photograph import Stack
    from .renders import Row
    S, unknown, own = getattr(what, 'S', None), [], []
    if isinstance(what, Stack):                     # its picture has its layers; its history knows of its other steps too
        S, its, what = what, history.marks_of(what), develop(what)
        marks, unknown = list(its), [w for w in its.unknown if not w.startswith('with what the master')]
    elif isinstance(what, (str, pathlib.Path)) or isinstance(what, Finished) and as_it_is(what):
        its = history.marks_of(what)
        marks, unknown = list(its), its.unknown
    elif isinstance(what, (Picture, Finished)):
        its = history.marks_of(what)
        marks = marks_of(what) if placed else list(its)
    else:
        return ''
    owed = _owed(what.settings) if placed else its.owed
    if not placed and isinstance(what, (Picture, Finished)) and not as_it_is(what):
        own, lay = Row(S.master, S).marks, marks_of(what)       # a layer and the master under it may owe the same: each says so
        marks = [m for m in marks if m in lay or m not in own]
    marks = [re.sub(' [0-9a-f]{12}(?=,|$)', '', m) for m in marks]
    out, full = [], []
    for name, words in (('its light', marks), ('its master', own), ('it still owes', [w for w in owed if w not in marks + own]), ('nobody says', unknown)):
        if words:
            here = name + (' ' if words is unknown else ': ') + (', ' if name.startswith('its') else '; ').join(dict.fromkeys(words))
            out.append(_may_leave(here, f'{name}, in words that are kept back ({len(words)})', S))
            full.append(getattr(out[-1], 'full', here))
    said = '; '.join(out)
    return Told(said, '; '.join(full)) if any(isinstance(w, Told) for w in out) else said


def _with_light(words, more):
    if not more:
        return words
    both = f'{words}; {more}'
    return Told(both, f'{getattr(words, "full", words)}; {getattr(more, "full", more)}') if isinstance(words, Told) or isinstance(more, Told) else both


def _of(what, w):
    """What stands in a column, ready to be cut: (the thing, its kind, what gives the words of the foot for it). The words come after
    the pictures: a function of yours may call a finished place, and the marks of that are known once it ran."""
    if isinstance(what, Cuts):
        return what, what.kind, lambda: what.words
    if all(hasattr(what, n) for n in ('codes', 'corner', 'lay')):
        return (one := _Through(what)), HELD, one.words
    # A photograph has .light too, its whole master: it is a picture here, not a merge.
    bare = not callable(what) and getattr(what, '_called', '') != 'photograph'
    a = what if isinstance(what, np.ndarray) else getattr(what, 'light', None) if bare else None
    if isinstance(a, np.ndarray) and a.ndim == 3 and a.dtype.kind == 'f' and getattr(a, 'S', None) is None:
        if w is None:
            raise ValueError('a merge or a plane does not know its place: give the window that it is of, w=')
        if a.shape != (*w.shape, 3):
            raise ValueError(f'an array of {a.shape} is not the light of this window\'s place, {(*w.shape, 3)}')
        _same_place(w, what)
        return _Bare(a, w, None), MERGE, lambda: _may_leave('a ' + what._source, 'a merge' + KEPT_OFF) if hasattr(what, '_source') else ARRAY
    side = _side(what, {}, False)
    if side.picture is None:
        raise ValueError(f'{side.name} is no picture and no light of a window: a sheet takes what finish, develop, fold or stack gave, a kept '
                         'name, a file, or a plane of the window w=')
    if hasattr(what, 'edge') and hasattr(what, '_at'):
        plain = 'a finished place from kept shots, a preview and no whole render'
        words = _may_leave(f'{plain}; made from {getattr(what, "_made_from", "light that nobody named")}', plain + KEPT_OFF)
        return side, SEEN, lambda: _with_light(words, its_light(side.picture, True))
    file = isinstance(what, (str, pathlib.Path)) and pathlib.Path(what).is_file()      # nobody knows what made it: Strehl's look alone, or a script after it
    return side, HELD if file else SEEN, lambda: _words(side.picture, what if getattr(what, '_called', '') == 'photograph' else side.picture)


def _words(picture, light):
    full = picture.said
    # A sheet leaves the house: no name of a file or of a master's folder, no day.
    words = re.sub('(^|; )settings [^;]*', r'\1settings from a file', re.sub('^master [^;]*', 'a master', re.sub(r' [0-9a-f]{12}(?=[,;]|$)', '', full)))
    try:
        if words.startswith('the file '):
            raise ValueError
        S = getattr(picture, 'S', None)
        leaf.check_words(S, column=words)
        # A name may come in with a function: its own, or a tag that it was given. The bench's own words are no names.
        given = ' '.join(' '.join(v) for v in re.findall(r"own code (.*?) (?:before|after) the curve|layer ('[^']*'|\"[^\"]*\")", words))
        if given and _named(given, S):
            raise ValueError
    except ValueError:
        words = 'a finished picture' + KEPT_OFF
    return _with_light(words if words == full else Told(words, full), its_light(light))


def _cut(thing, of, rect):
    if isinstance(thing, _Bare):
        return thing.crop(rect)
    x, y, wide, high = rect
    if hasattr(of, '_at'):                          # a finished place: outside it the photograph itself would stand there unsaid
        X, Y, W, H = of._at
        if x < X or y < Y or x + wide > X + W or y + high > Y + H:
            raise ValueError(f'{wide} x {high} px at {x}, {y} reach outside what was finished, x {X} to {X + W}, y {Y} to {Y + H}')
    W, H = thing.size()
    if x < 0 or y < 0 or x + wide > W or y + high > H:
        raise ValueError(f'{wide} x {high} px at {x}, {y} reach outside the picture, {W} x {H}')
    return thing.picture.crop(rect)


class Sheet:
    """A sheet for a telephone. `file`: where it lies. `said`: what its foot says. `kept_back`: {column: what it says of
    its picture, which the foot leaves out because it names a file, a folder or a day}. `codes`: its pixels, [y, x, 3], 0 to 255.
    `cuts`: for each title and way it was shown, {column: the pixels as they were shown, not enlarged}."""

    def __init__(self, file, codes, said, cuts, kept_back=None):
        self.file, self.codes, self.said, self.cuts, self.kept_back = file, codes, said, cuts, kept_back or {}

    def __repr__(self):
        h, w = self.codes.shape[:2]
        return f'A sheet of {w} x {h} pixels: {self.file}\n' + '\n'.join(
            ['  ' + line for line in self.said] + [f'  Not on the sheet, for it leaves the house: {name}: {words}' for name, words in self.kept_back.items()])


SHOTS = ('sharp', 'sharp in the dark')
LIT = 4000                                          # sensor steps: what is brighter is no dark part
OVER = .1                                           # what two shots must share, in noises squared, or nothing is sharp there


class _One:
    """One single shot of a window as a column has it: its light, and the plane that it is."""

    def __init__(self, w, k, how):
        self.light, self._source = np.asarray(w.planes[k], np.float32), f'single shot, plane {w.numbers[k]} of the stack, {how}' + ''.join(f', of {m}' for m in getattr(w, 'marks', ()))


def _share(w, places, half, lit=np.inf):
    """[place, k]: how much finest detail planes k and k + 1 share at each place, in noises squared: noise shares none. It is the middle of
    blocks of 8 px, and a block with light over `lit` in either plane says nothing. -inf where none is left."""
    x0, y0 = w.where(0, 0)
    out, last = np.full((len(places), len(w.numbers) - 1), -np.inf), None
    for k in range(len(w.numbers)):
        light, noise = w._both(k)
        now = []
        for x, y in places:
            at = np.s_[max(int(y) - y0 - half, 0):int(y) - y0 + half, max(int(x) - x0 - half, 0):int(x) - x0 + half]
            g = np.asarray(light[at][..., 1], np.float32)
            now.append(np.where(g > lit, np.nan, (g - blur(g, 1.2)) / np.sqrt(np.maximum(noise[at], 1e-6))))
        for q, v in enumerate(now if last else ()):
            v = v * last[q]
            h, wide = (n // 8 * 8 for n in v.shape)
            blocks = v[:h, :wide].reshape(h // 8, 8, wide // 8, 8).mean((1, 3))
            if np.isfinite(blocks).any():
                out[q, k - 1] = np.nanmedian(blocks)
        last = now
    return out


def _shots_there(w, words, places, size):
    """{word: [the shot that is sharp at each place]}. 'sharp': as `judge` chooses it, by the drawing that a shot shares with the next. 'sharp in
    the dark': by the finest detail that it shares with the next where neither has light over LIT."""
    x0, y0 = w.where(0, 0)
    half = max(int(size), 32) // 2
    for x, y in places:
        if not (x0 <= x < x0 + w.shape[1] and y0 <= y < y0 + w.shape[0]):
            raise ValueError(f'{x}, {y} is not in the window\'s place, which begins at {x0}, {y0} and is {w.shape[1]} x {w.shape[0]}')
    out = {}
    for word in words:
        dark = word == 'sharp in the dark'
        share = _share(w, places, half, LIT if dark else np.inf)
        if dark:
            bare = np.isinf(share).all(1)
            if bare.any():
                raise ValueError(f'at {places[int(np.argmax(bare))]} nothing is under {LIT} sensor steps in two shots that follow each other: it has '
                                 'no dark part. Take \'sharp\'')
            chosen = share.argmax(1)
        else:
            from .judge import _Shots
            chosen = np.array([one for one, _ in _Shots(w, places, cells=False).planes])
        out[word] = []
        for q, k in enumerate(map(int, chosen)):
            sure = share[q, max(k - 1, 0):k + 1].max() > OVER
            out[word].append(_One(w, k, ('the sharpest there' + ' in the dark part' * dark) if sure else 'a guess: no shot is sharp there'))
    return out


class _Page:
    """Marks from the top down."""

    def __init__(self, wide):
        self.wide, self.y, self.marks = wide, 0, []

    def type(self, text, size, rgb, face='narrow', x=0, wide=None, step=1.3):
        f = faces.face(face)
        lacks, room = faces.lacks(text, f), (wide or self.wide - x) / K
        if lacks:
            raise ValueError(f'the letters of a sheet have no shape for {" ".join(lacks)}: say it in other words. Nothing was written')
        for line in faces.folded(text, size, f, room):
            self.y += round(size * step)
            letters, long = faces.run(line, size, f)
            if long > room:
                raise ValueError(f'"{line[:40]}" is one word, wider than its {round(room * K)} px: break it, or take fewer columns or '
                                 'more wide=. Nothing was written')
            self.marks.append(Words((x / K, (self.y - .28 * size) / K), line, letters, long, size, face, rgb, 1.0, 0.0, '', ''))

    def pictures(self, row):
        for x, codes in row:
            self.marks.append(Image((x / K, self.y / K, codes.shape[1] / K, codes.shape[0] / K), codes.astype(np.uint16) * 257, None, 1.0, '', ''))
        self.y += max(c.shape[0] for _, c in row)


@call
def sheet(out, columns, rows, *, w=None, size=100, head=(), foot='', wide=WIDE):
    """Lays titled rows of true pixels on one tall picture for a telephone, columns side by side.

    When: I want to show my person on his phone, place by place, one sharp shot beside today's picture and the one with the cure.
    Changes: writes one new .png, and refuses a name that is taken; delete the file, and nothing is left of it. It never asks.
    Group: Beside the calls
    Asked as: sheet for the phone, telephone, send him pictures, before and after, side by side for the owner, contact
        sheet, titled rows, crops in a row, several places in one picture, single shot beside today, strip, report picture, mobile,
        whatsapp, compare versions, crops of single shots, shots beside the arms, single shot beside the merges, planes and merges in one light, sharp shot
        and arms side by side, true pixels of planes, crops of the arms
    Arguments:
        out (a new .png file): where it is written.
        columns ({name: what stands there}): one or more, such as {'today': a, 'the cure': b}. A picture as look takes it:
            what finish, develop or through gave, a photograph, a kept name, a file. Or, with w=, merges and planes of a window. A
            list gives one for each row. With w= a column may be a word too: 'sharp' is at each row the single shot that is sharp
            there, and 'sharp in the dark' the one that is sharp where no glint is. The foot names the
            planes, and says where it is a guess, for no shot is sharp there.
        rows (a list): one (title, (x, y)) for each place, x, y as in the full-size picture. After them how it is
            shown, one line of pictures for each: 'as it is', which it is without a word, '2 stops brighter', '2 stops darker',
            or 'full size', where one pixel is one pixel. ('The ground', (300, 90), 'as it is', '2 stops brighter').
        w (a window): whose merges and planes the columns are.
        size (pixels): the side of a place, about, and no more than its column is wide: it is cut so that whole pixels fill the column.
        head (words, or a list of them): said above the first row, for whoever sees nothing but this picture: the first is
            the title in large type, the others follow smaller. How were the places chosen, who judged, what is the price?
        foot (words): said below in small type, before what the sheet says of itself.
        wide (pixels): of the whole sheet.
    Example:
        import tempfile
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=600, store=m.store)
        x, y = m.places['mirror']
        s = sheet(tempfile.mkdtemp() + '/mirror.png',
                  {'one single shot': 'sharp', 'today': fold(w), 'the last clamp left out': fold(w, without='clamp')},
                  [('The mirror and what lies round it', (x, y)), ('The dark beside it', (x + 60, y), '2 stops brighter', 'full size')],
                  w=w, foot='A beetle that a program drew.')
        print(s)
        s.codes
    Gives: a sheet: .file, .said, what its foot says, and .cuts, the pixels shown. Each place is drawn so many whole times
        larger, nothing smoothed, at the same x, y in every column; frames of unequal size are refused. The foot has a
        line for each column: its source, and for a finished place that it is a preview and no whole render, and from what
        light and switches it was made. It says too what was done to the light, drawn, mixed or NOT TIMED, and what is still to be checked: of a
        layer, of a merge that was handed in, and of a file whose record lies beside it. Developed pictures are shown as they are; brighter lightens the picture after Develop, as look(stops=2) does. Merges are shown in the camera's own
        colours, and one white for the whole row: the brightest hundredth of its brightest column burns out.
        Every arm beside the shot: columns={'one shot': 'sharp'} | arms(w, {...}), with w=w.
        Many planes beside the merge, for your own eyes: columns={f'plane {n}': w.planes[w.numbers.index(n)] for n in
        (90, 96, 102, 108)} | {'the merge': a}, with w=w and wide=2400. Several masters beside one shot: each master as
        a photograph or a finished file, the shot through finish.
    Costs: for each finished or developed picture and place not seen before, a short run of Strehl's Develop. Merges and
        planes cost nothing. 'sharp' reads every plane twice, 'sharp in the dark' once.
    Cannot: choose the places, or say that they are typical: say in foot= how they were chosen. Know that two pictures of one
        size were turned, cut or exposed otherwise, or that you changed the .light of a merge after it was made. Know a name in your words: it refuses paths, days, serial numbers and
        addresses there, as every page does, but takes the bare name of a file, a folder or a person. What a picture says of
        itself stands on the foot without its file, its master and its folders (.kept_back has it whole).
        Mix developed pictures with bare merges: they are not of one display, and it refuses. Take a plane to the finished picture: finish(w,
        {'STREHL_GLINT_LAYER': 'off'}, light=w.planes[k]) does, and drawing(w, a).at(x, y)['plane'] says which is sharp there.
        Zoom, or take an answer: offer(..., out=) writes a page for that. A page in millimetres is compose's.
    Near: offer, look, compose, finish, drawing
    """
    file = pathlib.Path(out)
    if file.suffix.lower() != '.png':
        raise ValueError(f'a sheet is a .png, so that its pixels stay: {file.name}')
    if file.exists():
        raise FileExistsError(f'{file} is there already: take a new name')
    closed.refuse(file)
    if not file.parent.is_dir():
        raise FileNotFoundError(f'{file.parent}: no such folder')
    rows = [(rows,) if isinstance(rows, str) else tuple(r) for r in rows]
    for r in rows:
        ways = r[2:]
        if len(r) < 2 or not isinstance(r[0], str) or np.shape(r[1]) != (2,):
            raise ValueError(f"a row is ('its title', (x, y)), and then how it is shown. This is {r!r}")
        wrong = [h for h in ways if h not in HOW and h != 'full size']
        if wrong:
            raise ValueError(f'{wrong[0]!r}: a row is shown {", ".join(HOW)} or full size')
    if len(columns) < 1 or not rows:
        raise ValueError('a sheet wants a column and a row')
    twins = [t for k, t in enumerate(r[0] for r in rows) if t in [r[0] for r in rows[:k]]]
    if twins:
        raise ValueError(f'two rows are called {twins[0]!r}: .cuts finds them by their titles')
    head = [head] if isinstance(head, str) else list(head)
    leaf.check_words(None, foot=foot, head=' '.join(head), **{f'the_title_of_row_{n}': r[0] for n, r in enumerate(rows, 1)},
                     **{f'the_name_of_column_{n}': name for n, name in enumerate(columns, 1)})
    word = next((what for what in columns.values() if isinstance(what, str) and what in SHOTS), None)
    if w is None and word:
        raise ValueError(f'{word!r} stands for a single shot of a window: give the window, w=')
    if w is not None:
        words = {what for what in columns.values() if isinstance(what, str) and what in SHOTS}
        found = _shots_there(w, sorted(words), [r[1] for r in rows], size)
        columns = {name: found[what] if isinstance(what, str) and what in SHOTS else what for name, what in columns.items()}
    cols = [_Column(name, what, len(rows)) for name, what in columns.items()]
    tile = (wide - GAP * (len(cols) - 1)) // len(cols)
    if tile < LEAST:
        raise ValueError(f'{len(cols)} columns in {wide} px leave {max(tile, 0)} px for each: take fewer, or more wide=')
    if not 1 <= size <= tile:
        raise ValueError(f'size={size}: a place is 1 to {tile} px here, the width of one of {len(cols)} columns. Take fewer columns, or more wide=')
    times = max(1, round(tile / size))
    side = tile // times
    ready, kinds = {}, {}
    for c in cols:
        for what in c.sides:
            if id(what) not in ready:
                ready[id(what)] = _of(what, w)
            kinds.setdefault(SEEN if ready[id(what)][1] is HELD else ready[id(what)][1], c.name)
    if len(kinds) > 1:
        (a, p), (b, q) = list(kinds.items())[:2]
        raise ValueError(f'the column {p!r} is {a}, and {q!r} is {b}: they are not of one display. Carry both to the picture with finish, or '
                         'neither')
    kind = next(iter(kinds))
    if kind is SEEN and any(one[1] is HELD for one in ready.values()):
        kind = HELD
    for n in range(len(rows) if kind is not MERGE else 0):   # each row may show another animal
        frames = {ready[id(c.sides[n])][0].size(): c.name for c in cols}
        if len(frames) > 1:
            (a, p), (b, q) = list(frames.items())[:2]
            raise ValueError(f'in the row {rows[n][0]!r} the picture of {p!r} is {a[0]} x {a[1]} and that of {q!r} {b[0]} x {b[1]}: the same x, y '
                             'is not the same place in them')
    page, cuts = _Page(wide), {}
    for n, line in enumerate(head):
        page.y += 6
        page.type(line, 28 if n else 42, INK if n else TITLE, 'narrow' if n else 'narrow bold')
    page.y += 12 if head else 0
    for n, (title, (x, y), *ways) in enumerate(rows):
        page.y += 8
        page.type(f'{n + 1}. {title}' if len(rows) > 1 else title, 34, TITLE, 'narrow bold')
        for how in ways or ['as it is']:
            whole = how == 'full size'
            wd, hd = (tile, min(tile, 400)) if whole else (side, side)
            rect = (int(round(x)) - wd // 2, int(round(y)) - hd // 2, wd, hd)
            raw = []
            for c in cols:
                try:
                    raw.append(_cut(ready[id(c.sides[n])][0], c.sides[n], rect))
                except ValueError as why:
                    raise ValueError(f'the column {c.name!r}, row {title!r}: {why}') from None
            if kind is MERGE:
                white = max(max(float(np.percentile(v, 99)) for v in raw), 1e-6)
            tiles = []
            for c, v in zip(cols, raw):
                thing = ready[id(c.sides[n])][0]
                stops = HOW.get(how, 0)
                if kind is MERGE:
                    codes = np.round(_curve(v / white * 2. ** stops) * 255).astype(np.uint8)
                else:
                    codes = _shown(v, thing, stops, None, (0, 1))
                tiles.append(codes)
            cuts[title, how] = dict(zip([c.name for c in cols], tiles))
            page.y += 4
            page.type({'as it is': kind if kind is not MERGE else 'merges, one white for the row'}.get(how, how + (
                ': one pixel of the picture is one pixel here' if whole else '')), 19, DIM)
            top = low = page.y
            for k, c in enumerate(cols):
                page.y = top
                page.type(c.name, 25, INK, x=k * (tile + GAP), wide=tile)
                low = max(low, page.y)
            page.y = low + 6
            page.pictures([(k * (tile + GAP), t if whole else t.repeat(times, 0).repeat(times, 1)) for k, t in enumerate(tiles)])
        page.y += 26
    said, bare, kept_back = [], [], {}
    says = {key: words() for key, (_, _, words) in ready.items()}
    for c in cols:
        told = {}
        for what in c.sides:
            words = says[id(what)]
            if isinstance(words, Told):
                kept_back[c.name] = '; '.join(dict.fromkeys([*filter(None, [kept_back.get(c.name)]), words.full]))
            told[words] = None
        if list(told) == [ARRAY]:
            bare.append(c.name)
        else:
            said.append(f'{c.name}: {"; ".join(told)}.')
    if bare:
        said.append(f'Light that was handed in without a source, and so named by whoever made this sheet: {", ".join(bare)}.')
    small = any(h != 'full size' for r in rows for h in (r[2:] or ['as it is']))
    own = ([f'Each small picture is {side} x {side} pixels, drawn {times} times larger.'] if small else []) + [
        ] + (["All columns of a row show the same place in the same light. Merges and planes before the finish, in the camera's own colours: "
              'no picture looks so.'] if kind is MERGE else
             ['All columns of a row show the same x, y of frames of one size, each as it was developed: that their exposures are alike '
              'was not checked.'] if kind in (SEEN, HELD) else [ready[id(cols[0].sides[0])][0].note]) + said
    for line in [foot] * bool(foot) + own:          # a line for each column, or nobody reads it on a telephone
        page.type(line, 21, DIM)
        page.y += 6
    page.y += 14
    codes = ((draw.page(page.marks, (wide / K, page.y / K), K, (0., 0., 0.)).astype(np.uint32) + 128) // 257).astype(np.uint8)
    with closed.new(file) as part:
        save(part, codes)
    return Sheet(file, codes, ([foot] if foot else []) + own, cuts, kept_back)

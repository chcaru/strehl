"""The eye. What it shows are the pixels of the export, and it says so where they are not."""
import json
import pathlib
import random
import textwrap
import time
import zlib

import cv2
import numpy as np
import tifffile

from . import closed
from . import photograph as ph
from .develop import Exported, Finished, Picture, _coded, _count, _strehl, develop, named, preset_words, presets
from .field import Field, cut, lighter, subject
from .help import call
from .place import STEP, Code, small

PAGE = 1500                                         # a larger sheet is shrunk by most who open it, and then it lies
BAR, GAP, FOOT = 26, 6, 34
BLOCK, LIT, BLACK = 16, 32, 2                       # black where there is light: blocks of 16 px, codes of 255
NEAR_BLACK = 4                                      # of 255: a person sees no form there on most screens
DARK, PLACE = 8, 64                                 # dim light gone black: pixels, counted in places of 64 px
TRUE = 'the full-size sRGB TIFF, no output sharpening'      # the one file that the word *true* speaks of
SENSOR = 15871.0                                    # counts above black at the sensor's white, 14 bits
INK, DIM, AMBER = (235, 235, 235), (40, 40, 40), (255, 190, 60)


@call
def look(what, at=None, *, beside=None, zoom=1, size=None, stops=0, as_=None, over=None, outside=None, blind=False,
         quick=False, plant=0, kinds=None, preset=None, after=None, inside=None, margin=None, handles=None, strength=1.0):
    """Shows places or the whole at full size, any number of versions side by side.

    When: Is it sharp there? What did my change do, and what else did it touch? What did I miss?
    Changes: nothing of the photograph. It keeps its sheets, and the pictures that it had to make, in BENCH_STORE.
        Delete the sheets when you like. It never asks.
    Group: See
    Asked as: see, show, view, zoom, enlarge, big, bigger, close up, as large as it gets, eye, full size, crop,
        compare, beside, side by side, next to each other, difference, what changed, what moved, nothing else changed,
        shadows, too dark to see, hunt, check, inspect finished picture, missed faults, own code, try a function
    Arguments:
        what (a photograph, a picture, a kept name, a file, an array, a page of compose, a function, or a list of them): a
            photograph is its plain picture. A page is shown whole, and takes no other argument. A function gets p and gives light back in the shape of p.light: linear, [y, x, red
            green blue], 1.0 the sensor's white. from bench.place import Place; help(Place) lists all that p has.
        at (x, y in pixels, or a list): a place in the upright master, or 'whole', which it is without at=. 'grid'
            judges some 700 places spread evenly over the subject and shows three. 'all' is the hunt: the finished
            picture in views of 1200 pixels, shadows two stops lighter, all-black views left out. It takes zoom=,
            over=, beside=, plant= and kinds=, and refuses size=, stops=, as_=, outside=, blind= and quick=.
        beside (one more side): also says how many pixels moved against it, and up to twelve places where most did.
        zoom (times): 1, 2, 4, or (1, 4) for both. A pixel is drawn as so many, and nothing is smoothed. With
            at='all' 1, 2 or 4: the larger, the more views.
        size (pixels): a tile's longest side on the sheet. Without it 900 for one side, less for more; a whole
            is made to fit a sheet of 1500.
        stops (stops): shows it so much lighter. The picture stays as it is.
        as_ ('light', 'height' or 'false colour'): how an array is drawn.
        over (a mask, or a list): its outline is drawn as a line.
        outside (a mask): what lies in it is covered on the sheet.
        blind (True or False): sides in a mixed order and without names, for a judge. .reveal() tells who was who.
        quick (True or False): your function on a small copy, for a first idea of the whole. It says quick.
        plant (a number): with at='all', hides so many faults in a copy, and .score(found) says what you missed.
        kinds (a Python file): with plant=, other kinds of fault in place of the eight that are known here.
        preset (a name): shows the file that this export preset writes: 'Web', 'Print', or one of its person's own. It
            is made with Strehl's own export: made smaller, sharpened and packed as the preset says. It is packed
            as it stands upright here: a photograph that was not turned in the desktop gives a JPEG that differs a
            little, for the packing follows the turn.
        after ('curve'): your function gets the finished picture, p.picture, in place of linear light.
        inside (a mask): your function acts there only.
        margin (pixels): how far your function looks round itself. 128 without it, and never less than a tool of the
            shelf in it asks for.
        handles (a dict): your function's other arguments.
        strength (0 to 1): how much of your function's change is taken.
    Example:
        import numpy
        S = stack('made')
        def deeper(p):                                   # dark skin deeper, bright light kept
            usual = p.once('usual', numpy.median)        # measured once, over the whole subject
            return p.light * numpy.clip(p.light / usual, 0.25, 1) ** 0.5
        look([S, deeper], at=[(180, 430), 'whole'])
    Gives: sheets to open, their paths printed, the master's x, y along their edges, and under each side its kind.
        *true* means one thing: these pixels are those of the full-size sRGB TIFF of the whole photograph, with no
        output sharpening. Under a frame turned by other than quarter turns a place reads NOT TRUE, for the file
        is smoothed by the turn. A whole that was made smaller for the sheet, a preset's file and somebody's own
        file say what they are instead. stops= lightens the sheet only. .files, .arrays[place][side], the pixels,
        .said, .kinds, the worst of each side's places. The hunt gives .files, .enlarge(places), which draws some
        of them larger, and .score([(x, y, 'what it is'), ...]).
        Of a whole it says how bright the animal came out: its middle, and its brightest tenth. Where nothing tells the
        animal from the ground it says nothing of that.
        It also says how much of the animal's light went black: pixels at 8 of 255 or more with the ground as shot,
        now at 2 or less, as a share of the animal's lit pixels. It speaks from a quarter of a place of 64 px on,
        or a whole block of 16; silence does not mean that nothing went. The animal's outline is reckoned.
        Where two ways to draw it give two answers there is no figure. A dim part wider than some 300 px of 9,504 is
        taken for ground, enclosed or not, and is not in the figure: look at the places named as ground;
        field(S, 'subject', points) draws it by hand.
    Costs: one or two places not seen before are a short run of Strehl each. The whole, or three places and more, is
        one full develop for each side, then kept: 0.4 GB for 60 million pixels. What the ground key took needs as
        much again. A preset is one more develop, then kept. Where BENCH_LOCKS is set, a whole, a preset, beside=
        and three places or more of a large photograph wait their turn by themselves. One or two places and the
        quick side of quick=True do not, though they run on the card too: see the page `queue`.
    Cannot: show HDR or an AVIF. For the shots behind a place take window. preset= shows places and the whole, no
        grid and no hunt. A clean hunt proves no clean picture.
    Not yet:
        along: planes cut open along a line. along(w.planes, line) does it.
        through: a place through a map of planes. Take the planes of window(...).planes[k] at their own places.
    Near: renders, develop, field, offer
    """
    opts = dict(after=after, inside=inside, margin=margin, handles=handles, strength=strength)
    hunt = isinstance(at, str) and at == 'all'
    if hunt:
        from .hunt import VIEW, begin
        given = dict(size=size, stops=stops, as_=as_, outside=outside, blind=blind, quick=quick)
        given = [f'{k}=' for k, v in given.items() if v is not None and v is not False and not (k == 'stops' and v == 0)]
        if given:
            raise TypeError(f"the hunt, at='all', has no {', '.join(given)}: its views are {VIEW} pixels, with shadows two stops "
                            'lighter. It takes zoom=, over=, beside=, plant= and kinds=')
    sides = [_side(w, opts, quick) for w in (what if isinstance(what, (list, tuple)) and not _is_run(what) else
                                             list(what) if _is_run(what) else [what])]
    S = next((s.S for s in sides if s.S is not None), None)
    if beside is not None:
        sides.append(_side(beside, {}, False))
    if preset is not None:
        if quick or isinstance(at, str) and at in ('all', 'grid'):
            raise ValueError("preset= shows places and the 'whole' of one file; hunt, 'grid' and quick go over the full size")
        sides = [Preset(s, preset) for s in sides]
    if hunt:
        return begin(sides[0], S, plant=plant, kinds=kinds, over=over, beside=sides[1:], zoom=zoom)
    if plant or kinds:
        raise TypeError("plant= and kinds= belong to the hunt: look(S, at='all', plant=24)")
    places = _places(at, sides, S)
    zooms = zoom if isinstance(zoom, (list, tuple)) else (zoom,)
    if any(z != int(z) or z < 1 for z in zooms):
        raise ValueError("zoom is 1, 2, 3 ...: a pixel is shown as so many. For a smaller view use at='whole'")
    if quick and any(p != 'whole' for p in places):
        raise ValueError("quick=True is a small copy: it shows the 'whole' only. A place is quick as it is")
    said, extra = [], []
    if at == 'grid' if isinstance(at, str) else False:
        places, extra = _grid(sides, S)
    elif beside is not None:
        extra, worst = _moved(sides[0], sides[-1], places, S)
        if at is None:
            places = ['whole', *worst[:2]]
    if sum(p != 'whole' for p in places) > 2 or 'whole' in places:
        for s in sides:                             # one full develop is cheaper than many short ones
            if s.picture is not None and not quick:
                s.picture.whole()
    worst = [''] * len(sides)
    names = None
    if blind:
        order = random.SystemRandom().sample(range(len(sides)), len(sides))
        sides = [sides[i] for i in order]
        names = [s.name for s in sides]
    masks = over if isinstance(over, (list, tuple)) else [] if over is None else [over]
    tiles, arrays = [], []
    span = _span([s for s in sides if s.flat], places)
    for place in places:
        for z in zooms if place != 'whole' else (1,):
            edge = int(size or (_edge(len(sides)) if place != 'whole' else _fit(sides)))
            row, seen = [], []
            for k, s in enumerate(sides):
                values, rect, step = s.whole(edge) if place == 'whole' else s.crop(place, max(1, edge // z))
                image = _shown(values, s, stops, as_, span)
                if outside is not None:
                    image[cut_to(outside, rect, step, image.shape[:2]) > .5] = (24, 30, 44)
                if place != 'whole' and z > 1:
                    image = image.repeat(z, 0).repeat(z, 1)
                for m in masks:
                    _lines(image, cut_to(m, rect, step / z, image.shape[:2]))
                words = _words(values, s, seen[0] if seen else None)
                name = 'ABCDEFGH'[k % 8] if blind else s.name
                dark = [] if blind else _dark(values, s, rect) if step == 1 and place != 'whole' else _dark_whole(s)
                kind = s.kind(step)
                worst[k] = max(worst[k], kind, key=_rank)
                row.append(_tile(image, rect, step / z, f'{name}, {kind}', words[0]))
                where = 'the whole' if place == 'whole' else f'x {place[0]}, y {place[1]}, {rect[2]} x {rect[3]} px'
                said.append(f'  {where}{f" at {z}x" if z > 1 else ""}: {name}, {kind}. {"" if blind else s.said() + ". "}'
                            + '. '.join(w for w in words if w) + '.')
                said += ['    ' + line for line in dark]
                seen.append(values)
            tiles.append(row)
            arrays.append(seen)
    files = _pages(tiles, _looks(S))
    head = f'look: {", ".join(s.name for s in sides) if not blind else f"{len(sides)} sides without names"}'
    if stops:
        head += f', shown {stops:g} stops lighter'
    if any(s.picture is not None for s in sides):
        head += f'. *true* means {TRUE}. ' + (_others(S) if S is not None else '')
    out = Look(files, arrays, [head, *said, *extra], worst, names)
    if blind:
        seal(files[0].with_suffix('.sealed'), names)
    print(out)
    return out


def _rank(kind):
    """How far a kind is from the file that *true* speaks of."""
    return 0 if not kind else 1 if kind == 'true' else 2 if kind == SMALLER else 4 if kind.startswith('NOT TRUE') else 3


SMALLER = 'reduced, for the eye'


def _others(S):
    """That a person's own files are other pictures, in one line."""
    have, _ = presets(S)
    whose = "Its person's export presets" if S.entry.get('presets') else 'The export presets that the desktop begins with'
    name = next((n for n, q in have.items() if not q.get('hdr') and q.get('format') != 'avif'), None)
    return (f'{whose} are other pictures: ' + '; '.join(f'{n} ({preset_words(q)})' for n, q in have.items())
            + (f". preset={name!r} shows that one." if name else '.'))


class Look:
    """What a look showed: `files`, `arrays[place][side]`, `said`, and `kinds`, for each side the worst of its places."""

    def __init__(self, files, arrays, said, kinds, names=None):
        self.files, self.arrays, self.said, self.kinds, self._names = files, arrays, '\n'.join(said), kinds, names

    def reveal(self):
        """Who was A, who was B."""
        return dict(zip('ABCDEFGH', self._names or []))

    def __repr__(self):
        return self.said + '\n  open: ' + '\n        '.join(str(f) for f in self.files)


# ---- sides ----

def _is_run(what):
    """The planes of a window: many arrays that are read one by one."""
    return hasattr(what, '__getitem__') and hasattr(what, '__len__') and type(what).__name__ == '_Lazy'


class Side:
    picture = None
    flat = False

    def __init__(self, name, S, made, words):
        self.name, self.S, self.made, self._words = name, S, made, words

    def said(self):
        return f'{self._words}, {ph.age(self.made)}' if self.made else self._words


class Shown(Side):
    """A picture as an export holds it: 16-bit codes."""

    def __init__(self, picture):
        super().__init__(picture.name, picture.S, None, picture.said)
        self.picture = picture

    def said(self):
        p = self.picture
        file = p.path if isinstance(p, Finished) else p.folder / 'whole.tiff'
        made = file.stat().st_mtime if file.is_file() else time.time()
        extra = '' if getattr(p, 'addresses', "the master's") == "the master's" else f'; its x, y are {p.addresses}'
        return f'{p.said}{extra}; {ph.age(made)}'

    def kind(self, step=1):
        k, f = self.picture.kind, self.S and self.S.frame
        if k == 'true' and f and f.turn % 90 and (not isinstance(self.picture, Finished) or self.picture.path.name == 'whole.tiff'):
            k = f'NOT TRUE of the file, which the turn of {f.turn:g} degrees smooths'
        if k == 'not true':
            return 'NOT TRUE: the code reaches further than its margin, take a larger margin='
        return k if step == 1 else SMALLER if k == 'true' else f'{k}, {SMALLER}'

    def size(self):
        p = self.picture
        return p.S.size if p.S is not None and getattr(p, 'at_home', True) else (p.wide, p.high)

    drawn = size                                    # how large the whole of it is

    def crop(self, place, edge):
        rect = _round(place, edge, self.size())
        return self.picture.crop(rect), rect, 1

    def whole(self, edge):
        a = self.picture.whole()
        k = max(1, -(-max(a.shape[:2]) // edge))
        file = getattr(self.picture, 'folder', ph.home() / 'files' / self.picture.key) / f'small-{k}.npy'
        if file.is_file():
            out = np.load(file)
        else:
            out = _averaged(a, k)
            file.parent.mkdir(parents=True, exist_ok=True)
            closed.keep(file, lambda f: np.save(f, out))
        x, y = self.picture.frame.rect[:2] if getattr(self.picture, 'at_home', False) else (0, 0)
        return out, (x, y, out.shape[1] * k, out.shape[0] * k), k

    def master(self, x, y):
        """A pixel of the picture, in the master."""
        dx, dy = self.picture.frame.rect[:2] if getattr(self.picture, 'at_home', False) else (0, 0)
        return x + dx, y + dy


class Preset(Shown):
    """The file that an export preset writes. A place is still the master's."""

    def __init__(self, side, name):
        if not isinstance(side.picture, Picture):
            raise TypeError(f'preset= is for a photograph, a picture made here or a function: {side.name} is a file or an array')
        super().__init__(Exported(side.picture, name))

    def size(self):
        return self.S.size

    def drawn(self):
        return self.picture.wide, self.picture.high

    def said(self):
        return super().said() + ("; it is turned, and the numbers along its edges are the file's own" if self.picture.frame.turn else '')

    def crop(self, place, edge):
        p = self.picture
        a, (x, y, w, h) = p.near(place, edge)
        if p.frame.turn:                            # the edges can carry no address of the master
            return a, (x, y, w, h), 1
        dx, dy = p.frame.rect[:2]
        return a, (x / p.scale + dx, y / p.scale + dy, round(w / p.scale), round(h / p.scale)), 1 / p.scale

    def kind(self, step=1):
        p = self.picture
        shrunk = step * p.scale > 1.5 if not p.frame.turn else step > 1
        return p.kind + (', made smaller for this sheet' if shrunk else '')

    def whole(self, edge):
        out, (_, _, w, h), k = super().whole(edge)
        p = self.picture
        if p.frame.turn:
            return out, (0, 0, w, h), k
        dx, dy = p.frame.rect[:2]
        return out, (dx, dy, w / p.scale, h / p.scale), k / p.scale

    def master(self, x, y):
        return self.picture.master(x, y)


class Quick(Shown):
    """Your code on a small copy: for a first idea."""

    def kind(self, step=1):
        return 'quick: from a small copy, not the export' + (
            ', and without the layers' if self.picture.settings.get('layers') else '')

    def whole(self, edge):
        p, S = self.picture, self.S
        code = p.code
        light = np.asarray(small(S)).astype(np.float32)
        code = _SmallCode(code, light)
        h, w = light.shape[:2]
        out = code.run()
        tmp = ph.home() / 'tmp'
        tmp.mkdir(exist_ok=True)
        master, done = (tmp / f'quick-{next(_count)}-{n}.tiff' for n in ('in', 'out'))
        try:
            lying = np.ascontiguousarray(np.rot90(out, -S.turn))
            tifffile.imwrite(master, lying, photometric='rgb', description=S.description, metadata=None, rowsperstrip=64)
            settings, limit = p.recipe(), p._known()['limit']
            settings = {k: v for k, v in settings.items() if k != 'layers'} | {'version': 1}    # they are not of this size
            _strehl(S, master, done, settings, {'min': [0, 0], 'max': [1, 1], 'angle_deg': 0.0, 'turns': -S.turn % 4},
                    limit=limit or None)
            a = tifffile.imread(done)
        finally:
            master.unlink(missing_ok=True)
            done.unlink(missing_ok=True)
        k = max(1, -(-max(a.shape[:2]) // edge))
        a = _averaged(a, k)
        return a, (0, 0, a.shape[1] * k * STEP, a.shape[0] * k * STEP), k * STEP


class _SmallCode:
    def __init__(self, code, light):
        if code is None or code.after:
            raise ValueError('quick=True is for a function that runs before the curve. The others are quick as they are')
        self.code, self.light = code, light

    def run(self):
        from .place import Place
        p = Place(self.code, (0, 0, self.light.shape[1] * STEP, self.light.shape[0] * STEP), self.light.copy())
        out = np.asarray(self.code.f(p, **self.code.handles), np.float32)
        if self.code.inside is not None:
            m = cut_to(self.code.inside, (0, 0), STEP, out.shape[:2])[..., None] * self.code.strength
            out = self.light + (out - self.light) * m
        return out


class Array(Side):
    """An array of yours, or of the merge."""

    def __init__(self, a, S, name=None, words=None, white=1.0, merge=False):
        self.a, self.white, self._merge = a, white, merge
        self.known = getattr(a, 'S', None) is not None
        self.flat = a.ndim == 2
        self.coded = a.dtype.kind == 'u' and not self.flat
        words = words or getattr(a, 'made_by', '') or ''
        holds = getattr(a, 'holds', '')
        super().__init__(name or (holds.split(':')[0].split(',')[0] if holds else 'array'), S, None,
                         ', '.join(w for w in (holds, words) if w) or f'an array, {a.dtype} {a.shape[1]} x {a.shape[0]}')
        W, H = S.size if S else (a.shape[1], a.shape[0])
        self.step = a.step if self.known else W / a.shape[1] if abs(W / a.shape[1] - H / a.shape[0]) < .02 * W / a.shape[1] \
            and not merge else None

    def kind(self, step=1):
        return 'merge: before the glint layer, the restoration and the tone' if self._merge else 'an array, as it is'

    def crop(self, place, edge):
        a = self.a
        if self.step is None:                       # a window's array does not know its place: it lies round `at`
            h, w = a.shape[:2]
            x0, y0 = place[0] - w // 2, place[1] - h // 2
            n, m = min(edge, w), min(edge, h)
            i, j = (w - n) // 2, (h - m) // 2
            return np.array(a[j:j + m, i:i + n]), (x0 + i, y0 + j, n, m), 1
        W, H = self.S.size if self.S else (round(a.shape[1] * self.step), round(a.shape[0] * self.step))
        rect = _round(place, edge, (W, H))
        if self.step == 1:
            x, y, w, h = rect
            return np.array(a[y:y + h, x:x + w]), rect, 1
        f = a if self.known else Field.of(a, self.S, self.step)
        if f.ndim == 2:
            return np.asarray(cut(f, rect)), rect, 1
        return np.stack([np.asarray(cut(Field.of(np.asarray(a)[..., c], self.S, self.step), rect)) for c in range(3)], 2), rect, 1

    def whole(self, edge):
        a, step = np.asarray(self.a), self.step or 1
        k = max(1, -(-max(a.shape[:2]) // edge))
        h, w = (n // k * k for n in a.shape[:2])
        if self.flat and a.dtype.kind in 'iu':
            out = a[:h:k, :w:k]
        else:
            out = _averaged(a, k) if self.coded else np.concatenate([
                a[y:y + 64 * k][:h - y, :w].reshape(-1, k, w // k, k, *a.shape[2:]).mean((1, 3)) for y in range(0, h, 64 * k)])
        x, y = getattr(self.a, 'at', None) or (0, 0)
        return out, (round(x), round(y), round(w * step), round(h * step)), k * step


def _side(what, opts, quick):
    if isinstance(what, ph.Stack):
        return Shown(develop(what))
    if getattr(what, '_called', '') == 'composition':
        return Array(what.picture(100), what.S, name=what.name, words='a page, at 100 dots an inch')
    if isinstance(what, (Picture, Finished)):
        return Quick(what) if quick and isinstance(what, Picture) and what.code else Shown(what)
    if isinstance(what, (str, pathlib.Path)):
        if ph._open:
            try:
                return Shown(named(ph.current(), str(what)))
            except LookupError as why:
                if not pathlib.Path(what).is_file():
                    raise why from None
        path = pathlib.Path(what)
        if not path.is_file():
            raise FileNotFoundError(f'{what!r} is neither a picture of an open photograph nor a file')
        if ph.is_master(path):
            raise ValueError(f"{path.name} is a master. Open it: S = stack({str(path)!r}); look(S) shows Strehl's picture of "
                             "it, look(field(S, 'master'), stops=3) its bare light")
        S = ph._open[-1] if ph._open else None
        return Shown(Finished(path, S))
    if isinstance(what, np.ndarray):
        S = getattr(what, 'S', None) or (ph._open[-1] if ph._open else None)
        if what.ndim == 3 and what.shape[2] == 3 or what.ndim == 2:
            counts = what.dtype.kind == 'f' and what.ndim == 3 and getattr(what, 'S', None) is None and \
                what.size and float(np.nanpercentile(np.abs(what[::4, ::4]), 99)) > 32
            return Array(what.astype(np.uint8) if what.dtype == bool else what, S, white=SENSOR if counts else 1.0, merge=counts)
        raise ValueError(f'an array to look at is [y, x] or [y, x, 3], not {what.shape}')
    if callable(what):
        S = ph.current()
        picture = Picture(S, None, Code(S, what, **{k: v for k, v in opts.items()}))
        return Quick(picture) if quick else Shown(picture)
    for name, words in (('light', 'a fold of a window'), ('whole', "a window's place in the whole render")):
        a = getattr(what, name, None)               # what window and fold hand out
        if isinstance(a, np.ndarray):
            return Array(a, ph._open[-1] if ph._open else None, name='fold' if name == 'light' else 'window', words=words,
                         white=SENSOR, merge=True)
    raise TypeError(f'look takes a photograph, a picture, its name, a file, an array or a function, not {type(what).__name__}')


# ---- places ----

def _places(at, sides, S):
    if at is None or isinstance(at, str):
        if at not in (None, 'whole', 'grid'):
            raise ValueError(f"at={at!r}: a place is (x, y), or 'whole', 'grid', 'all'")
        return ['whole']
    if isinstance(at, (tuple, list)) and at and all(isinstance(v, (int, float, np.number)) for v in at):
        at = [at]
    out = []
    for p in at:
        if isinstance(p, str):
            out += _places(p, sides, S)
            continue
        if len(p) not in (2, 3):
            raise ValueError(f'{p}: a place is (x, y)')
        x, y = int(round(p[0])), int(round(p[1]))
        for s in sides:
            if s.picture is not None:
                w, h = s.size()
                if not (0 <= x < w and 0 <= y < h):
                    turned = ' It would lie inside if x and y were changed over: is it a row and a column?' if 0 <= y < w and \
                        0 <= x < h else ''
                    raise LookupError(f'x {x}, y {y} is outside {s.name}, which is {w} x {h}.{turned}')
        out.append((x, y))
    return out


def _round(place, edge, size):
    """The square round a place, moved inwards where the picture ends."""
    (x, y), (W, H) = place, size
    w, h = min(edge, W), min(edge, H)
    return min(max(x - w // 2, 0), W - w), min(max(y - h // 2, 0), H - h), w, h


def _edge(n):
    return {1: 900, 2: 700, 3: 460}.get(n, 340 if n <= 12 else 220)


def _fit(sides):
    """The longest side of a whole picture when all sides stand beside each other on one sheet."""
    w, h = max((s.drawn() if s.picture is not None else (s.a.shape[1], s.a.shape[0]) for s in sides), key=lambda q: q[0] / q[1])
    k = min((PAGE - BAR - FOOT - GAP) / h, (PAGE / min(len(sides), 4) - BAR - GAP - 1) / w)
    return max(64, k * max(w, h))


def _grid_places(S, n=700):
    """`n` places on the subject, evenly spread, always the same for one master."""
    mask, _ = subject(S)
    W, H = S.size
    share = float((np.asarray(mask) > .5).mean())
    step = max(8.0, (W * H * share / n) ** .5)
    out = [(int(x), int(y)) for y in np.arange(step / 2, H, step) for x in np.arange(step / 2, W, step)
           if np.asarray(mask)[min(int(y / mask.step), mask.shape[0] - 1), min(int(x / mask.step), mask.shape[1] - 1)] > .5]
    return out


def _grid(sides, S):
    """Judge many places that nobody picked, and show the worst."""
    if S is None or any(s.picture is None for s in sides):
        raise ValueError("at='grid' judges pictures of an open photograph")
    places, half = _grid_places(S), 32
    wholes = [s.picture.whole() for s in sides]
    W, H = S.size

    def tile(a, x, y):
        x, y = min(max(x - half, 0), W - 2 * half), min(max(y - half, 0), H - 2 * half)
        return a[y:y + 2 * half, x:x + 2 * half].astype(np.float32) / 257
    out = [f'  {len(places)} places of {2 * half} px on the subject, picked by nobody:']
    first = [tile(wholes[0], x, y) for x, y in places]
    for s, a in zip(sides, wholes):
        t = first if a is wholes[0] else [tile(a, x, y) for x, y in places]
        flat = np.concatenate([v.reshape(-1, 3) for v in t])
        out.append(f'    {s.name}: median {np.median(flat.max(1)):.0f} of 255, burnt out '
                   f'{100 * (flat.max(1) >= 254).mean():.2f} %, black {100 * (flat.max(1) <= BLACK).mean():.2f} %')
        if a is not wholes[0]:
            d = np.array([np.abs(p - q).mean() for p, q in zip(first, t)])
            order = np.argsort(-d)
            out.append(f'      against {sides[0].name}: {np.median(d):.2f} of 255 at the middle place, {np.percentile(d, 95):.2f} '
                       f'at the 95th of 100; the worst: ' + '; '.join(f'{places[i][0]}, {places[i][1]} ({d[i]:.1f})' for i in order[:12]))
            worst = []
            for i in order:                         # three that lie apart, for neighbours show one thing thrice
                if len(worst) < 3 and all(max(abs(places[i][0] - u), abs(places[i][1] - v)) > min(W, H) / 6 for u, v in worst):
                    worst.append(places[i])
    if len(sides) == 1:
        worst = [places[len(places) * k // 4] for k in (1, 2, 3)]
        out.append('    shown: three of them, evenly apart. With a second side the three that differ most are shown.')
    return worst, out


def _moved(a, b, places, S):
    """How much one picture differs from another, and where most."""
    if a.picture is None or b.picture is None:
        return ['  beside= compares pictures; for arrays look at them side by side'], []
    p, q = a.picture.whole(), b.picture.whole()
    if p.shape != q.shape:
        return [f'  {a.name} and {b.name} differ in size, {p.shape[1::-1]} and {q.shape[1::-1]}: nothing is counted'], []
    n = 32
    H, W = p.shape[:2]
    changed, blocks = 0, np.zeros((-(-H // n), -(-W // n)), np.float32)
    for y in range(0, H, n * 16):
        d = np.abs(p[y:y + n * 16].astype(np.int32) - q[y:y + n * 16]).max(2)
        changed += int((d > 0).sum())
        full = np.zeros((-(-d.shape[0] // n) * n, blocks.shape[1] * n), np.float32)
        full[:d.shape[0], :W] = d
        blocks[y // n:y // n + full.shape[0] // n] = full.reshape(-1, n, blocks.shape[1], n).mean((1, 3)) / 257
    if not changed:
        return [f'  against {b.name}: NOTHING CHANGED, not one pixel'], []
    order = np.argsort(-blocks, axis=None)[:200]
    worst = []
    for i in order:
        j, k = np.unravel_index(i, blocks.shape)
        x, y = int(k * n + n // 2), int(j * n + n // 2)
        if blocks[j, k] > 0 and all(abs(x - u) + abs(y - v) > 3 * n for u, v, _ in worst):
            worst.append((min(x, W - 1), min(y, H - 1), blocks[j, k]))
    worst = [(*a.master(x, y), v) for x, y, v in worst]
    return [f'  against {b.name}: {changed} pixels moved, {100 * changed / (W * H):.2f} % of the picture. The worst places, with '
            f'the mean change of {n} x {n} px in steps of 255:',
            '    ' + '; '.join(f'{x}, {y} ({v:.1f})' for x, y, v in worst[:12])], [(x, y) for x, y, _ in worst[:12]]


# ---- drawing ----

def _linear(v):
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def _curve(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)


_table = _linear(np.arange(65536) / 65535).astype(np.float32)


def _light(codes):
    codes = np.asarray(codes)
    return _table[codes if codes.dtype == np.uint16 else codes.astype(np.uint16) * 257]


def _averaged(a, k):
    """A picture of codes, k x k pixels made one, in light."""
    if k == 1:
        return np.array(a)
    h, w = (n // k * k for n in a.shape[:2])
    return np.concatenate([_coded(_curve(_light(a[y:y + 32 * k][:h - y, :w]).reshape(-1, k, w // k, k, 3).mean((1, 3))))
                           for y in range(0, h, 32 * k)])


def _shown(v, s, stops, as_, span):
    """What the eye gets: 8 bits. Without a lift the export's own 16, rounded."""
    if s.flat or isinstance(s, Array) and as_ in ('height', 'false colour'):
        v = np.asarray(v, np.float32) if v.ndim == 2 else np.asarray(v, np.float32).mean(2)
        lo, hi = span
        g = (np.clip((np.nan_to_num(v, nan=lo) - lo) / max(hi - lo, 1e-9), 0, 1) * 255).round().astype(np.uint8)
        return cv2.applyColorMap(g, cv2.COLORMAP_VIRIDIS)[..., ::-1].copy() if as_ == 'false colour' else g[..., None].repeat(3, 2)
    if isinstance(s, Array) and not s.coded:
        return np.round(_curve(np.nan_to_num(np.asarray(v, np.float32)) / s.white * 2. ** stops) * 255).astype(np.uint8)
    v = np.asarray(v)
    if stops:
        return np.round(_curve(_light(v) * 2. ** stops) * 255).astype(np.uint8)
    return v.copy() if v.dtype == np.uint8 else ((v.astype(np.uint32) + 128) // 257).astype(np.uint8)


def _span(flats, places):
    if not flats:
        return 0, 1
    v = np.concatenate([np.asarray(f.a, np.float32)[::max(1, f.a.shape[0] // 500), ::max(1, f.a.shape[1] // 500)].ravel()
                        for f in flats])
    v = v[np.isfinite(v)]
    return (float(v.min()), float(v.max())) if v.size else (0, 1)


def cut_to(mask, rect, step, shape):
    """A mask at a tile's own pixels, `step` master pixels each."""
    h, w = shape
    xs = ((np.arange(w) + .5) * step + rect[0]).astype(np.float32)
    ys = ((np.arange(h) + .5) * step + rect[1]).astype(np.float32)
    a = np.asarray(mask, np.float32)
    k = getattr(mask, 'step', None) or ph.current().size[0] / a.shape[1]
    ox, oy = getattr(mask, 'at', None) or (0, 0)
    mx, my = np.meshgrid((xs - np.float32(ox)) / np.float32(k) - .5, (ys - np.float32(oy)) / np.float32(k) - .5)
    return cv2.remap(np.ascontiguousarray(a), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _lines(image, mask):
    found, _ = cv2.findContours((mask > .5).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(image, found, -1, AMBER, 1)


def _words(v, s, first):
    """Colour ratios, or that nothing changed here."""
    v = np.asarray(v)
    if s.flat:
        f = v[np.isfinite(v)] if v.dtype.kind == 'f' else v
        return [f'{f.min():.4g} to {f.max():.4g}, middle {np.median(f):.4g}' if f.size else 'no number here']
    light = _light(v) if v.dtype.kind == 'u' else v.astype(np.float32) / s.white
    lit = light.reshape(-1, 3)
    lit = lit[lit.max(1) > .002]
    ratio = 'no light here' if len(lit) < 20 else 'red {:.2f}, blue {:.2f} of green'.format(
        *(float(np.median(lit[:, c]) / max(1e-6, np.median(lit[:, 1]))) for c in (0, 2)))
    same = first is not None and first.shape == v.shape and first.dtype == v.dtype and np.array_equal(first, v)
    return [ratio, 'NOTHING CHANGED HERE against the first side' if same else '']


def blocks(v):
    """The mean of the brightest channel in blocks of 16 x 16 px, codes of 255."""
    h, w = (n // BLOCK * BLOCK for n in v.shape[:2])
    return np.concatenate([v[y:y + 64 * BLOCK][:h - y, :w].max(2).reshape(-1, BLOCK, w // BLOCK, BLOCK).mean((1, 3))
                           for y in range(0, h, 64 * BLOCK)]) / 257 if h and w else np.zeros((0, 0))


def outline(S):
    """The animal, drawn twice, and why neither can be trusted, or ''.

    It is what stands lighter than the ground, and what shows structure as an animal does: light that varies by a fifth
    within a 240th of the picture's long edge, 40 px of 9,504. The first drawing adds what that encloses, up to a 48th, 200
    px, for a dim cell of a wing belongs to the wing; ground that the animal encloses so closely goes with it. The second also
    fills gaps of that width that lie open, as between a leg and the body. Where the two give two answers
    there is no figure. A dim part wider than some 300 px of 9,504 is taken for ground by both, enclosed or not.
    What the frame cuts open is not enclosed: the first leaves it out. A mask named 'subject' stands as it is."""
    if 'subject' in S.state.get('masks', {}):
        mask, _ = subject(S)
        return mask, mask, ''
    k = min(STEP, max(1, round(max(S.size) / 1188)))         # the step follows the picture's size
    if k == STEP:
        light = np.asarray(small(S))
    else:
        light = S.light
        h, w = (n // k for n in light.shape[:2])
        light = np.asarray(light[:h * k, :w * k], np.float32).reshape(h, k, w, k, 3).mean((1, 3))
    whole = lambda m: Field.of(np.asarray(m, np.float32), S, k, 'a mask')
    bright = lighter(S, light)
    if bright is None:
        every = whole(np.ones(light.shape[:2]))
        return every, every, 'Strehl found no ground here, so nobody can tell the animal from it'
    a = np.maximum(light, 0).max(2).astype(np.float32)
    mean = cv2.blur(a, (5, 5))
    rough = np.sqrt(np.maximum(cv2.blur(a * a, (5, 5)) - mean ** 2, 0)) > .2 * np.maximum(mean, 1e-5)
    rough = cv2.morphologyEx(rough.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) | bright
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    rough = np.pad(rough, 30, mode='edge')                  # past the frame all goes on as it is there
    wide, tight = (cv2.erode(cv2.morphologyEx(rough, cv2.MORPH_CLOSE, disc(r)), disc(2))[30:-30, 30:-30] | bright
                   for r in (12, 1))                        # structure shows two steps too far out
    open_ = np.pad(1 - tight, 1, constant_values=1)
    cv2.floodFill(open_, None, (0, 0), 0)                   # what is left of it is enclosed
    tight |= open_[1:-1, 1:-1] & wide
    why = 'the animal fills the frame, or the ground is as rough as an animal' if tight.mean() > .95 else ''
    return whole(tight), whole(wide), why


def _animal(S):
    return outline(S)[0]


def dim(shown, light, animal, corner=(0, 0), wide=None):
    """How many pixels of each place of 64 x 64 px were lit, 8 of 255 or more, on the animal; how many of those stand at
    2 or less in what is shown; how many off the animal do; and the first two again with the animal drawn the other way.
    Five maps, one number a place."""
    h, w = shown.shape[:2]
    down, right = -(-h // PLACE), -(-w // PLACE)
    out = np.zeros((5, down, right), np.int32)
    for j in range(down):
        a, b = (np.asarray(v[j * PLACE:(j + 1) * PLACE]).max(2) for v in (shown, light))
        on, far = (cut_to(m, (corner[0], corner[1] + j * PLACE), 1, b.shape) > .5 for m in (animal, animal if wide is None else wide))
        lit = b >= DARK * 257
        gone = lit & (a <= BLACK * 257 + 128)
        for n, m in enumerate((lit & on, gone & on, gone & ~on, lit & far, gone & far)):
            full = np.zeros(right * PLACE, np.int32)
            full[:w] = m.sum(0)
            out[n, j] = full.reshape(right, PLACE).sum(1)
    return out


def _bare(p):
    """The same settings with the ground as shot and without your code: what there is to be seen."""
    if not isinstance(p, Picture):
        return Picture(p.S, {'ground': 'as shot'}) if p.at_home else None
    if not p.code and not (p.recipe().get('backdrop') or {}).get('enabled', bool(p.recipe().get('backdrop'))):
        return None
    settings = {k: v for k, v in p.settings.items() if k != 'backdrop'} | {'ground_key_seeded': True}
    return Picture(p.S, settings, full=True)


def _dark(values, s, rect):
    """What the look says of light that went to black at one place."""
    bare = _bare(s.picture) if s.picture is not None else None
    if bare is None:
        return []
    light = bare.crop(rect)
    drawn = outline(s.S)
    return _dark_words(blocks(values), blocks(light), dim(values, light, drawn[0], rect, drawn[1]), rect, s.picture, drawn, ' here')


def _dark_whole(s):
    return [*how_bright(s.picture), *gone_black(s.picture)] if s.picture is not None and not isinstance(s, Quick) else []


def how_bright(p):
    """How bright the animal came out in a whole picture, in one line: its middle, and where its brightest tenth begins.
    Read at every eighth pixel, by the brightest of the three colours, as `gone_black` does."""
    v = np.asarray(p.whole()[::8, ::8]).max(2)
    corner = p.frame.rect[:2] if getattr(p, 'at_home', False) else (0, 0)
    if isinstance(p, Finished) and not p.at_home:           # turned or made smaller: the outline does not lie on it
        return []
    animal, _, doubt = outline(p.S)
    if doubt:                                               # the ground would be counted as the animal
        return []
    on = v[cut_to(animal, corner, 8, v.shape) > .5]
    if on.size < 100:
        return []
    half, top = (int(np.percentile(on, q) / 257 + .5) for q in (50, 90))
    return [f'how bright the animal is: half of it at {half} of 255 or darker, the brightest tenth at {top} or lighter'
            + ('. HALF OF IT IS AS GOOD AS BLACK: look before you show it' if half <= NEAR_BLACK else '')]


def gone_black(p):
    """The same of a whole picture. It makes both wholes, kept afterwards."""
    bare = _bare(p)
    if bare is None:
        return []
    drawn, corner = outline(p.S), p.frame.rect if getattr(p, 'at_home', False) else (0, 0)
    file = ph.home() / 'dark' / f'{ph.digest(p.key, bare.key, *(np.asarray(m).tobytes() for m in drawn[:2]), DARK, PLACE, BLOCK)}.npz'
    if file.is_file():
        with np.load(file) as f:
            maps = [f[k] for k in ('shown', 'light', 'dim')]
    else:
        shown, light = p.whole(), bare.whole()
        if shown.shape != light.shape:              # a file that was cut out of it
            x, y, w, h = p.frame.rect
            light = light[max(0, y):y + h, max(0, x):x + w]
            if shown.shape != light.shape:
                return []
        maps = [blocks(shown), blocks(light), dim(shown, light, drawn[0], corner, drawn[1])]
        file.parent.mkdir(exist_ok=True)
        closed.keep(file, lambda f: np.savez_compressed(f, shown=maps[0], light=maps[1], dim=maps[2]))
    return _dark_words(*maps, corner, p, drawn)


def _dark_words(shown, light, dims, corner, p, drawn, here=''):
    who = 'Whoever made this file did it; it may be meant' if isinstance(p, Finished) else \
        'Your code did it, or the ground key' if p.code else \
        "Strehl's ground key did it: develop(S, {'ground': 'as shot'}) shows what lies there"
    out = []
    lost = (shown <= BLACK) & (light >= LIT)
    if lost.any():
        j, i = np.unravel_index(np.argmax(np.where(lost, light, 0)), light.shape)
        out.append(f'BLACK WHERE THERE IS LIGHT: {lost.sum()} blocks of {BLOCK} px, {100 * lost.sum() / max(1, int((light >= LIT).sum())):.2f} '
                   f'% of what is lit here, the brightest at x {corner[0] + i * BLOCK + 8}, y {corner[1] + j * BLOCK + 8}. {who}.')
    lit, gone, off, lit2, gone2 = dims
    animal, why = np.asarray(drawn[0]) > .5, drawn[2]

    def worst(m):
        j, i = np.unravel_index(np.argmax(m), m.shape)
        return f'x {corner[0] + i * PLACE + PLACE // 2}, y {corner[1] + j * PLACE + PLACE // 2} ({100 * m[j, i] / PLACE ** 2:.0f} % of it)'
    big, bare = ((m >= PLACE ** 2 // 4) for m in (gone, off))      # a quarter of a place: less is grain at the edge of black
    if big.any():
        one, two = (100 * g.sum() / max(1, n.sum()) for g, n in ((gone, lit), (gone2, lit2)))
        if not why and abs(one - two) > max(.1, max(one, two) / 4):
            why = 'two ways to draw it give two answers'
        lost = f'those at {DARK} of 255 or more with the ground as shot, are at {BLACK} or less at these settings'
        many = f'{big.sum()} place{"s" if big.sum() > 1 else ""} of {PLACE} px lost a quarter or more, the largest at {worst(gone)}. {who}.'
        edge = np.concatenate([animal[0], animal[-1], animal[:, 0], animal[:, -1]]).mean() > .02
        if why:
            out.append(f"DIM LIGHT GONE BLACK: lit pixels{here}, {lost}. No share is given, for the animal's outline cannot be trusted: "
                       f"{why}. field(S, 'subject', points) draws it by hand. {many}")
        else:
            out.append(f"DIM LIGHT GONE BLACK: {one:.2f} % of the animal's lit pixels{here}, {lost}; the animal is "
                       f'{100 * animal.mean():.0f} % of the frame. ' + (
                           'The frame cuts the animal, and what is dim and lies open to that edge is not counted. '
                           if edge and not here and 'subject' not in p.S.state.get('masks', {}) else '') + many)
    if bare.any():
        out.append(f'{"Also g" if big.any() else "G"}round that was lit went black in {bare.sum()} place{"s" if bare.sum() > 1 else ""}, the '
                   f'largest at {worst(off)}. That is what the ground key is for, unless something of the animal lies there.')
    return out


def _tile(image, rect, step, title, words):
    """A tile with the master's x, y along its edges."""
    h, w = image.shape[:2]
    lines = [(t, n) for n, text in enumerate((title, words)) for t in textwrap.wrap(text, max(10, w // 7)) or ['']]
    out = np.full((h + BAR + max(FOOT, 4 + 15 * len(lines)), w + BAR, 3), DIM, np.uint8)
    out[BAR:BAR + h, BAR:BAR + w] = image
    every = next(n for n in (10, 20, 50, 100, 200, 500, 1000, 2000, 5000) if n / step >= 62)
    font = cv2.FONT_HERSHEY_SIMPLEX
    for v in range(-(-int(rect[0]) // every) * every, int(rect[0] + w * step), every):
        u = BAR + int((v - rect[0]) / step)
        cv2.line(out, (u, BAR - 5), (u, BAR - 1), INK, 1)
        if u + 34 < w + BAR:
            cv2.putText(out, str(v), (u + 2, BAR - 9), font, .4, INK, 1, cv2.LINE_AA)
    for v in range(-(-int(rect[1]) // every) * every, int(rect[1] + h * step), every):
        u = BAR + int((v - rect[1]) / step)
        cv2.line(out, (BAR - 5, u), (BAR - 1, u), INK, 1)
        if u + 40 < h + BAR:
            t = np.full((BAR - 6, 40, 3), DIM, np.uint8)
            cv2.putText(t, str(v), (2, 14), font, .4, INK, 1, cv2.LINE_AA)
            out[u + 1:u + 41, 0:BAR - 6] = np.rot90(t)
    for n, (t, which) in enumerate(lines):
        cv2.putText(out, t, (BAR, BAR + h + 14 + 15 * n), font, .42, INK if which == 0 else (170, 170, 170), 1, cv2.LINE_AA)
    return out


def _looks(S):
    folder = (S.folder if S is not None else ph.home()) / 'looks'
    folder.mkdir(parents=True, exist_ok=True)
    n = 1 + max((int(p.name[:4]) for p in folder.glob('[0-9][0-9][0-9][0-9]*.png')), default=0)
    return folder, n


def _pages(rows, where):
    """Tiles on sheets that nobody has to shrink."""
    folder, n = where
    lines, pages = [], []
    for row in rows:
        line, wide = [], 0
        for t in row:
            if line and wide + t.shape[1] > PAGE:
                lines.append(line)
                line, wide = [], 0
            line.append(t)
            wide += t.shape[1] + GAP
        lines.append(line)
    page, high = [], 0
    for line in lines:
        h = max(t.shape[0] for t in line)
        if page and high + h > PAGE:
            pages.append(page)
            page, high = [], 0
        page.append(line)
        high += h + GAP
    pages.append(page)
    files = []
    for k, page in enumerate(pages):
        wide = max(sum(t.shape[1] + GAP for t in line) for line in page)
        out = []
        for line in page:
            strip = np.full((max(t.shape[0] for t in line) + GAP, wide, 3), 16, np.uint8)
            x = 0
            for t in line:
                strip[:t.shape[0], x:x + t.shape[1]] = t
                x += t.shape[1] + GAP
            out.append(strip)
        while True:                                 # two looks at once do not take the same name
            file = folder / f'{n:04d}{"" if len(pages) == 1 else f"-{k + 1}"}.png'
            try:
                open(file, 'xb').close()
                break
            except FileExistsError:
                n += 1
        save(file, np.vstack(out))
        files.append(file)
    return files


def save(file, image):
    cv2.imencode('.png', image[..., ::-1])[1].tofile(file)


def seal(file, what):
    """Kept so that nobody reads it by chance: a key, the names of a blind look."""
    pathlib.Path(file).write_bytes(zlib.compress(json.dumps(what).encode()))


def unseal(file):
    return json.loads(zlib.decompress(pathlib.Path(file).read_bytes()))

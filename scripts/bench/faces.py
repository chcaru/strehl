"""Type for a page: the faces, how wide a line runs, and its letters as light. No call lives here.

A face is a file of this PC, or of the folder that a page names. Every writer sets each letter at the place that `run`
gives it, so a PNG, an SVG and a PDF have the same lines.
"""
import functools
import os
import pathlib

import numpy as np

PT = 25.4 / 72                                      # millimetres in a point
# What each word for a face means here, the best first: a file, and for a file of many weights where on its axes.
FACES = {
    'serif': (('pala.ttf', None), ('georgia.ttf', None), ('DejaVuSerif.ttf', None)),
    'italic': (('palai.ttf', None), ('georgiai.ttf', None), ('DejaVuSerif-Italic.ttf', None)),
    'narrow': (('bahnschrift.ttf', {'wght': 400, 'wdth': 75}), ('ARIALN.TTF', None), ('DejaVuSansCondensed.ttf', None)),
    'narrow bold': (('bahnschrift.ttf', {'wght': 600, 'wdth': 75}), ('ARIALNB.TTF', None), ('DejaVuSansCondensed-Bold.ttf', None))}


def folders():
    """Where the PC keeps its faces."""
    named = [pathlib.Path(p) for p in (os.environ.get('WINDIR', 'C:/Windows') + '/Fonts', '/usr/share/fonts/truetype',
                                       '/usr/share/fonts', '/Library/Fonts', '/System/Library/Fonts')]
    return [p for p in named if p.is_dir()]


def find(word, mine=None):
    """The file and the axes for a face: `mine` is what the page says, {'serif': 'a file', or ('a file', {'wght': 400})}."""
    if word not in FACES:
        raise ValueError(f'no face is called {word!r}. There are {", ".join(FACES)}')
    if mine and mine.get(word):
        what = mine[word]
        file, axes = what if isinstance(what, (list, tuple)) else (what, None)
        if not pathlib.Path(file).is_file():
            raise FileNotFoundError(f'the page takes its {word} from {file}, and that file is not there')
        return str(file), axes
    for name, axes in FACES[word]:
        for folder in folders():
            for file in (folder / name, *folder.glob(f'*/{name}')):
                if file.is_file():
                    return str(file), axes
    raise FileNotFoundError(f"this PC has none of the files for the face {word!r}: {', '.join(n for n, _ in FACES[word])}. "
                            "Name one of yours: compose(..., faces={'" + word + "': 'a file.ttf'})")


@functools.lru_cache(32)
def _kept(file, axes):
    return Face(file, dict(axes) if axes else None)


def _face(file, axes):
    f = _kept(file, axes)
    if not pathlib.Path(f.file).is_file():          # the store was cleared, or another one is in use now: cut it again
        _kept.cache_clear()
        f = _kept(file, axes)
    return f


def face(word, mine=None):
    file, axes = find(word, mine)
    return _face(file, tuple(sorted(axes.items())) if axes else None)


class Face:
    """One face: `file`, a plain TrueType file, `wide(letter)`, `glyph(letter)`, and `may`, whether its maker lets it lie
    in a file that is handed on."""

    def __init__(self, file, axes=None):
        from fontTools.ttLib import TTFont
        self.first = file
        self.file = _still(file, axes) if axes else file
        self.font = t = TTFont(self.file)
        self.em, self.map = t['head'].unitsPerEm, t.getBestCmap()
        self.name = t['name'].getDebugName(6) or pathlib.Path(file).stem
        self.family = t['name'].getDebugName(16) or t['name'].getDebugName(1) or self.name
        self.italic = bool(t['OS/2'].fsSelection & 1)
        self.weight = t['OS/2'].usWeightClass
        kind = t['OS/2'].fsType
        self.may = 'glyf' in t and not kind & 0x0300 and kind & 0x000F != 2
        self._wide = t['hmtx'].metrics
        self._pairs = {}
        for table in (t['kern'].kernTables if 'kern' in t else ()):
            self._pairs |= getattr(table, 'kernTable', {})

    def glyph(self, letter):
        """The name of the shape of a letter; None where the face has none."""
        return self.map.get(ord(letter))

    def wide(self, letter):
        """How far a letter runs, in ems."""
        return self._wide[self.glyph(letter) or '.notdef'][0] / self.em

    def pair(self, a, b):
        """How much nearer two letters stand, in ems; mostly below zero."""
        return self._pairs.get((self.glyph(a), self.glyph(b)), 0) / self.em


def _still(file, axes):
    """A plain file of one weight and width, cut once from a file of many and kept."""
    from . import closed
    from . import photograph as ph
    out = ph.home() / 'known' / f'{pathlib.Path(file).stem}-{ph.digest(ph.fingerprint(file), axes)}.ttf'
    if not out.is_file():
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
        t = instancer.instantiateVariableFont(TTFont(file), axes)
        out.parent.mkdir(parents=True, exist_ok=True)
        closed.keep(out, t.save)
    return str(out)


def run(text, size, f, track=0):
    """One line of type: ([(letter, x in mm), ...], its width in mm). `size` in points; `track` opens it, in thousandths."""
    at, out, before, k = 0.0, [], None, size * PT
    for letter in text:
        if before is not None:
            at += (f.pair(before, letter) + track / 1000) * k
        out.append((letter, at))
        at += f.wide(letter) * k
        before = letter
    return out, at


def lacks(text, f):
    """The letters of a text that a face has no shape for."""
    return sorted({c for c in text if c > ' ' and f.glyph(c) is None})


def folded(text, size, f, wide=None):
    """A text as lines, none wider than `wide` mm if a word allows it. A line break in the text stays."""
    out = []
    for line in str(text).split('\n'):
        words, now = line.split(' '), ''
        for w in words:
            longer = f'{now} {w}' if now else w
            if wide and now and run(longer, size, f)[1] > wide:
                out.append(now)
                now = w
            else:
                now = longer
        out.append(now)
    return out


@functools.lru_cache(64)
def _letters(file, px):
    from PIL import ImageFont
    return ImageFont.truetype(file, px, layout_engine=ImageFont.Layout.BASIC)


def light(line, size, f, k, turn=0.0, off=(0, 0)):
    """Letters at `k` pixels a mm: (how much of each pixel they cover, 0 to 255, and the x, y in pixels of the first one from the
    beginning of the line), no larger than their ink; (None, (0, 0)) if they have none. `line` is a few letters of what `run`
    gave; `turn` in degrees, clockwise; `off`, how far into its pixel the line begins."""
    from PIL import Image, ImageDraw
    import cv2
    px = size * PT * k
    m = 4 if px < 150 else 2 if px < 600 else 1     # drawn so many times larger, then averaged
    letters = _letters(f.file, px * m)
    boxes = np.array([np.add(letters.getbbox(c, anchor='ls'), (x * k * m, 0) * 2) for c, x in line])
    boxes = boxes[(boxes[:, 2] > boxes[:, 0]) & (boxes[:, 3] > boxes[:, 1])]
    if not len(boxes):
        return None, (0, 0)
    fx, fy = (0, 0) if turn else off
    x0, y0 = (int(np.floor((v + o * m) / m)) - 1 for v, o in zip(boxes[:, :2].min(0), (fx, fy)))
    x1, y1 = (int(np.ceil((v + o * m) / m)) + 1 for v, o in zip(boxes[:, 2:].max(0), (fx, fy)))
    image = Image.new('L', ((x1 - x0) * m, (y1 - y0) * m))
    pen = ImageDraw.Draw(image)
    for letter, x in line:
        pen.text(((x * k + fx - x0) * m, (fy - y0) * m), letter, 255, font=letters, anchor='ls')
    a = np.asarray(image)
    if not turn:
        return (cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) if m > 1 else a), (x0, y0)
    t = np.radians(turn)
    c, s = np.cos(t), np.sin(t)
    corners = np.array([(x * c - y * s, x * s + y * c) for x in (x0, x1) for y in (y0, y1)]) + off
    u0, v0 = np.floor(corners.min(0)).astype(int) - 1
    u1, v1 = np.ceil(corners.max(0)).astype(int) + 1
    ox, oy, half = u0 - off[0], v0 - off[1], .5
    back = np.array([[c, s, m * (c * ox + s * oy - x0) + half * (c + s) - half],      # from a point of the turned sheet to the
                     [-s, c, m * (c * oy - s * ox - y0) + half * (c - s) - half]])    # straight one, middle of a dot to middle
    turned = cv2.warpAffine(a, back, ((u1 - u0) * m, (v1 - v0) * m), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    return (cv2.resize(turned, (u1 - u0, v1 - v0), interpolation=cv2.INTER_AREA) if m > 1 else turned), (u0, v0)

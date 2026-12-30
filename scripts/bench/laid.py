"""A page laid out: where each picture lies, where its places come to, and every pane turned into marks. No call lives here."""
import math
import pathlib
import textwrap
from typing import NamedTuple

import numpy as np

from . import draw, faces, scale
from . import arrays, marks as mk
from . import photograph as ph

AIR = 1.5                                           # mm between a word and its line
OUT = 6.0                                           # mm from a picture to the names that Strehl places beside it
LINE = 1.24                                         # from one line of words to the next, in sizes of the type
SMALLEST = 6                                        # points: smaller type is said, not refused
EMPTY = 5 * 257                                     # codes: no brighter is black


def worded(stands):
    """Everything that is written on the page, with its source: (pane, text, source, whether it hangs on a place)."""
    for name, p in stands.items():
        if p['kind'] == 'words':
            yield name, p['text'], p.get('source'), p.get('at') is not None
        elif p['kind'] == 'pen':
            for m in p['marks'].values():
                if m['mark'] == 'words' and not m.get('off'):
                    yield name, m['text'], m.get('source'), bool(p.get('on'))


# ---- pictures on the page ---------------------------------------------------------------------------------

def history_of(edits):
    """The history's file beside a settings file: `history_path` in crates/strehl-edit/src/history.rs."""
    edits = pathlib.Path(edits)
    end = '.strehl-edits.json'
    return edits.with_name(edits.name.removesuffix(end) + '.strehl-history.jsonl') if edits.name.endswith(end) else edits.with_suffix('.history')


def now(S):
    """The photograph as it stands, and how that is known. Where it has a history, what stands is what its steps come to: one that was
    taken back is not in it. Without one, or without the program that reads it, it is the person's own settings."""
    from . import history
    from .develop import Picture, plain
    edits = pathlib.Path(history._edits(S))
    file = history_of(edits)
    if not file.is_file():
        return plain(S), 'the photograph as it stands now'
    state = [(str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in (file, edits) if p.is_file()]
    if getattr(S, '_laid_as', (None,))[0] != state:         # the history is asked again only when a line came to it
        try:
            S._laid_as = state, history.offered(S)[0], 'the photograph as it stands now, by its history'
        except FileNotFoundError:
            S._laid_as = state, None, ('the photograph by its settings file alone: it has a history too, and the program that reads it, '
                                       'strehl-history, is not named here')
    _, settings, said = S._laid_as
    return Picture(S, settings, full=True) if settings else plain(S), said


def key(S, of):
    """What the pixels of a pane depend on. A live photograph has another key after every change of its settings, master or frame."""
    if of['of'] == 'photograph':
        return now(S)[0].key + ph.digest(S.state.get('frame'))
    if of['of'] == 'kept':
        note = S.state.get('pictures', {}).get(of['name']) or S.entry.get(of['name'])
        return ph.digest('kept', of['name'], note, S.state.get('frame'))
    if of['of'] == 'step':
        from .steps import picture
        return picture(S, of).key + ph.digest(S.state.get('frame'))
    return ph.digest(of)


class Source:
    """The pixels behind a pane, and how the master's x, y lie in them."""

    def __init__(self, page, of):
        from .develop import Finished, named
        S = page.S
        self.frame, self.k, self.off = None, 1.0, (0.0, 0.0)
        self.master = None                          # the SHA-256 of the master that it shows, `k` of its own pixels for one of that:
                                                    # a record says so, or the pixels do. Without it no size bar gets a length
        self.what = 'the photograph'
        if of['of'] == 'array':
            self.a = np.load(page.folder / of['file'], mmap_mode='r')
            self.a = self.a if self.a.ndim == 3 else np.repeat(self.a[..., None], 3, 2)
            if of['known']:
                self.k, self.off = 1 / of['step'], of['at']
            self.said, self.master, self.what = of['said'], of.get('master'), 'the array'
            if of['known'] and not self.master:
                self.said += ', taken for the whole picture because it has its shape'
        else:
            if of['of'] == 'file':
                path = pathlib.Path(of['path'])
                if not path.is_file():
                    raise FileNotFoundError(f'the page shows {path}, and that file is gone')
                if ph.fingerprint(path) != of['sha']:
                    raise ValueError(f'{path.name} is another picture than the one that was laid on the page. Lay it on anew: c.pane(...)')
                p = Finished(path, S)
            elif of['of'] == 'step':
                from .steps import picture
                p, said = picture(S, of), 'the photograph, its steps one over the other'
            else:
                p, said = now(S) if of['of'] == 'photograph' else (named(S, of['name']), '')
            if isinstance(p, Finished):
                self.a, self.frame, self.k = p.array, p.frame, p.scale if p.frame else 1.0
                note = ph.read(ph.home() / 'files' / (ph.fingerprint(p.path) + '.json'))
                self.what = f'the file {p.path.name}' if of['of'] == 'file' or of['name'] == 'theirs' else f'{of["name"]!r}'
                if of['of'] == 'kept' and of['name'] in S.state.get('pictures', {}):
                    note = S.state['pictures'][of['name']] | {'stack': S.name}          # the bench made it, and wrote down of what
                if note and note['stack'] == S.name and p.frame and not note.get('code', True) \
                        and self.a.shape[1] >= 100:         # a smaller one was rounded to whole pixels by more than half in 100
                    self.master = note.get('light')
            else:
                file, self.frame = p.finished()
                self.a = ph.opened(file)
                self.master = ph.fingerprint(p.S.master) if not p.code else None
                self.what = 'the photograph' if of['of'] in ('photograph', 'step') else f'{of["name"]!r}'
            self.said = said if of['of'] in ('photograph', 'step') else \
                f'{of["name"]!r}, which stays as it was kept' if of['of'] == 'kept' else f'the file {p.path.name}' + (
                    '' if self.master else ', taken for the whole picture because it has its size' if p.frame else
                    ", and nobody knows its frame: its places are its own x, y, and not the master's")
        origin = arrays.of_files([of['path']]) if of['of'] == 'file' else S.marks
        self.said += f' ({", ".join(origin)})' * bool(origin)               # no camera's picture is called one wherever it is laid
        self.high, self.wide = self.a.shape[:2]
        self._cut = None

    @property
    def sure(self):
        """Whether it is known to show a master, and at which step."""
        return self.master is not None

    @property
    def cut(self):
        """Where what the picture shows runs out of its frame, in words: 'on the left and above'; '' where the picture ends in black
        all round, or where its ground is no black at all, for then nothing tells."""
        if self._cut is None:
            sides = {'on the left': self.a[:, 0], 'above': self.a[0], 'on the right': self.a[:, -1], 'below': self.a[-1]}
            lit = {n: float((np.asarray(v).max(-1) > EMPTY).mean()) for n, v in sides.items()}
            hit = [n for n, v in lit.items() if v > .01]
            self._cut = '' if min(lit.values()) > .5 else ' and '.join([', '.join(hit[:-1]), hit[-1]] if len(hit) > 1 else hit)
        return self._cut

    def to(self, x, y):
        """The middle of the master's pixel x, y, in this picture."""
        x, y = x + .5, y + .5
        if self.frame:
            x, y = self.frame.finished(x, y)
        return (x - self.off[0]) * self.k, (y - self.off[1]) * self.k

    def back(self, x, y):
        """A place in this picture as the master's x, y, 0 at the edge of its first pixel."""
        x, y = x / self.k + self.off[0], y / self.k + self.off[1]
        return self.frame.master(x, y) if self.frame else (x, y)


class Place:
    """A picture in its box: `box` in mm, on whole dots of the page; `rect`, what of the picture lies in it, in its pixels."""

    def __init__(self, page, p, source):
        self.source, dot = source, page.dpi / 25.4
        left, top, *more = p.get('box') or (0, 0, *page.size)
        w, h = more[0], more[1] if len(more) > 1 else None
        if p.get('size'):
            cw = p['size'] * source.k
            ch = cw * (h / w if h else 1)
            cx, cy = source.to(*p['at'])
            self.rect = (cx - cw / 2, cy - ch / 2, cw, ch)
        else:
            self.rect = (0.0, 0.0, float(source.wide), float(source.high))
        cw, ch = self.rect[2:]
        each = min(w / cw, h / ch) if h else w / cw
        room = h if h else each * ch
        self.dots = max(1, round(each * cw * dot)), max(1, round(each * ch * dot))
        x, y = round((left + (w - each * cw) / 2) * dot), round((top + (room - each * ch) / 2) * dot)
        self.box = (x / dot, y / dot, self.dots[0] / dot, self.dots[1] / dot)
        self.each = self.box[2] / cw, self.box[3] / ch                          # mm for a pixel of the picture

    def mm(self, x, y):
        px, py = self.source.to(x, y)
        return self.box[0] + (px - self.rect[0]) * self.each[0], self.box[1] + (py - self.rect[1]) * self.each[1]

    def back(self, x, y):
        """The master's pixel at a place of the page."""
        return tuple(math.floor(v) for v in self._back(x, y))

    def affine(self):
        """Six numbers that lead from mm of the page to what `mm` takes: x = a X + b Y + c, y = d X + e Y + f."""
        o, a, b = (np.subtract(self._back(*p), .5) for p in ((0, 0), (100, 0), (0, 100)))
        a, b = (a - o) / 100, (b - o) / 100
        return [float(v) for v in (a[0], b[0], o[0], a[1], b[1], o[1])]

    def _back(self, x, y):
        return self.source.back((x - self.box[0]) / self.each[0] + self.rect[0], (y - self.box[1]) / self.each[1] + self.rect[1])

    @property
    def a_pixel(self):
        """How many mm of the page a pixel of the master takes; where nobody knows how the picture lies in the master, a pixel of its own."""
        return self.each[0] * (self.source.k if self.source.sure else 1)


# ---- names beside a picture --------------------------------------------------------------------------------

def beside(page, stands):
    """Where the words go that nobody gave a place: level with what they name, at the nearer side of the picture, one below
    the other. They are placed as the code alone says, so that nothing else jumps when a hand moves one."""
    out, sides, mine = {}, {}, page._setting('faces', None)
    for name, p in stands.items():
        on = stands.get(p.get('on'))
        if p['kind'] == 'words' and 'box' not in p and on and on.get('kind') == 'picture' and not p.get('off') and not on.get('off'):
            q = page._place(on)
            x, y = q.mm(*p['at'])
            left = x < q.box[0] + q.box[2] / 2
            size = p.get('size', 11)
            wide = max(faces.run(t, size, faces.face(p.get('face', 'italic'), mine))[1] for t in p['text'].split('\n'))
            sides.setdefault((p['on'], left), []).append([y, x, name, wide, size, q])
    for (_, left), rows in sides.items():
        rows.sort(key=lambda r: r[:2])
        ys, room = [r[0] for r in rows], [r[4] * faces.PT * 1.25 for r in rows]
        for _ in range(200):                        # push apart what stands too near, both ways alike
            still = True
            for i in range(len(ys) - 1):
                near = (room[i] + room[i + 1]) / 2 - (ys[i + 1] - ys[i])
                if near > 1e-6:
                    ys[i], ys[i + 1], still = ys[i] - near / 2, ys[i + 1] + near / 2, False
            if still:
                break
        for (y, x, name, wide, size, q), at in zip(rows, ys):
            edge = q.box[0] - OUT if left else q.box[0] + q.box[2] + OUT
            edge = max(edge, wide + 2) if left else min(edge, page.size[0] - wide - 2)
            out[name] = (edge, at, 'right' if left else 'left')
    return out


# ---- marks ------------------------------------------------------------------------------------------------

def box_round(w):
    """The box round a line of words that lies level or turned: x0, y0, x1, y1."""
    t, h = math.radians(w.turn), w.size * faces.PT
    p = np.array([(x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)) for x in (0, w.wide) for y in (-.7 * h, .2 * h)])
    return (*(p.min(0) + w.at), *(p.max(0) + w.at))


def touch(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Begin(NamedTuple):
    text: str                                       # folded
    x: float                                        # where its first line begins, on the line that letters stand on
    y: float
    align: str
    size: float
    face: str


def begins(page, p, beside, place):
    """Where the words of a pane stand: at their box, beside their picture, or on their place."""
    size, face, em = p.get('size', 11), p.get('face', 'italic' if p.get('at') else 'serif'), p.get('size', 11) * faces.PT
    if p.get('box'):
        x, top, *more = p['box']
        text = '\n'.join(faces.folded(p['text'], size, faces.face(face, page._setting('faces', None)), more[0] if more else None))
        return Begin(text, x, top + .72 * em, p.get('align', 'left'), size, face)
    x, y, align = beside or (*place.mm(*p['at']), 'left')
    return Begin(p['text'], x, y + .24 * em, align, size, face)


def strange(source, S):
    """Why no scale holds for the pixels of a picture."""
    if source.sure:
        return scale.why(S, source.master)
    return f'no record says of which master {source.what} shows the pixels, and how many, so no scale holds for it'


def under(q):
    """Where a bar stands that nobody gave a place: below its picture."""
    return q.box[0], q.box[1] + q.box[3] + 6


class Drawer:
    """One pane, turned into marks."""

    def __init__(self, page, name, place, light, k, out, told):
        self.page, self.name, self.place, self.light, self.k, self.out, self.told = page, name, place, light, k, out, told
        self.mine = page._setting('faces', None)

    def rgb(self, colour):
        return mk.rgb(colour, self.light)

    def to(self, p):
        return np.array([self.place.mm(x, y) for x, y in p] if self.place else p, np.float64)

    def line(self, points, width, colour, strength=1, dash=None, closed=False, key=''):
        p = np.asarray(points, np.float64)
        self.out.append(mk.Line(np.vstack([p, p[:1]]) if closed else p, width, self.rgb(colour), strength, dash and tuple(dash), self.name, key))

    def type(self, text, x, y, size, face, colour, align='left', strength=1, turn=0, source=None, key='', track=0):
        """Lines of type, the first standing on y; what it marks for its source goes along. Gives the box round it, level."""
        f = faces.face(face, self.mine)
        lacks = faces.lacks(text.replace('\n', ''), f)
        if lacks:
            self.told.append(f'{self.name!r}: the face {f.family} has no {" ".join(lacks)}')
        if size < SMALLEST:
            self.told.append(f'{self.name!r} is set in {size:g} points, which few can read')
        t = math.radians(turn)
        em, box = size * faces.PT, [x, y - .72 * size * faces.PT, x, y]
        rows = text.split('\n')
        for i, row in enumerate(rows):
            line, wide = faces.run(row, size, f, track)
            dx, dy = {'left': 0, 'middle': -wide / 2, 'right': -wide}[align], i * LINE * em
            at = x + dx * math.cos(t) - dy * math.sin(t), y + dx * math.sin(t) + dy * math.cos(t)
            self.out.append(mk.Words(at, row, line, wide, size, face, self.rgb(colour), strength, turn, self.name, key))
            box = [min(box[0], at[0]), box[1], max(box[2], at[0] + wide), y + dy]
            if i == len(rows) - 1 and source == 'seen':
                a, b, r = wide + .22 * em, -.52 * em, .12 * em
                self.ring(at[0] + a * math.cos(t) - b * math.sin(t), at[1] + a * math.sin(t) + b * math.cos(t), r, colour, key)
                box[2] += .34 * em
        if source == 'open':
            g = .35 * em
            x0, y0, x1, y1 = box[0] - g, box[1] - g, box[2] + g, box[3] + .2 * em + g
            self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .12, 'amber', closed=True, key=key)
            box = [x0, y0, x1, y1]
        return box

    def ring(self, x, y, r, colour, key=''):
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False)              # as heavy as a letter's stroke, so that a small screen shows it
        self.line(np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1), .28 * r, colour, closed=True, key=key)

    def window(self, q):
        """How many dots a picture has, and which of them lie on the page: y0, y1, x0, x1. None where none does. Nothing is ever made of
        the others, for a box may be a hundred times as large as its page."""
        w, h = (max(1, round(v * self.k)) for v in q.box[2:])
        x, y = (round(v * self.k) for v in q.box[:2])
        W, H = (round(v * self.k) for v in self.page.size)
        part = max(0, -y), min(h, H - y), max(0, -x), min(w, W - x)
        if part[0] >= part[1] or part[2] >= part[3]:
            self.told.append(f'{self.name!r} lies outside the page')
            part = None
        return w, h, part

    def step(self, q, under, strength, show='after'):
        """A step of the photograph: the picture after it, only where it is another than the one before, so that a pile of them is the picture
        itself. With `show` what it did is drawn there instead."""
        w, h, part = self.window(q)
        if part is None:
            return
        y0, y1, x0, x1 = part
        # The rows that were asked for last, before and after: one place for all steps of a page, for their sheets are drawn one after the other.
        last, me = self.page.__dict__.setdefault('_rows', {}), object()

        def two(*at):
            if (me, at) not in last:
                last.clear()
                here = y0 + at[0], y0 + at[1], x0 + at[2], x0 + at[3]
                last[me, at] = tuple(draw.shrunk(p.source.a, p.rect, w, h, here) for p in (q, under))
            return last[me, at]

        def did(*at):
            """How much lighter it made each dot, in stops, and whether anything changed there at all."""
            from .look import _light
            a, b = two(*at)
            stops = np.log2((_light(a) + np.float32(1e-4)) / (_light(b) + np.float32(1e-4)))
            return np.take_along_axis(stops, np.abs(stops).argmax(-1)[..., None], -1)[..., 0], (a != b).any(-1)

        def paint(name, a, b, c, d):
            return np.broadcast_to(np.uint16(np.round(np.float32(self.rgb(name)) * 65535)), (b - a, d - c, 3))
        shape = y1 - y0, x1 - x0
        cover = draw.Lazy(shape, lambda *at: np.not_equal(*two(*at)).any(-1).astype(np.float32))
        codes = draw.Lazy((*shape, 3), lambda *at: two(*at)[0])
        if show == 'did':                           # full at one stop, and a fifth at least, so that nothing changed unseen
            codes = draw.Lazy((*shape, 3), lambda *at: np.where(did(*at)[0][..., None] < 0, paint('blue', *at), paint('amber', *at)))
            cover = draw.Lazy(shape, lambda *at: (lambda far, there: (np.clip(.2 + .8 * np.abs(far), 0, 1) * there).astype(np.float32))(*did(*at)))
        elif show == 'mask':
            codes = draw.Lazy((*shape, 3), lambda *at: paint('white', *at))
        box = q.box if shape == (h, w) else (q.box[0] + x0 / self.k, q.box[1] + y0 / self.k, shape[1] / self.k, shape[0] / self.k)
        self.out.append(mk.Image(box, codes, cover, strength, self.name, ''))

    def picture(self, q, behind, strength, key=''):
        w, h, part = self.window(q)
        if part is None:
            return
        more = q.rect[2] / w
        if more < .995:
            self.told.append(f'{self.name!r} is drawn {1 / more:.2g} times larger than its pixels: it shows no more than they hold')
        y0, y1, x0, x1 = part
        shaded = Drawer(self.page, self.name, q, self.light, self.k, self.out, self.told)

        def dots(a, b, c, d):
            here = y0 + a, y0 + b, x0 + c, x0 + d
            out = draw.shrunk(q.source.a, q.rect, w, h, here)
            for m in behind:
                shaded.shade(out, m, here)
            return out
        box = q.box if (y1 - y0, x1 - x0) == (h, w) else (q.box[0] + x0 / self.k, q.box[1] + y0 / self.k, (x1 - x0) / self.k, (y1 - y0) / self.k)
        self.out.append(mk.Image(box, draw.Lazy((y1 - y0, x1 - x0, 3), dots), None, strength, self.name, key))

    def shade(self, out, m, part):
        """The light under a pane, changed in the dots `part` of its picture."""
        from .look import _curve, _light
        for x, y, cover in self.cover(m, part):
            here = out[y:y + cover.shape[0], x:x + cover.shape[1]]
            lit = _light(here) * np.float32(m['gain'])
            if m.get('tint'):
                lit = lit * _light(np.uint16([[np.round(np.array(self.rgb(m['tint'])) * 65535)]]))
            here[:] = np.round((here / 65535. * (1 - cover[..., None]) + _curve(lit) * cover[..., None]) * 65535)

    def cover(self, m, part):
        """How much of a picture's dots an area or a mask covers, within `part`: strips (x, y, cover), counted from its corner."""
        if 'points' in m:
            y0, y1, x0, x1 = part
            return draw.filled((self.to(m['points']) - self.place.box[:2]) * self.k - (x0, y0), (x1 - x0, y1 - y0))
        return self.over(m, part, 255)

    def over(self, m, part, most=1):
        """A mask or values, at the dots `part` of the picture that it hangs on, in strips (x, y, value)."""
        import cv2
        q, (y0, y1, x0, x1) = self.place, part
        s, kept = q.source, np.load(self.page.folder / m['file'], mmap_mode='r')

        def place(x, y):                            # a dot of the picture to a cell of the mask: straight all the way, so three say all
            x, y = s.back((x + .5) / self.k / q.each[0] + q.rect[0], (y + .5) / self.k / q.each[1] + q.rect[1])
            return np.array([(x - m['at'][0]) / m['step'] - .5, (y - m['at'][1]) / m['step'] - .5])
        o = place(0, 0)
        a, b = (place(1000, 0) - o) / 1000, (place(0, 1000) - o) / 1000
        for top in range(y0, y1, draw.TILE):
            h, w = min(y1 - top, draw.TILE), x1 - x0
            begin = o + a * x0 + b * top
            ends = np.array([begin, begin + a * w, begin + b * h, begin + a * w + b * h])
            lo = np.maximum(np.floor(ends.min(0)).astype(int) - 2, 0)
            hi = np.minimum(np.ceil(ends.max(0)).astype(int) + 3, kept.shape[::-1])
            if (lo >= hi).any():
                yield 0, top - y0, np.zeros((h, w), np.float32)
                continue
            here = kept[lo[1]:hi[1], lo[0]:hi[0]].astype(np.float32) / most
            yield 0, top - y0, cv2.warpAffine(here, np.stack([a, b, begin - lo], 1), (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                                              borderMode=cv2.BORDER_CONSTANT)

    def pen(self, marks, strength):
        for key, m in marks.items():
            if m.get('off') or m['mark'] == 'behind':
                continue
            if m['mark'] == 'line':
                p = self.to(m['points'])
                self.line(p, m['width'], m['colour'], m['strength'] * strength, m['dash'], m['closed'], key)
                if m['ends'] == 'arrow':
                    a, b = p[-2], p[-1]
                    u = (b - a) / max(np.hypot(*(b - a)), 1e-9)
                    n, size = np.array([-u[1], u[0]]), max(1.4, 9 * m['width'])
                    self.out.append(mk.Area(np.array([b, b - u * size + n * size * .3, b - u * size - n * size * .3]), self.rgb(m['colour']),
                                            m['strength'] * strength, self.name, key))
            elif m['mark'] == 'area':
                self.area(m, strength, key)
            elif m['mark'] == 'words':
                x, y = self.to([m['at']])[0]
                self.type(m['text'], x, y, m['size'], m['face'], m['colour'], m['align'], strength, m['turn'], m['source'], key)
            elif m['mark'] == 'picture':
                self.picture(self.page._place(m), [], strength, key)

    def area(self, m, strength, key):
        s = m['strength'] * strength
        if 'points' in m and 'values' not in m:
            self.out.append(mk.Area(self.to(m['points']), self.rgb(m['colour']), s, self.name, key))
            return
        q = self.place
        _, _, part = self.window(q)
        if part is None:
            return
        hides, values = m if 'points' in m else m['mask'], m.get('values')

        def laid(yields, part):
            out = np.zeros((part[1] - part[0], part[3] - part[2]), np.float32)
            for x, y, c in yields:
                out[y:y + c.shape[0], x:x + c.shape[1]] = np.nan_to_num(c)
            return out
        cover = lambda part: laid(self.cover(hides, part), part)
        value = lambda part: laid(self.over(values, part), part)
        rows, columns, most, below = [], [], 0.0, False                 # looked through once in strips, and none is kept
        for y in range(part[0], part[1], draw.TILE):
            strip = y, min(part[1], y + draw.TILE), *part[2:]
            c = cover(strip)
            ys, xs = np.flatnonzero(c.any(1)), np.flatnonzero(c.any(0))
            if not len(ys):
                continue
            rows += [y + ys[0], y + ys[-1] + 1]
            columns += [part[2] + xs[0], part[2] + xs[-1] + 1]
            if values:
                v = value(strip)
                most, below = max(most, float(np.abs(v[c > .5]).max(initial=0))), below or bool((v < 0).any())
        if not rows:
            self.told.append(f'{self.name!r}, {key}, lies nowhere on its picture')
            return
        y0, y1, x0, x1 = min(rows), max(rows), min(columns), max(columns)                      # only the part that is covered
        here = lambda a, b, c, d: (y0 + a, y0 + b, x0 + c, x0 + d)
        flat = lambda name: np.uint16(np.round(np.float32(self.rgb(name)) * 65535))
        shape, codes = (y1 - y0, x1 - x0), np.broadcast_to(flat(m['colour']), (y1 - y0, x1 - x0, 3))
        shown = draw.Lazy(shape, lambda *at: cover(here(*at)))
        if values:
            most = most or 1.0
            shown = draw.Lazy(shape, lambda *at: cover(here(*at)) * np.clip(np.abs(value(here(*at))) / most, 0, 1))
            if below:
                codes = draw.Lazy((*shape, 3), lambda *at: np.where(value(here(*at))[..., None] < 0, flat('blue'), flat(m['colour'])))
            self.told.append(f'{self.name!r}, {key}: full colour is {most:.4g}')
        box = (q.box[0] + x0 / self.k, q.box[1] + y0 / self.k, (x1 - x0) / self.k, (y1 - y0) / self.k)
        self.out.append(mk.Image(box, codes, shown, s, self.name, key))

    def words(self, p, beside):
        text, x, y, align, size, face = begins(self.page, p, beside, self.place)
        em, source = size * faces.PT, p.get('source')
        colour = 'amber' if source == 'open' else p.get('colour', 'ink')
        box = self.type(text, x, y, size, face, colour, align, p.get('strength', 1), p.get('turn', 0), source, 'words')
        if not p.get('at') or not self.place:
            return
        end = np.array(self.place.mm(*p['at']))
        level = y - .24 * em
        if box[0] <= end[0] <= box[2] and box[1] <= end[1] <= box[3]:
            return                                  # the words lie on their own place: no line
        side = end[0] < (box[0] + box[2]) / 2
        begin = box[0] - AIR if side else box[2] + AIR
        run = abs(end[0] - begin) if (end[0] < begin) == side else 0
        drop = abs(end[1] - level)
        bend = end[0] + (1 if side else -1) * min(drop, run)            # level, then down at 45 degrees to its end
        points = [(begin, level)] + ([(bend, level)] if drop > .02 and abs(bend - begin) > .05 else []) + [tuple(end)]
        if box[0] <= end[0] <= box[2]:              # right above or below its words: straight to them, and never through them
            up = end[1] < box[1]
            points = [(end[0], box[1] - .5 * AIR if up else box[3] + (.05 if source == 'open' else .25) * em + .5 * AIR), tuple(end)]
        shade = 'amber' if source == 'open' else 'ink'
        r, strong = .35, p.get('strength', 1)
        ground = mk.colour([v for v in mk.rgb(self.page._setting('colour', 'black'))])     # an edge of the page's colour: it shows on
        self.line(points, .42, ground, .7 * strong, key='edge')                            # bright skin too, and nowhere else
        self.out.append(mk.Area(end + 1.6 * np.array([(-r, -r), (r, -r), (r, r), (-r, r)]), self.rgb(ground), .7 * strong, self.name, 'edge'))
        self.line(points, .12, shade, strong, key='line')
        self.out.append(mk.Area(end + np.array([(-r, -r), (r, -r), (r, r), (-r, r)]), self.rgb(shade), strong, self.name, 'end'))
        self.ends(p['at'])

    def ends(self, at):
        """Does the pointer end on something? Where the picture is black round it, it says so."""
        q = self.place
        x, y = (int(v) for v in q.source.to(*at))
        rx, ry, rw, rh = q.rect
        if not (rx <= x < rx + rw and ry <= y < ry + rh and 0 <= x < q.source.wide and 0 <= y < q.source.high):
            self.told.append(f'the pointer of {self.name!r} ends outside its picture')
            return
        r = max(2, round(.35 / q.each[0]))
        near = np.asarray(q.source.a[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1])
        if near.max() <= EMPTY:
            self.told.append(f'the pointer of {self.name!r} ends where the picture is black')

    def bar(self, p):
        q = self.place
        s = scale.of(self.page.S, q.source.master) if q.source.sure else None
        if not s:
            if p.get('length'):
                self.told.append(f'{self.name!r} was asked for {p["length"]:g} mm, and counts pixels: {strange(q.source, self.page.S)}')
        x, y, *_ = p.get('box') or under(q)
        a_pixel, colour = q.a_pixel, p.get('colour', 'ink')
        if s:
            um = p['length'] * 1000 if p.get('length') else scale.round_length(.2 * q.box[2] / a_pixel * s.um)
            long, text, how = um / s.um * a_pixel, scale.label(um), s.how
            if s.also:
                how += f'; {s.also.whose} says {s.also.um:.4g} µm a pixel, not {s.um:.4g}'
        else:
            n = scale.round_length(.2 * q.box[2] / a_pixel)
            long, text = n * a_pixel, f'{n:,.0f} px'
            how = f'pixels of {"the master" if q.source.sure else q.source.what}; nobody has measured how large one is'
        self.line([(x, y), (x + long, y)], .25, colour, key='bar')
        for end in (x, x + long):
            self.line([(end, y - 1), (end, y + 1)], .12, colour, key='bar')
        self.type(text, x, y + 5, 9, 'narrow bold', colour, key='length')
        self.type('\n'.join(faces.folded(how, 7, faces.face('narrow', self.mine), max(long, 62))), x, y + 8.4, 7, 'narrow', 'dim', key='how')

    def sources(self, p, stands):
        x, y, *more = p['box']
        size, colour = p['size'], p['colour']
        words = list(worded({n: q for n, q in stands.items() if not q.get('off') and q.get('kind') in ('words', 'pen')}))
        f, em = faces.face('narrow', self.mine), size * faces.PT
        rows = []
        if any(s == 'seen' for _, _, s, _ in words):
            rows.append((True, 'an agent read these words from the picture; no person has checked them'))
        for kind, before in (('record', ''), ('given', 'given by ')):
            for t, s in ((t, s) for _, t, s, _ in words if str(s).startswith(kind + ':')):
                rows.append((False, f'{textwrap.shorten(t, 32, placeholder=" ...")}: {before}{s.partition(": ")[2]}'))
        still = [t for _, t, s, _ in words if s == 'open']
        if still:
            rows.append((False, f'open: {", ".join(still)}'))
        y += .72 * em
        for ring, text in rows:
            if ring:
                self.ring(x + .17 * em, y - .3 * em, .12 * em, colour, 'ring')
            text = '\n'.join(faces.folded(text, size, f, more[0] - (.5 * em if ring else 0) if more else None))
            self.type(text, x + (.5 * em if ring else 0), y, size, 'narrow', colour, key='sources')
            y += (text.count('\n') + 1) * LINE * em

"""A page laid out: where each picture lies, where its places come to, and every pane turned into marks. No call lives here."""
import math
import pathlib
import textwrap
from typing import NamedTuple

import numpy as np

from . import draw, faces, scale
from . import marks as mk
from . import photograph as ph

AIR = 1.5                                           # mm between a word and its line
OUT = 6.0                                           # mm from a picture to the names that Strehl places beside it
LINE = 1.24                                         # from one line of words to the next, in sizes of the type
SMALLEST = 6                                        # points: smaller type is said, not refused
EMPTY = 5 * 257                                     # codes: no brighter is black
KEPT = 1e8                                          # bytes of drawn pictures that a page keeps for its next drawing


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

def key(S, of):
    """What the pixels of a pane depend on. A live photograph has another key after every change of its settings, master or frame."""
    if of['of'] == 'photograph':
        from .develop import plain
        return plain(S).key + ph.digest(S.state.get('frame'))
    if of['of'] == 'kept':
        note = S.state.get('pictures', {}).get(of['name']) or S.entry.get(of['name'])
        return ph.digest('kept', of['name'], note, S.state.get('frame'))
    return ph.digest(of)


class Source:
    """The pixels behind a pane, and how the master's x, y lie in them."""

    def __init__(self, page, of):
        from .develop import Finished, named, plain
        S = page.S
        self.frame, self.k, self.off = None, 1.0, (0.0, 0.0)
        if of['of'] == 'array':
            self.a = np.load(page.folder / of['file'], mmap_mode='r')
            self.a = self.a if self.a.ndim == 3 else np.repeat(self.a[..., None], 3, 2)
            if of['known']:
                self.k, self.off = 1 / of['step'], of['at']
            self.said = of['said']
        else:
            if of['of'] == 'file':
                path = pathlib.Path(of['path'])
                if not path.is_file():
                    raise FileNotFoundError(f'the page shows {path}, and that file is gone')
                if ph.fingerprint(path) != of['sha']:
                    raise ValueError(f'{path.name} is another picture than the one that was laid on the page. Lay it on anew: c.pane(...)')
                p = Finished(path, S)
            else:
                p = plain(S) if of['of'] == 'photograph' else named(S, of['name'])
            if isinstance(p, Finished):
                self.a, self.frame, self.k = p.array, p.frame, p.scale if p.frame else 1.0
            else:
                file, self.frame = p.finished()
                self.a = ph.opened(file)
            self.said = 'the photograph as it stands now' if of['of'] == 'photograph' else \
                f'{of["name"]!r}, which stays as it was kept' if of['of'] == 'kept' else f'the file {p.path.name}' + (
                    '' if p.frame else ", and nobody knows its frame: its places are its own x, y, and not the master's")
        self.high, self.wide = self.a.shape[:2]
        self._cut = None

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
        """How many mm of the page a pixel of the master takes."""
        return self.each[0] * self.source.k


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
                a, b, r = wide + .2 * em, -.52 * em, .1 * em
                self.ring(at[0] + a * math.cos(t) - b * math.sin(t), at[1] + a * math.sin(t) + b * math.cos(t), r, colour, key)
                box[2] += .3 * em
        if source == 'open':
            g = .35 * em
            x0, y0, x1, y1 = box[0] - g, box[1] - g, box[2] + g, box[3] + .2 * em + g
            self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .12, 'amber', closed=True, key=key)
            box = [x0, y0, x1, y1]
        return box

    def ring(self, x, y, r, colour, key=''):
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        self.line(np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1), .07, colour, closed=True, key=key)

    def picture(self, q, behind, strength, key=''):
        kept = self.page._kept.setdefault('drawn', {})
        w, h = (max(1, round(v * self.k)) for v in q.box[2:])
        id_ = (id(q.source), q.rect, w, h)
        if id_ not in kept:
            while kept and sum(v.nbytes for v in kept.values()) > KEPT:
                kept.pop(next(iter(kept)))
            kept[id_] = draw.shrunk(q.source.a, q.rect, w, h)
        a = kept[id_]
        more = q.rect[2] / w
        if more < .995:
            self.told.append(f'{self.name!r} is drawn {1 / more:.2g} times larger than its pixels: it shows no more than they hold')
        if behind:
            from .look import _curve, _light
            a = np.array(a)
            for m in behind:
                it = Drawer(self.page, self.name, q, self.light, self.k, self.out, self.told)
                for x, y, cover in it.cover(m, w, h):
                    here = a[y:y + cover.shape[0], x:x + cover.shape[1]]
                    lit = _light(here) * np.float32(m['gain'])
                    if m.get('tint'):
                        lit = lit * _light(np.uint16([[np.round(np.array(self.rgb(m['tint'])) * 65535)]]))
                    now = _curve(lit)
                    here[:] = np.round((here / 65535. * (1 - cover[..., None]) + now * cover[..., None]) * 65535)
        self.out.append(mk.Image(q.box, a, None, strength, self.name, key))

    def cover(self, m, w, h):
        """How much of a picture's dots an area or a mask covers: strips (x, y, cover)."""
        q = self.place
        if 'points' in m:
            return draw.filled((self.to(m['points']) - q.box[:2]) * self.k, (w, h))
        return self.over(m, w, h, 255)

    def over(self, m, w, h, most=1):
        """A mask or values, at the dots of the picture that it hangs on, in strips (x, y, value)."""
        import cv2
        q = self.place
        a = np.load(self.page.folder / m['file']).astype(np.float32) / most
        s = q.source
        for top in range(0, h, draw.TILE):
            px, py = np.meshgrid((np.arange(w) + .5) / self.k / q.each[0] + q.rect[0],
                                 (np.arange(top, min(h, top + draw.TILE)) + .5) / self.k / q.each[1] + q.rect[1])
            px, py = px / s.k + s.off[0], py / s.k + s.off[1]
            if s.frame:
                px, py = s.frame.master(px, py)
            mx, my = ((px - m['at'][0]) / m['step'] - .5).astype(np.float32), ((py - m['at'][1]) / m['step'] - .5).astype(np.float32)
            yield 0, top, cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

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
        w, h = (max(1, round(v * self.k)) for v in q.box[2:])
        cover = np.zeros((h, w), np.float32)
        for x, y, c in self.cover(m if 'points' in m else m['mask'], w, h):
            cover[y:y + c.shape[0], x:x + c.shape[1]] = c
        ys, xs = np.flatnonzero(cover.any(1)), np.flatnonzero(cover.any(0))
        if not len(ys):
            self.told.append(f'{self.name!r}, {key}, lies nowhere on its picture')
            return
        y0, x0 = ys[0], xs[0]
        cover = np.array(cover[y0:ys[-1] + 1, x0:xs[-1] + 1])           # only the part that is covered is kept
        h1, w1 = cover.shape
        codes = np.empty((h1, w1, 3), np.uint16)
        codes[:] = np.round(np.float32(self.rgb(m['colour'])) * 65535)
        if 'values' in m:
            v = np.zeros((h1, w1), np.float32)
            for _, y, part in self.over(m['values'], w, h):
                a, b = max(y, y0), min(y + len(part), y0 + h1)
                if a < b:
                    v[a - y0:b - y0] = np.nan_to_num(part[a - y:b - y, x0:x0 + w1])
            inside = np.abs(v[cover > .5])
            most = float(inside.max()) if inside.size and inside.max() > 0 else 1.0
            codes[v < 0] = np.round(np.float32(self.rgb('blue')) * 65535)
            cover *= np.clip(np.abs(v) / most, 0, 1)
            self.told.append(f'{self.name!r}, {key}: full colour is {most:.4g}')
        box = (q.box[0] + x0 / self.k, q.box[1] + y0 / self.k, w1 / self.k, h1 / self.k)
        self.out.append(mk.Image(box, codes, cover, s, self.name, key))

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
        q, s = self.place, self.page.S.scale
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
            how = 'pixels of the master; nobody has measured how large one is'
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
                self.ring(x + .15 * em, y - .3 * em, .1 * em, colour, 'ring')
            text = '\n'.join(faces.folded(text, size, f, more[0] - (.5 * em if ring else 0) if more else None))
            self.type(text, x + (.5 * em if ring else 0), y, size, 'narrow', colour, key='sources')
            y += (text.count('\n') + 1) * LINE * em

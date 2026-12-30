"""A page as a file with layers: written from its panes, read back by their names, and held against a page."""
import functools
import hashlib
import json
import pathlib
import re
import tempfile
from xml.sax.saxutils import escape, unescape

import numpy as np

from . import apart, draw, laid, psd, steps
from . import marks as mk
from .help import call

FORM = 1
PICTURES = 'Its layers are pictures: words, lines and places can no longer be changed as such.'
STEPS = 'To hide or take out the layer of a step does not undo that step in the photograph.'
SPACE = 'urn:strehl:layers'


@call
def panes(file):
    """Opens a file with layers, .psd or .psb: what each shows, where it lies, what was changed.

    When: Somebody had the layered file in another program, and I want to know what is in it now, and what they did to it.
    Changes: nothing, and it never asks.
    Group: Beside the calls
    Asked as: layered file, psd, psb, layers of a file, read the layers, open a layered file, what is in this file, came back from an editor,
        what did they change, name of each layer, groups
    Arguments:
        file (a path): written by c.write('x.psd') of compose, or by another program.
    Example:
        import tempfile
        S = stack('made')
        with compose(S, 'plate', page=(120, 110)) as c:
            c.pane('beetle', S, box=(30, 6, 60, 90))
            c.pane('mirror', 'violet mirror', on='beetle', at=(380, 420), source='seen')
        file = c.write(tempfile.mkdtemp() + '/plate.psd')
        p = panes(file)
        p['mirror'].box                                  # left, top, width, height in mm
        p['mirror'].dots                                 # [y, x, red green blue cover], codes
        p.against(c)                                     # what differs from the page, layer by layer, and whose change it was
    Gives:
        - a list of layers, the lowest first. Each has .name, .group (the folder it lies in, or None), .box (left, top, width and
          height, in mm), .place (the same four in dots), .dots ([y, x, red green blue cover], codes: down first, then across),
          .hidden, .opacity, .odd (what else changes how it looks, and this reader does not draw: effects, a mask), and from the
          file's table .what (what it is, in words), .source (where its words come from) and .note. p['a name'] is one of them;
          p.flat() is the flat picture inside; p.lost says whether the table is gone; p.against(c) lists what differs from a page,
          and needs that page.
        - The sources, a list for each layer. 'seen': an agent read the word off the picture, and no person has checked it; on the page
          a small ring follows the word. 'open': nobody has said yet, so the word is a question; on the page it is amber, in a frame.
          'record: which' names the paper that says it, 'given: by whom' the person. Empty: the file says no source, as for a title, a
          size bar, a picture, the list of sources and the colour of the page.
        - A name is only typed. So a layer's row in the table is found by its dots: two names that were changed over are told, and each
          layer keeps its own source. Where the dots say nothing, .note says so. Somebody without this call holds the row's "text" and
          "sha" against what the layer shows.
        - For somebody with the file and another program that reads the format. The table lies in the file's XMP (image resource 1060),
          in the element strehl:layers of the namespace urn:strehl:layers, as JSON with the signs escaped as XML asks. Its "layers" has
          a row for each layer, the lowest first. "name" is the layer's name, letter by letter; "what" and "kind" what it is; "source"
          where its words come from; "text" the words that it shows; "group" its folder; "note" what else to know; "place" left, top,
          width and height in dots of all that covers anything, "box" the same in mm. "sha" is the SHA-256 of the text 'height width
          bytes', as '34 475 2' (bytes of one value, 1 at 8 bits), and then of the dots in that place, row by row, red green blue cover, the low byte
          first, all four 0 where nothing is covered. It changes when one dot does.
        - The rest of the table: "said", sentences on the whole file; "bits" of a value; "dots a mm"; "size" of the drawing and
          "page", the page itself, in mm; "flat", the number of the flat picture, made as "sha" is but of red green blue; "view",
          how far it is pulled apart, turned and tilted; "sheets", which panes lie on which sheet, and by which six numbers ("way")
          a place of the page goes to one of the drawing; "form", the number of this way of writing.
        - A step is one change that somebody made to the photograph, kept in its history; a page made with S.steps() has a layer for
          each. To hide or take out a layer changes the pile and not the flat picture in the file, and never the photograph: a step
          stays done. The marks of the photograph are what was done to its light, as 'drawn' or 'mixed'; none means that nobody said
          any.
        - The layers laid over each other in codes, the lowest first, give the flat picture that follows them in the file, to 1 code of
          65,535 for each layer that covers a dot in part, and to 2 of 255 at 8 bits. Words are pictures of words: they can be moved,
          not typed anew.
    Costs: a second. The dots of a layer are read when they are asked for; a source, or p on the screen, reads each layer once.
        .against draws the page once.
    Cannot: read colours other than red, green and blue of 8 or 16 bits. It draws no mask, no effect, no filling and no way of
        blending: .odd names them, and .against tells them. What it does not know in a layer it names by its four letters. .against
        sees neither another profile of colours nor another number of dots an inch, nor what a program keeps outside the layers. A
        layer that was renamed and moved as well is told as one that is gone and one that is new.
        An editor: UNTRIED. Nobody has opened such a file in a program with layers yet, so nobody knows which of them show the table
        or keep it when they save. psd-tools 1.29.0 has read the names, the table and the layers of 16 bits, Pillow the layers of
        8 bits, Pillow and ffmpeg the flat pictures; a .psb was read by nothing but this bench.
    Not yet:
        lay it back: take what somebody changed in the file into the page. Change the page, by its code or c.hand.
    Near: compose, look, develop
    """
    path = pathlib.Path(file)
    if not path.is_file():
        raise FileNotFoundError(f'{path}: no such file')
    try:
        return Panes(path, psd.read(path))
    except ValueError as why:
        raise ValueError(f'{path.name} cannot be read: {why}') from None


class Pane:
    """One layer of a file: see help(panes)."""

    def __init__(self, layer, k, of, i):
        self._layer, self._of, self._i, self.name = layer, of, i, layer.name
        self.group = '/'.join(layer.group) or None
        self.place = layer.x, layer.y, layer.w, layer.h
        self.box = tuple(v / k for v in self.place) if k else None
        self.hidden, self.opacity, self.odd = layer.hidden, layer.opacity, layer.odd

    @property
    def row(self):
        """Its row in the file's table, found by its dots and not by its name alone; {} where nobody can say which it is."""
        return self._of._rows[self._i][0]

    @property
    def source(self):
        return self.row.get('source', [])

    @property
    def what(self):
        return self.row.get('what', '')

    @property
    def note(self):
        return '; '.join(w for w in (self._of._rows[self._i][1], self.row.get('note', '')) if w)

    @property
    def dots(self):
        return self._layer.dots()

    def __repr__(self):
        at = '%.4g, %.4g mm, %.4g x %.4g' % self.box if self.box and self.place[2] else 'empty' if not self.place[2] else '%d, %d dots, %d x %d' % self.place
        more = [f'in {self.group!r}'] if self.group else []
        more += [self.what] if self.what else []
        more += ['hidden'] if self.hidden else []
        more += [f'{100 * self.opacity:.0f} in 100 of it shows'] if self.opacity < 1 else []
        more += [self.note] if self.note else []
        return f'{self.name!r} at {at}' + ''.join(f'; {m}' for m in [*more, *self.odd])


class Panes(list):
    """The layers of a file, the lowest first: see help(panes)."""

    def __init__(self, path, file):
        self.path, self._file, self.bits, self.dots = path, file, file.bits, file.dots
        self.table = _table(file.xmp)
        self.lost = self.table is None
        self.wide, self.high = file.width, file.height
        self.size = tuple(v / file.dots for v in (file.width, file.height)) if file.dots else None
        super().__init__(Pane(layer, file.dots, self, i) for i, layer in enumerate(file.layers))

    @functools.cached_property
    def _are(self):
        """What each layer's dots are by number, and where they lie: read once, one layer after the other."""
        return [_known(q.place[0], q.place[1], q.dots) for q in self]

    @functools.cached_property
    def _rows(self):
        """For each layer its row of the table, and what there is to say of that. A name is typed by anybody: two that were changed over in
        an editor must not give each layer the other's source. So the dots say whose row it is, and the name only where they say nothing."""
        table = (self.table or {}).get('layers', [])
        out, left = [({}, '')] * len(self), list(table)
        if not table:
            return out
        open_ = list(range(len(self)))
        is_it = (lambda q, sha, place, r: r['sha'] == sha and r['place'] == place and r['name'] == q.name,
                 lambda q, sha, place, r: sha and r['sha'] == sha and r['place'] == place,
                 lambda q, sha, place, r: r['sha'] == sha and r['name'] == q.name)
        for test in is_it:
            for i in list(open_):
                r = next((r for r in left if test(self[i], *self._are[i], r)), None)
                if r is not None:
                    out[i] = r, '' if r['name'] == self[i].name else f'was called {r["name"]!r}'
                    left = [x for x in left if x is not r]
                    open_.remove(i)
        for i in open_:
            q, (sha, place) = self[i], self._are[i]
            mine = next((r for r in left if r['name'] == q.name), None)
            other = [r['name'] for r in left if r is not mine and sha
                     and (r['sha'] == sha or r['place'] == place and (mine is None or mine['place'] != place))]
            if other:
                out[i] = {}, f'nobody can say what it is or where its words come from: its dots or its place are those of {other[0]!r} in the table'
            elif mine is not None:
                out[i] = mine, 'it has other dots than the table knows, so what is said of it is said by its name alone'
        return out

    def __getitem__(self, what):
        if not isinstance(what, str):
            return super().__getitem__(what)
        hits = [p for p in self if p.name == what]
        if len(hits) != 1:
            raise LookupError(f'{len(hits) or "no"} layer{"s are" if len(hits) > 1 else " is"} called {what!r}. There are: {", ".join(repr(p.name) for p in self)}')
        return hits[0]

    def flat(self):
        """The flat picture of the whole file, [y, x, red green blue], codes."""
        return self._file.flat()

    def against(self, c):
        """What differs between this file and a page of compose, a line for each: which layer, what was done to it, and whether the file was
        changed or the page. The page is drawn as it stands now, in the view and with the dots of the file."""
        return Differs(_differs(self, c))

    def __repr__(self):
        size = '%.4g x %.4g mm, ' % self.size if self.size else ''
        said = [f'{self.path.name}: {size}{self.wide} x {self.high} dots of {self.bits} bits, {len(self)} layer{"s" if len(self) != 1 else ""}, the lowest first.']
        said += [f'  {p!r}' for p in self]
        if self.lost:
            said.append('  It has no table of the bench: another program wrote it, or saved it without. Names, places and dots are what is known.')
        else:
            said += [f'  {line}' for line in self.table.get('said', [])]
        return '\n'.join(said)


class Differs(list):
    """What p.against(c) found, a sentence each. Empty: nothing differs."""

    def __repr__(self):
        return '\n'.join(self) if self else 'Nothing differs of what this reader knows: names, folders, order, places and dots, what is hidden or shows in part, ' \
            'effects, masks and ways of blending, and the flat picture.'


# ---- written -----------------------------------------------------------------------------------------------

def _eight(a):
    return ((a.astype(np.uint32) + 128) // 257).astype(np.uint8)


def _layers(page, drawing, k, bits):
    """The layers of a page, the lowest first: (a part, a function that gives its left and top dot and its dots)."""
    mine, W, H = page._setting('faces', None), *(round(v * k) for v in drawing.size)
    ground = np.uint16(np.round(np.float32(mk.rgb(page._setting('colour', 'black'))) * 65535))
    kind = (lambda a: a) if bits == 16 else _eight

    def whole():
        a = np.full((H, W, 4), 65535, np.uint16)
        a[..., :3] = ground
        return 0, 0, kind(a)

    def of(part):
        def dots():
            x, y, a = draw.layer(part.marks, drawing.size, k, mine)
            return x, y, kind(a)
        return dots
    yield apart.Part(apart.GROUND, None, []), whole
    for part in drawing.parts:
        yield part, of(part)


def _known(x, y, a):
    """A layer's dots by a number that says nothing of where they lie, of how the layer is cut, or of colours that nobody sees; and where they begin."""
    there = a[..., 3] > 0
    rows, columns = np.flatnonzero(there.any(1)), np.flatnonzero(there.any(0))
    if not len(rows):
        return '', None
    y0, y1, x0, x1 = int(rows[0]), int(rows[-1]) + 1, int(columns[0]), int(columns[-1]) + 1
    sha = hashlib.sha256(f'{y1 - y0} {x1 - x0} {a.dtype.itemsize}'.encode())
    for top in range(y0, y1, 256):
        part = a[top:min(top + 256, y1), x0:x1].copy()
        part[~there[top:min(top + 256, y1), x0:x1]] = 0
        sha.update(part.tobytes())
    return sha.hexdigest(), [x + x0, y + y0, x1 - x0, y1 - y0]


def _number(a):
    """The flat picture's dots by a number."""
    sha = hashlib.sha256(f'{a.shape[0]} {a.shape[1]} {a.dtype.itemsize}'.encode())
    for top in range(0, len(a), 256):
        sha.update(np.ascontiguousarray(a[top:top + 256]).tobytes())
    return sha.hexdigest()


def write(part, page, drawing, k, bits, big):
    """The file, and what there is to say of it: its size in words, and lines."""
    from . import vector
    W, H = (round(v * k) for v in drawing.size)
    if max(W, H) > psd.LIMIT and not big:
        raise ValueError(f'the page has {W} x {H} dots, and a .psd ends at {psd.LIMIT:,} a side. Name it .psb, or take fewer dots, dpi=')
    stands = page._stand(page._read())
    rows, layers, folder = [], [], None

    def noted(one, dots):
        def made():
            x, y, a = dots()
            sha, place = _known(x, y, a)
            rows.append(_row(one, stands, sha, place, k))
            return x, y, a
        return made
    for one, dots in _layers(page, drawing, k, bits):
        if one.group != folder:
            layers += [psd.Layer(folder, None, psd.OPEN)] if folder else []
            layers += [psd.Layer('</Layer group>', None, psd.END)] if one.group else []
            folder = one.group
        layers.append(psd.Layer(one.name, noted(one, dots)))
    layers += [psd.Layer(folder, None, psd.OPEN)] if folder else []
    said = _said(page, stands)
    view = page._view()
    flat = page._dots(drawing, k)
    flat = flat if bits == 16 else _eight(flat)

    def xmp():
        table = {'form': FORM, 'bits': bits, 'dots a mm': k, 'view': {'apart': view[0], 'turn': view[1], 'tilt': view[2]},
                 'size': list(drawing.size), 'page': list(page.size), 'flat': _number(flat), 'said': said, 'layers': rows,
                 'sheets': [{'name': n, 'panes': some, 'way': list(drawing.ways[n]) if drawing.ways else [1, 0, 0, 0, 1, 0]} for n, some in drawing.sheets]}
        return (f'<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
                f'<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:strehl="{SPACE}">'
                f'<dc:title><rdf:Alt><rdf:li xml:lang="x-default">{escape(_no_path(page.name))}</rdf:li></rdf:Alt></dc:title>'
                f'<dc:description><rdf:Alt><rdf:li xml:lang="x-default">{escape(" ".join(said))}</rdf:li></rdf:Alt></dc:description>'
                f'<strehl:layers>{escape(json.dumps(table))}</strehl:layers></rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>').encode()
    with tempfile.NamedTemporaryFile(prefix='layers-', suffix='.part', dir=part.parent) as spare:
        psd.write(part, flat, layers, dots=k, icc=vector._srgb(), xmp=xmp, spare=spare, big=big)
    about = [f'  {r["name"]!r}: {r["what"]}' + (f'. {r["note"]}' if r['note'] else '') for r in rows if r['name'] not in apart.OWN]
    off = [n for n, p in stands.items() if p.get('off')]
    about += [f'  not in the file, for it is off: {", ".join(map(repr, off))}'] if off else []
    about += [f'  {line}' for line in said]
    telling = [r['name'] for r in rows if _no_path(r['name']) != r['name'] or 'a file of this PC' in ' '.join(r['text'])]
    if telling:
        about.append(f'  Look: the name or the words of {", ".join(map(repr, telling))} tell where something lies on this PC, and the layer shows them so.')
    about.append('  Read the names and the words before you send it: they are in the file as they were typed.')
    return f'{W} x {H} dots of {bits} bits, {len(rows)} layers', about


def _row(one, stands, sha, place, k):
    """What the table says of a layer."""
    p = stands.get(one.name)
    row = {'name': one.name, 'group': one.group, 'what': '', 'kind': 'page', 'source': [], 'text': [], 'note': '', 'sha': sha, 'place': place,
           'box': place and [v / k for v in place]}
    drawn = [m.text for sheet in one.marks for m in (sheet.marks if isinstance(sheet, mk.Sheet) else [sheet]) if isinstance(m, mk.Words)]
    if p is None:
        return row | {'what': {apart.GROUND: 'the colour of the page', apart.FRAMES: 'the edges of the sheets',
                               apart.TIES: 'what belongs together, and the name of each sheet'}[one.name], 'text': [_no_path(w) for w in drawn]}
    words = [t for _, t, _, _ in laid.worded({'': p})] or drawn         # as typed; or, of a size bar and the list of sources, as drawn
    note = []
    if steps.is_step(p):
        note += [f'its light is {", ".join(p["of"]["marks"])}'] if p['of'].get('marks') else []
        note += ['to take this layer out does not undo the step'] if p['of']['ns'] else []
    # A light under a pane is no layer: it lies in the dots of the picture that it lights, and is told there.
    light = [n for n, q in stands.items() if q['kind'] == 'pen' and q.get('on') == one.name and not q.get('off') and not steps.is_step(p)
             and any(m['mark'] == 'behind' and not m.get('off') for m in q['marks'].values())]
    note += [f'the light that {n!r} changes is baked into this layer, and moves with it' for n in light]
    return row | {'what': _no_path(apart.what(p)), 'kind': p['kind'], 'source': [_no_path(w) for w in apart.sources(p)], 'text': [_no_path(w) for w in words],
                  'note': _no_path('; '.join(note))}


def _said(page, stands):
    """What the file says of itself as a whole."""
    from .history import marks_of
    said = [PICTURES] + ([STEPS] if any(steps.is_step(p) for p in stands.values()) else [])
    if any(p['kind'] == 'picture' and p['of']['of'] in ('photograph', 'step') and not p.get('off') for p in stands.values()):
        marks = marks_of(page.S)
        said.append(f'Marks of the photograph: {", ".join(marks) or "none"}.')
        said += [f'Owed: {w}.' for w in marks.owed]
        said += [f'Nobody says {w}.' for w in marks.unknown]
    return [_no_path(line) for line in said]


_BEGINS = r"""(?<![^\s'"(\[=:,;])"""                 # where a word begins
_PATH = re.compile(
    rf"""(?:file:/+(?:[A-Za-z]:)?|(?<![A-Za-z])[A-Za-z]:(?=[\\/])|\\\\(?=[^\s\\])|{_BEGINS}(?:~|%\w+%|\$\w+)(?=[\\/])|{_BEGINS}(?=/[^\s/]+/)|{_BEGINS}(?=[^\s\\/'",;:=]+\\\S))"""
    # Then its folders, whose names may have spaces and commas, and its last part: to the last dot with an ending, or as far as the words go.
    r"""[\\/]*(?:[^\\/:*?"<>|\r\n]+[\\/]+)*(?:[^\\/:*?"<>|\r\n,;']*\.\w{1,8}(?!\w)|[^\\/:*?"<>|\r\n,;']*)""")


def _no_path(line):
    """A file goes to others: what tells where something lies on this PC does not go along. Rather a word too many is left out than a folder's
    name left in."""
    return _PATH.sub('a file of this PC', line)


# ---- held against a page -----------------------------------------------------------------------------------

def _table(xmp):
    """The bench's own table in a file, or None."""
    m = re.search(r'<strehl:layers>(.*?)</strehl:layers>', xmp.decode('utf-8', 'replace'), re.S)
    try:
        table = json.loads(unescape(m[1])) if m else None
        return table if isinstance(table, dict) and table.get('form') == FORM and all(
            w in r for r in table['layers'] for w in ('name', 'group', 'sha', 'place')) else None
    except (ValueError, KeyError, TypeError):
        return None


def _differs(p, c):
    k = p.dots or c.dpi / 25.4
    table = p.table
    if table:
        k = table['dots a mm']
    was = tuple(table['view'][w] for w in ('apart', 'turn', 'tilt')) if table else c._view()
    out = []
    if table and list(np.ravel(was)) != list(np.ravel(c._view())):
        out.append('the page is looked at in another way since: it is held against the file in the view that the file has')
    drawing, _ = c._drawn(k, was)
    if (round(drawing.size[0] * k), round(drawing.size[1] * k)) != (p.wide, p.high):
        out.append(f'the page is {drawing.size[0]:.4g} x {drawing.size[1]:.4g} mm now, and the file has {p.wide / k:.4g} x {p.high / k:.4g}')
    mine = []
    for one, dots in _layers(c, drawing, k, p.bits):
        sha, place = _known(*dots())
        mine.append({'name': one.name, 'group': one.group, 'sha': sha, 'place': place})
    theirs = []
    for q, (sha, place) in zip(p, p._are):
        theirs.append({'name': q.name, 'group': q.group, 'sha': sha, 'place': place, 'pane': q})
    try:
        flat = _number(p.flat())
    except ValueError as why:
        flat, unread = None, str(why)
    if not table:
        # Whose change it was nobody can tell then: the file is held against the page as it stands.
        here = c._dots(drawing, k)
        out += _between(mine, theirs, 'Against the page, ')
        then = _number(here if p.bits == 16 else _eight(here))
    else:
        out += _between(table['layers'], theirs, 'In the file, ') + _between(table['layers'], mine, 'The page has changed since: ')
        then = table.get('flat')
    if flat is None:
        out.append(f'nobody can say whether the flat picture was changed: {unread}')
    elif then is None:
        out.append('nobody can say whether the flat picture was changed: the table does not tell what it was')
    elif flat != then:
        out.append(f'{"In the file" if table else "Against the page"}, the flat picture has other dots')
    return out


def _between(old, new, begin):
    """What was done to the layers `old` to make them `new`, a sentence each. Layers of one name are taken in their order."""
    said, left, there, pairs = [], list(old), list(new), []
    same = lambda a, b, *what: all(a[w] == b[w] for w in what)
    # The dots and the place first, then the dots, then the name: two names that were changed over are two new names, not two painted layers.
    for is_it in (lambda a, b: same(a, b, 'name', 'sha', 'place'), lambda a, b: a['sha'] and same(a, b, 'sha', 'place', 'group'),
                  lambda a, b: same(a, b, 'name', 'sha'), lambda a, b: same(a, b, 'name')):
        for a in list(left):
            b = next((b for b in there if is_it(a, b)), None)
            if b is not None:
                left, there = [x for x in left if x is not a], [x for x in there if x is not b]
                pairs.append((a, b))
    pairs.sort(key=lambda pair: next(i for i, a in enumerate(old) if a is pair[0]))
    said += [f'{a["name"]!r} is called {b["name"]!r}' for a, b in pairs if a['name'] != b['name']]
    said += [f'{a["name"]!r} is not there' for a in left]
    said += [f'{b["name"]!r} is new' for b in there]
    for a, b in pairs:
        name = b['name']
        if a['sha'] != b['sha']:
            said.append(f'{name!r} has other dots' if a['sha'] and b['sha'] else f'{name!r} is empty' if a['sha'] else f'{name!r} was empty, and is not')
        elif a['place'] != b['place']:
            x, y = b['place'][0] - a['place'][0], b['place'][1] - a['place'][1]
            way = [f'{abs(v)} dot{"s" if abs(v) > 1 else ""} {word[v < 0]}' for v, word in ((x, ('to the right', 'to the left')), (y, ('down', 'up'))) if v]
            said.append(f'{name!r} lies {" and ".join(way) or "there, cut otherwise,"} from where it lay')
        if a['group'] != b['group']:
            said.append(f'{name!r} lies in {b["group"]!r}, not in {a["group"]!r}' if b['group'] and a['group'] else
                        f'{name!r} lies in {b["group"]!r}' if b['group'] else f'{name!r} lies no more in {a["group"]!r}')
        q = b.get('pane')
        if q is not None:
            said += [f'{name!r} is hidden'] if q.hidden else []
            said += [f'{name!r} shows only {100 * q.opacity:.0f} in 100'] if q.opacity < 1 else []
            said += [f'{name!r}: {odd}' for odd in q.odd]
    order = [id(b) for b in new if any(b is y for _, y in pairs)]
    if [id(b) for a in old for x, b in pairs if x is a] != order:
        said.append('the layers lie in another order')
    return [f'{begin}{line}' for line in said]

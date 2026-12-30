"""A page in millimetres: pictures, words that say where they come from, and whatever a pen draws.

A page is one file, page.json. Each pane has two parts in it. `code` is what the code said last; `hand` holds only what a hand
changed, field by field, with who did it and what the code said then. What is drawn is `code` with `hand` laid over it. The
code's next run writes `code` and nothing else, so both stand.
"""
import contextlib
import os
import pathlib
import re
import textwrap
import time

import numpy as np

from . import apart, byhand, closed, draw, faces, laid, scale, steps, vector
from . import marks as mk
from . import photograph as ph
from .help import call

DPI = 300
FORM = 1
WAIT = 20                                           # seconds for another program to let go of a page
FAR = 4                                             # a picture's box may be so many times as large as its page
A_DOT = 40                                          # bytes of memory for each dot of a page, with all that is laid on it
KINDS, LAYERED = ('.png', '.svg', '.pdf'), ('.psd', '.psb')
PICTURES = ('.tif', '.tiff', '.png', '.jpg', '.jpeg')
FIELDS = {                                          # what a hand may change, on each kind of pane and of mark
    'words': ('at', 'box', 'text', 'size', 'source', 'colour', 'face', 'align', 'turn', 'z', 'strength'),
    'picture': ('at', 'box', 'size', 'z', 'strength'), 'pen': ('z', 'strength'), 'bar': ('box', 'length', 'colour', 'z'),
    'sources': ('box', 'size', 'colour', 'z')}
MARKS = {'line': ('points', 'width', 'colour', 'strength'), 'area': ('points', 'colour', 'strength'),
         'words': ('at', 'text', 'size', 'colour', 'face', 'align', 'turn', 'source'), 'picture': ('at', 'box', 'size'),
         'behind': ('points', 'gain', 'tint')}
CHECKED = {
    'at': lambda v: mk.points([v])[0], 'box': mk.box, 'text': str, 'size': lambda v: mk.number(v, 'size', 1), 'source': mk.source,
    'colour': mk.colour, 'tint': mk.colour, 'face': lambda v: mk.one_of(v, 'face', tuple(faces.FACES)),
    'align': lambda v: mk.one_of(v, 'align', ('left', 'middle', 'right')), 'turn': lambda v: mk.number(v, 'turn', -3600, 3600),
    'z': lambda v: mk.number(v, 'z', -1e6, 1e6),
    'strength': lambda v: mk.number(v, 'strength', 0, 1), 'points': lambda v: mk.points(v, 2), 'gain': lambda v: mk.number(v, 'gain', 0),
    'width': lambda v: mk.number(v, 'width', .01, 50), 'length': lambda v: mk.number(v, 'length', 1e-6)}


@call
def compose(S, name, steps=None, *, page=None, colour=None, faces=None, dpi=None):
    """Lays pictures, words with their sources, lines and drawings on a page in millimetres.

    When: I want a plate: the beetle with the names of its parts, a size bar, two details, and room for my own words. Or I
        want to show how a picture was made, or the panes of a page pulled apart; or a file with layers.
    Changes: nothing of the photograph. It keeps the page as a file, photographs/<name>/pages/<page>/page.json in
        BENCH_STORE; delete that folder, and the page is gone. What your hand moved, retyped or took away stays so when
        the code runs again, and c.undo(by=...) takes back one hand's last change. .write, .by_hand and develop(c, out=)
        write a new file, whole or not at all: never over an old one, beside a master, into a capture, or into what
        Strehl's desktop keeps. A program that is ended by force leaves a file ....part beside the place. It never asks.
    Group: Change the picture
    Asked as: plate, label, labels, name the parts, legend, scale bar, size, how big, how large, millimetres, pointer, arrow,
        arrows, text, title, caption, write on it, draw, outline, poster, book, page, layout, print, inset, detail beside it,
        annotate, names of the body parts, ring round it, exploded, pulled apart, separation, layers apart, psd, photoshop
    Arguments:
        S (a photograph): from stack(...).
        name (a word): the page's. The same name again opens the same page.
        steps (S.steps()): lays every step of the photograph as a sheet, one over the other. Flat it is the photograph,
            pixel for pixel, and the page is as large as that at one dot a pixel. It needs a history that is kept.
        page (width, height in mm): how large it is. Without it what the page has, or 210 x 297.
        colour (a colour): of the page itself. 'black' if nobody named one.
        faces (a dict): your own type files, {'serif': 'a.ttf'}, for serif, italic, narrow and narrow bold. A file of many
            weights goes with its axes, ('a.ttf', {'wght': 400}). Without it the faces of this PC.
        dpi (dots an inch): how fine its pictures are drawn. 300 without it.
    Example:
        import tempfile
        S = stack('made')
        with compose(S, 'plate', page=(120, 110)) as c:                      # what this block names is the whole page
            c.pane('beetle', S, box=(30, 6, 60, 90))                         # left, top, width, height
            c.pane('mirror', 'mirror', on='beetle', at=(380, 420), source='seen')      # words on a place: a pointer
            c.pane('species', 'species?', on='beetle', at=(300, 640), source='open')   # an empty frame, until somebody says
            c.pane('ring', lambda g: g.line([(320, 290), (440, 290), (440, 550), (320, 550)], closed=True), on='beetle')
            c.bar(on='beetle', box=(30, 100))                                # as long as S.scale says, or it counts pixels
        c.hand('mirror', text='violet mirror', by='its person')              # and this stands when the block runs again
        file = c.write(tempfile.mkdtemp() + '/plate.png')
        c.picture()
        c.apart, c.turn, c.tilt = 1, 52, 8                                   # every pane a sheet, seen from the side
        c.write(file.parent / 'apart.png')
        c.apart = c.turn = c.tilt = 0                                        # pressed flat: the plate again
        c.write(file.parent / 'plate.psd')                                   # one layer for each pane, under its name
    Gives: a composition: .pane(name, what, ...), .hand(name, by=...), .bar(...), .sources(...), .write(file), .by_hand(file),
        .read(text), .undo(by=...), .said, .at(pane, x, y), .where(mm, mm). help(c) says what each is. c alone
        prints what is on it, what a hand changed, and what to look at: a pointer that ends where the picture
        is black, words on words, type under 6 points.
        look(c) shows the page, and develop(c, out=) writes it as .write does.
        .by_hand writes one .html: its person drags, retypes and takes away with a mouse or a finger, and .read
        lays in the lines that they copy there.
        A place on a pane that hangs on the photograph is the master's x, y. A word's source is 'seen' (you read it
        off the picture: a small ring), 'record: which', 'given: by whom', 'open' (an amber frame), or none, for a title.
        c.apart = 1 pulls it apart: each pane is a sheet, one page's width from the one under it, true to size, with a thread
        from every pointer to its place. c.apart = (dx, dy) goes that way in mm. c.turn and c.tilt, in degrees, look at the
        pile from the side; then a length is shortened with its sheet, and the call says by how much. All at 0 is flat.
        group='a word' makes several panes one sheet and one folder, and c.pane('a word', None) takes them all away.
        c.pane('a step', None) shows the photograph without that step and leaves the photograph alone; c.take_over() then
        takes it back there too. It is as undo gives it: a layer keeps the dots that it was given, so where one was made
        over that step the picture can differ from one on which the step was never done. .write('x.psd'), or .psb for a
        large one, is a file with layers, 16 bits or bits=8.
    Which picture a pane of S shows: the photograph with every step that S.history() lists as on, within what its person
        allows. develop(S) reads the settings file instead, where a slider that was moved through the history stands only
        once Strehl's desktop was opened on it. The page `steps` says how to write the picture that you see here.
    Costs: a full develop for a photograph that nobody developed yet; then seconds, and at most 40 bytes of
        memory for each dot of the page, beside the picture files themselves. A page that needs more than half of the free memory
        is refused. The file of a page is small; an array
        laid on it is kept as a copy beside it.
    Cannot: draw what the camera saw: a pane lies over the photograph and changes no pixel of it. A name in fine type is
        believed: give each its source. A bar holds for the photograph and for what was made of it here. Of a
        file that develop did not write, of an array that is not the master itself, or of a picture that code of
        yours made, nobody can say how many pixels of which master it shows: there a bar counts pixels, and
        gives no millimetres. For a file of the photograph alone take develop. A whole plate with the names of the
        parts at its sides is made already: studies('labelled-plate').
        A layer is named by the label drawn on the page; give a label of your own if the folder's name should not go out: a render
        is called by its folder. s = S.steps(merges=[...]); s.sheets[0].name = 'the old switch'; compose(S, 'a page', s).
        In a file with layers all is pictures: no word can be retyped there, a light under a pane is baked into the picture
        that it lights, and to take out the layer of a step does not undo it. An editor: UNTRIED. psd-tools 1.29.0
        has read all of it, dot for dot, at 8 and 16 bits and as .psb; Pillow and ffmpeg the flat picture.
    Not yet:
        a pile that turns under a finger: c.turn and c.tilt are stills. Write one .png for each view.
    Near: panes, develop, field, offer, studies
    """
    if not isinstance(S, ph.Stack):
        raise TypeError(f'compose takes a photograph, from stack(...), not {type(S).__name__}. A finished file lies on a page as a pane: '
                        "c.pane('beetle', 'its path', box=...)")
    c = Composition(S, name)
    c._begin(page, colour, faces, dpi, steps)
    return c


class Composition:
    """A page. `S`, the photograph; `name`; `folder`, where it is kept; `size`, its width and height in mm; `dpi`."""

    _called = 'composition'

    def __init__(self, S, name):
        self.S, self.name = S, str(name)
        plain = re.sub(r'[^\w-]+', '-', self.name).strip('-').lower()
        own = plain == self.name and plain and not ph._DEVICES.fullmatch(plain)
        self.folder = S.folder / 'pages' / (plain if own else f'{plain}-{ph.digest(self.name)[:6]}'.lstrip('-'))
        self.file = self.folder / 'page.json'
        self._run, self._kept, self._told, self._first = None, {}, None, []

    # ---- the file ----

    @contextlib.contextmanager
    def _open(self):
        """The page's file, to be changed. One program at a time; what is read is what stands on disk now. A change after which a pane
        could not be drawn is refused, and nothing of it is written."""
        with _alone(self.folder):
            d = self._read()
            before, off = self._wrong(d), steps.switched_off(self._stand(d))
            yield d
            for name, why in self._wrong(d).items():
                if name not in before:
                    raise ValueError(f'{name!r}: {why}. Nothing was changed')
            if why := steps.refused(self.S, self._stand(d), off):   # a page takes no step back that the photograph would not let go of
                from .history import Refused
                raise Refused(f'{why[1]}. On the page {why[0]!r} was not switched off, and nothing was changed')
            ph.write(self.file, d)
        self._told = None

    def _read(self):
        try:
            d = ph.read(self.file)
        except ValueError as e:
            raise ValueError(f'{self.file} cannot be read: {e}. It is left as it is. Mend it, or put it elsewhere and run the code again') from None
        if d is None:
            return {'form': FORM, 'what': 'a page of the Strehl bench', 'name': self.name, 'photograph': self.S.name,
                    'code': {'named': []}, 'hand': {}, 'panes': {}}
        if d.get('form') != FORM:
            raise ValueError(f'{self.file} is of form {d.get("form")}, and this bench reads form {FORM}. It is left as it is.')
        return d

    def _wrong(self, d):
        """The panes that cannot be drawn as they stand, and why."""
        return {n: why for n, p in self._stand(d).items() if (why := _amiss(p))}

    def _begin(self, page, colour, faces_, dpi, its=None):
        if its is not None and not isinstance(its, steps.Steps):
            raise TypeError(f'after the name come the steps of the photograph, S.steps(), not {type(its).__name__}. Everything else is laid by '
                            'c.pane(...)')
        if 'frame' not in self.S.state:
            # The first picture that is made would take the cut from its person's settings, and the page would have its size by then.
            from .develop import persons
            persons(self.S)
        if its is not None and page is None and not self._setting('page', None):
            # A dot of the page for each pixel, as an export has them.
            W, H = self.S.frame.size if self.S.frame else self.S.size
            k = (dpi or self.dpi) / 25.4
            page = W / k, H / k
        if page is not None:
            page = [mk.number(v, 'page', 1, 5000) for v in page]
            if len(page) != 2:
                raise ValueError('page= is width and height in mm')
        for word in faces_ or {}:
            faces.find(word, faces_)
        with self._open() as d:
            code = d['code']
            for key, v in (('page', page), ('colour', colour and mk.colour(colour)), ('dpi', dpi and mk.number(dpi, 'dpi', 20, 2400)),
                           ('faces', faces_ and {k: [str(pathlib.Path(v).resolve()), None] if isinstance(v, (str, pathlib.Path)) else
                                                 [str(pathlib.Path(v[0]).resolve()), dict(v[1])] for k, v in faces_.items()})):
                if v is not None:
                    code[key] = v
        if its is not None:
            for sheet in its.sheets:
                self.pane(sheet.name, sheet)
            self._first = [sheet.name for sheet in its.sheets]
            with self._open() as d:                 # a sheet of an earlier run, of a step that is no more
                for name, p in d['panes'].items():
                    code = p['code']
                    if code and code['kind'] == 'picture' and code['of']['of'] == 'step' and name not in self._first and not code.get('off'):
                        code['off'] = 'not named by the last run'
                        p['seal'] = _seal(code)

    def _setting(self, key, otherwise):
        return self._read()['code'].get(key) or otherwise

    @property
    def size(self):
        """Width and height of the page in mm."""
        return tuple(self._setting('page', (210.0, 297.0)))

    @property
    def dpi(self):
        """How many dots an inch its pictures are drawn with."""
        return self._setting('dpi', DPI)

    def __enter__(self):
        self._run = list(self._first)
        return self

    def __exit__(self, kind, *_):
        named, self._run = self._run, None
        if kind is not None:
            return
        with self._open() as d:                     # what this run did not name is switched off, and kept
            order = [n for n in d['code']['named'] if n not in named]
            for n in order:
                code = d['panes'][n]['code']
                if code and not code.get('off'):
                    code['off'] = 'not named by the last run'
                    d['panes'][n]['seal'] = _seal(code)
            d['code']['named'] = [*dict.fromkeys(named), *order]

    # ---- what the code says ----

    def pane(self, name, what=None, *, text=None, box=None, on=None, at=None, size=None, source=None, face=None, colour=None, align=None,
             turn=None, z=None, strength=None, group=None):
        """Lays one thing on the page. The same name again means that thing anew, and what a hand did to it stands.

        What it is follows from `what` alone: the photograph itself, S, as it stands now; the name of a kept picture, or a file, which
        stay as they are; an array; words; a function that gets a pen (`from bench.marks import Pen; help(Pen)`); or None, which
        takes the pane away. `text=` instead of it is words whatever they say, also those that name a picture.
            a picture    c.pane('beetle', S, box=(30, 6, 60, 90))            box: left, top, width, height in mm
            a detail     c.pane('eye', S, at=(380, 420), size=300, box=(95, 6, 20, 20))
                         at: its middle, the master's x, y; size: how many pixels of the master it is wide
            words        c.pane('title', 'A beetle', box=(5, 5), size=24)    box: left, top, and a width folds them
            a pointer    c.pane('eye?', 'eye', on='beetle', at=(380, 420), source='seen')
                         on: the picture; at: where it ends. Without box Strehl places the words beside the picture
            over a picture  c.pane('small', lambda g: g.picture(S, (32, 8, 15, 20)))
            a step       c.pane('relief', S.steps()[2])                      the photograph after it, only where it changed anything
        Of words `size` is in points, `face` serif, italic, narrow or narrow bold, `source` where they come from. `z` counts panes from
        the back; without it they lie in the order in which the code names them. Panes with one `group`, a word, are one sheet when the
        page is pulled apart and one folder in a layered file, and c.pane('that word', None) takes all of them away. A step of the photograph
        that is taken away is left out of the picture, which is developed without it; one of its person's is not."""
        name = str(name)
        if name in apart.OWN:
            raise ValueError(f'{name!r} is what a page pulled apart draws by itself. Take another name')
        if text is not None:
            if what is not None or not isinstance(text, str):
                raise TypeError("text= is the words themselves, and stands instead of what: c.pane('eye?', text='eye', ...)")
        elif what is None:
            if any(v is not None for v in (box, on, at, size, source, face, colour, align, turn, z, strength, group)):
                raise TypeError(f'c.pane({name!r}, None, ...) takes the pane away. To change it say again what lies on it')
            with self._open() as d:
                some = [name] if name in d['panes'] else [n for n, p in d['panes'].items() if (p['code'] or {}).get('group') == name]
                if not some:
                    raise LookupError(f'no pane is called {name!r}. There are: {", ".join(d["panes"]) or "none yet"}')
                for n in some:
                    d['panes'][n]['code'] = code = (d['panes'][n]['code'] or {}) | {'off': 'taken away by the code'}
                    d['panes'][n]['seal'] = _seal(code)
            return
        given = dict(box=box, on=on, at=at, size=size, source=source, face=face, colour=colour, align=align, turn=turn, z=z,
                     strength=strength)
        code = {'kind': 'words', 'text': text} if text is not None else self._what(name, what, given)
        if on is not None:
            self._picture(on, name)
        for k, v in given.items():
            if v is None or k == 'on':
                continue
            if k not in FIELDS[code['kind']]:
                raise TypeError(f'{k}= is for {", ".join(n for n, f in FIELDS.items() if k in f)}; {name!r} is {_a(code["kind"])}')
            code[k] = self.type_size(v) if k == 'size' and code['kind'] == 'words' else CHECKED[k](v)
        self._fits(code)
        self._grouped(name, code, group)
        if code['kind'] == 'picture':
            if (at is None) != (size is None):
                raise TypeError('a detail needs both: at=, its middle, and size=, how many pixels of the master it is wide')
            if box is not None and len(code['box']) < 3:
                raise TypeError(f'{name!r} is a picture, and its box needs a width: (left, top, width, height) in mm')
        elif code['kind'] == 'words' and at is not None and on is None:
            raise TypeError('at= is a place on a picture, in the master\'s x, y: say which, on=. On the page words stand at box=')
        elif code['kind'] == 'words' and box is None and (at is None or on is None):
            raise TypeError(f'where do the words {name!r} stand? box=(left, top) in mm, or on= a picture and at= a place there')
        code['on'] = on
        self._said(name, code)

    def bar(self, name='bar', *, on, box=None, length=None, colour=None, z=None, group=None):
        """A size bar for the picture `on`. Nobody types how long it is drawn: that comes from S.scale and from how large the
        picture lies on the page, each time it is drawn. Without a scale it counts pixels of the master, and says so.
        `length` in mm of the subject; without it a round one, near a fifth of the picture."""
        self._picture(on, name)
        source = self._source(self._picture(on, name)['of']) if length is not None else None
        if source and not (source.sure and scale.of(self.S, source.master)):
            raise ValueError(f'a bar of {length:g} mm cannot be drawn on {on!r}: {laid.strange(source, self.S)}. Without length= it counts '
                             'pixels')
        code = {'kind': 'bar', 'on': on} | {k: CHECKED[k](v) for k, v in dict(box=box, length=length, colour=colour, z=z).items() if v is not None}
        self._grouped(str(name), code, group)
        self._said(str(name), code)

    def sources(self, name='sources', *, box, size=7, colour='dim', z=None, group=None):
        """Where the words on the page come from, as a few lines that follow the page: what the ring means, each record, who
        gave what, and what is open."""
        code = {'kind': 'sources'} | {k: CHECKED[k](v) for k, v in dict(box=box, size=size, colour=colour, z=z).items() if v is not None}
        self._grouped(str(name), code, group)
        self._said(str(name), code)

    def _grouped(self, name, code, group):
        """The word that makes some panes one sheet, checked: no pane is called as a group is, for c.pane(word, None) would mean both."""
        panes = self._read()['panes']
        if any((p['code'] or {}).get('group') == name for n, p in panes.items() if n != name):
            raise ValueError(f'{name!r} is a group on this page. Take another name for the pane')
        if group is None:
            return
        group = str(group)
        if not group.strip() or group in panes or group == name or group in apart.OWN:
            raise ValueError(f'group={group!r}: a word that is no pane\'s name' + (', and there is a pane of that name' if group in panes or group == name else ''))
        code['group'] = group

    # ---- pulled apart ----

    def _view(self):
        view = self._read()['code'].get('view', {})
        return view.get('apart', 0), view.get('turn', 0), view.get('tilt', 0)

    def _look_from(self, **what):
        with self._open() as d:
            d['code']['view'] = d['code'].get('view', {}) | what

    @property
    def apart(self):
        """How far each sheet lies from the one under it, in widths of the page: 0 is the flat page. A pair is a way in mm, (right, down). A
        sheet is a pane, or all panes of one group."""
        return self._view()[0]

    @apart.setter
    def apart(self, v):
        self._look_from(apart=[mk.number(x, 'apart', -5000, 5000) for x in v] if np.ndim(v) else mk.number(v, 'apart', 0, 20))
        if np.ndim(v) and len(v) != 2:
            raise ValueError('apart= is a number, in widths of the page, or a pair in mm, (right, down)')

    @property
    def turn(self):
        """Degrees that the pile is turned about its height, -80 to 80: above 0 the higher sheets lie to the right."""
        return self._view()[1]

    @turn.setter
    def turn(self, v):
        self._look_from(turn=mk.number(v, 'turn', -80, 80))

    @property
    def tilt(self):
        """Degrees that the pile is tilted, -60 to 60: above 0 the higher sheets lie lower on the drawing."""
        return self._view()[2]

    @tilt.setter
    def tilt(self, v):
        self._look_from(tilt=mk.number(v, 'tilt', -60, 60))

    def _what(self, name, what, given):
        """What was handed to a pane, as the file keeps it."""
        if callable(what) and not isinstance(what, (np.ndarray, type)) and not hasattr(what, 'finished'):
            if given['on'] is not None:
                self._picture(given['on'], 'a pen')
            pen = mk.Pen(self, given['on'])
            what(pen)
            if not pen.marks:
                raise ValueError(f'the function {getattr(what, "__name__", "")} drew nothing')
            return {'kind': 'pen', 'marks': pen.marks}
        if getattr(what, '_called', '') == 'step':
            if what.S.name != self.S.name:          # first: this photograph may have a step of the same number
                raise ValueError(f'this page belongs to {self.S.name}, and that step to {what.S.name}')
            what = what if isinstance(what, steps.Leaf) else next((s for s in steps.of(self.S).sheets if what.n in s.ns), None)
            if what is None:
                raise ValueError(f'the step {name!r} has no sheet: it is not on, or it changes nothing that Develop reads. S.steps() says which')
        if not isinstance(what, str) or self._names_a_picture(what):
            for k in ('on', 'source', 'face', 'align', 'turn'):
                if given[k] is not None:            # what fits only words, and what names a picture: nobody guesses which was meant
                    raise TypeError(f'{_short(what)} is a picture, and {k}= goes with words. A picture, or a detail of one, lies on the page '
                                    'without on=: box=, and for a detail at= and size=. If you mean the words, text='
                                    + (repr(what) if isinstance(what, str) else "'...'"))
            return {'kind': 'picture', 'of': self.shown(what)}
        if pathlib.PurePath(what).suffix.lower() in PICTURES:
            raise LookupError(f'{_short(what)} is called as a picture is, and there is no such file. If you mean the words, text={what!r}')
        if given['box'] is not None and len(given['box']) > 3:
            raise LookupError(f'no picture is called {_short(what)}, and a box of four numbers is a picture\'s. If you mean the words, text={what!r}, '
                              'and their box is left, top and a width that folds them')
        return {'kind': 'words', 'text': what}

    def _names_a_picture(self, what):
        if what in self.S.state.get('pictures', {}) or what == 'theirs' and self.S.entry.get('theirs'):
            return True
        return pathlib.PurePath(what).suffix.lower() in PICTURES and pathlib.Path(what).is_file()

    def type_size(self, v):
        """A size of type in points, checked: none larger than the page."""
        v, most = mk.number(v, 'size', 1), max(self.size) / faces.PT
        if v > most:
            raise ValueError(f'size={v:g}: of words it is points, and type of {v:g} points is larger than the page. Of a picture it is how '
                             'many pixels of the master a detail is wide')
        return v

    def shown(self, what):
        """A picture as the file keeps it: the live photograph, a kept name, a file by what is in it, or an array laid beside
        the page."""
        from .develop import Finished, Picture
        if isinstance(what, steps.Leaf):
            return what.of()
        if isinstance(what, ph.Stack):
            if what.name != self.S.name:
                raise ValueError(f'this page belongs to {self.S.name}. A picture of {what.name} lies on it as a file: '
                                 "develop(T, out='new.tiff'), then that path")
            return {'of': 'photograph'}
        if isinstance(what, Picture):
            for n, note in what.S.state.get('pictures', {}).items():
                if note['key'] == what.key and what.S.name == self.S.name:
                    return {'of': 'kept', 'name': n}
            raise ValueError("a picture lies on a page by its name: develop(..., name='x'), then c.pane(..., 'x')")
        if isinstance(what, np.ndarray):
            return {'of': 'array'} | self.shelve(what, 'picture', keep=True)
        path = what.path if isinstance(what, Finished) else what
        if isinstance(what, str) and not (pathlib.PurePath(what).suffix and pathlib.Path(what).is_file()):
            if self._names_a_picture(what):
                return {'of': 'kept', 'name': what}
            raise LookupError(f'{what!r} is neither a kept picture of {self.S.name} nor a file')
        if not isinstance(path, (str, pathlib.Path)):
            raise TypeError('a pane takes the photograph, the name of a kept picture, a file, an array, words, or a function with a '
                            f'pen, not {type(what).__name__}')
        path = pathlib.Path(path).resolve()
        if ph.is_master(path):
            raise ValueError(f'{path.name} is a master, in bare linear light. Lay its picture on the page: S, or a kept name')
        return {'of': 'file', 'path': str(path), 'sha': ph.fingerprint(path)}

    def shelve(self, a, kind, keep=False):
        """An array laid beside the page: a mask or values made small enough, a picture as it is. Its place is kept with it."""
        b = np.asarray(a)
        W, H = self.S.size
        step = getattr(a, 'step', None) if getattr(a, 'S', None) is not None else None
        step, at = step or W / b.shape[1], getattr(a, 'at', None) or (0, 0)
        if kind == 'picture':
            whole = getattr(getattr(a, 'S', None), 'name', None) == self.S.name and all(      # and no part of an array that knew its place
                abs(whole - n * step) <= step + 1 for whole, n in ((W, b.shape[1]), (H, b.shape[0])))
            if not whole:
                step, at = W / b.shape[1], (0, 0)
            known = whole or abs(H / b.shape[0] - W / b.shape[1]) < .02 * W / b.shape[1] and getattr(a, 'S', None) is None
            master = ph.fingerprint(self.S.master) if scale.is_master(b, self.S) else None
            if b.ndim not in (2, 3) or b.ndim == 3 and b.shape[2] != 3:
                raise ValueError(f'an array for a page is [y, x] or [y, x, 3], not {b.shape}')
            if b.dtype.kind == 'f':
                from .look import _curve
                lo, hi, spoken = 0.0, 1.0, 'an array of linear light'
                if b.ndim == 2:                     # no picture but a measurement: from its least to its most
                    lo, hi = float(np.nanmin(b)), float(np.nanmax(b))
                    spoken = f'an array, black {lo:.4g}, white {hi:.4g}'
                out = np.empty(b.shape, np.uint16)
                for i in range(0, len(b), 256):
                    part = np.nan_to_num((b[i:i + 256].astype(np.float32) - np.float32(lo)) / np.float32(max(hi - lo, 1e-12)))
                    out[i:i + 256] = draw.codes(part if b.ndim == 2 else _curve(part))
                b = out
            else:
                b, spoken = b.astype(np.uint16) * 257 if b.dtype == np.uint8 else b.astype(np.uint16), 'an array of codes'
            more = {'known': bool(known), 'master': master, 'said': spoken}
        else:
            if b.ndim != 2 or getattr(a, 'S', None) is None and abs(H / b.shape[0] - step) > .02 * step:
                raise ValueError(f'a mask, or values, cover the whole picture: {b.shape[1]} x {b.shape[0]} has not the shape of {W} x {H}')
            k = max(1, -(-max(b.shape) // 2048))
            h, w = (n // k * k for n in b.shape)
            b = np.asarray(b[:h, :w], np.float32)
            if k > 1:
                b = b.reshape(h // k, k, w // k, k).mean((1, 3))
            step, more = step * k, {}
            if kind == 'mask':
                b = np.round(np.clip(np.nan_to_num(b), 0, 1) * 255).astype(np.uint8)
        name = f'{kind}-{ph.digest(b.tobytes(), list(b.shape))}.npy'
        self.folder.mkdir(parents=True, exist_ok=True)
        closed.keep(self.folder / name, lambda f: np.save(f, b))
        return {'file': name, 'step': float(step), 'at': [float(v) for v in at]} | more

    def _said(self, name, code):
        """The code's word on one pane. What a hand changed is another part of the file, and is not touched."""
        with self._open() as d:
            panes, named = d['panes'], d['code']['named']
            p = panes.get(name)
            if p is None:
                p = panes[name] = {'code': None, 'hand': {}}
                if name in named:                   # the code named it once, and somebody cut it out of the file
                    p['hand']['off'] = _by('whoever edited the file', True, None)
            old = p['code']
            if old and p.get('seal') != _seal(old):             # somebody typed into the code's own part: a hand's word
                for k, v in old.items():
                    if k in FIELDS.get(code['kind'], ()) and code.get(k) != v and k not in p['hand']:
                        p['hand'][k] = _by('whoever edited the file', v, code.get(k)) | ({'of': old.get('text')} if k == 'source' else {})
                for key, m in old.get('marks', {}).items():
                    now = code.get('marks', {}).get(key, {})
                    for k in MARKS[m['mark']] if m['mark'] == now.get('mark') else ():
                        if k in m and m[k] != now.get(k) and k not in p['hand'].get('marks', {}).get(key, {}):
                            change = p['hand'].setdefault('marks', {}).setdefault(key, {'over': _shape(now)})
                            change[k] = _by('whoever edited the file', m[k], now.get(k)) | ({'of': m.get('text')} if k == 'source' else {})
            p['code'], p['seal'] = code, _seal(code)
            if name not in named:
                named.append(name)
        if self._run is not None:
            self._run.append(name)

    # ---- what a hand says ----

    def hand(self, name, *, by, mark=None, off=None, new=False, **to):
        """A hand's change to one pane, and nothing the code says later goes over it. `by` is whose hand it is: 'its person', or a name.
        `box=` moves words or a picture, `at=` moves where a pointer ends, `text=` retypes, `off=True` takes away. Each of these
        with None (or off=False) lets go, and the code's own word holds again. `mark=` names one mark of a pane that a pen
        drew, as c.marks(name) lists them. `new=True` adds words of the hand's own. A word that a hand retypes is *given* by it, unless
        it says a `source=` of its own; what the old word came from is never said of the new one."""
        with self._open() as d, _noted(d, by):
            self._hand(d, name, by, mark, off, new, to)

    def undo(self, *, by, step=None):
        """Takes back the last thing that one hand did on this page, and nothing of anybody else's: `by` as in c.hand. Again, and it takes
        the one before. All that one c.read laid in goes at once. `step=`, a number that c.steps lists, takes that one, or
        brings it back if it was taken. What somebody else has changed since stays as they left it, and it says so. What the
        code said is changed in the code."""
        by = ' '.join(str(by).split())
        with self._open() as d:
            log = d.get('log', [])
            mine = [s for s in log if s['by'] == by and (s['n'] == step if step is not None else not s.get('undone'))]
            if not mine:
                others = ', '.join(dict.fromkeys(s['by'] for s in log if not s.get('undone'))) or 'nobody'
                raise LookupError(f'{by} did {"no step " + str(step) if step is not None else "nothing on this page that still stands"}. Changes that '
                                  f'stand are by: {others}')
            s = mine[-1]
            was, now = ('after', 'before') if not s.get('undone') else ('before', 'after')
            left = []
            for c in s['changes']:
                if c['where'][2] == 'over':         # nobody's change: what the mark was, for all who changed it. See below
                    continue
                here = _at(d, c['where'])
                if here == c[was]:
                    _put(d, c['where'], c[now])
                    continue
                later = next((o for t in log if t['n'] > s['n'] and not t.get('undone') for o in t['changes'] if o['where'] == c['where']), None)
                if later is not None and later['before'] == c[was]:
                    later['before'] = c[now]        # so that an undo of the later one does not bring this one back
                left.append(f'{c["where"][0]!r}' + (f', changed since by {here["by"]}' if isinstance(here, dict) and 'by' in here else ', changed since'))
            for name, mark in {(c['where'][0], c['where'][1]) for c in s['changes'] if c['where'][1] is not None}:
                where = [name, mark, 'over']
                mine = next((c for c in s['changes'] if c['where'] == where), None)
                if not set(d['panes'].get(name, {}).get('hand', {}).get('marks', {}).get(mark, {})) - {'over'}:
                    _put(d, where, None)            # nobody's change of it is left
                elif _at(d, where) is None or mine and mine[now] and _at(d, where) == mine[was]:
                    _put(d, where, mine and mine[now] or next(v for t in reversed(log) for c in t['changes'] if c['where'] == where
                                                             for v in (c['after'], c['before']) if v))
            s['undone'] = not s.get('undone')
        print(f'{"Taken back" if s["undone"] else "Brought back"}: {s["n"]}, {_step(s)}' + (f'. It stays as it is: {"; ".join(left)}' if left else '') + '.')

    @property
    def steps(self):
        """What hands did on this page, in order, each with its number for c.undo."""
        return [f'{s["n"]}  {s["by"]}, {s["when"]}: {_step(s)}' + (' (taken back)' if s.get('undone') else '')
                for s in self._read().get('log', [])]

    def _hand(self, d, name, by, mark, off, new, to):
        by = ' '.join(str(by or '').split())
        if not by:
            raise ValueError("by= says whose hand it is: 'its person', or a name")
        if new:
            if name in d['panes']:
                raise ValueError(f'there is a pane called {name!r} already')
            if 'text' not in to or 'box' not in to:
                raise TypeError('new=True adds words: text= and box=(left, top)')
            d['panes'][name] = {'code': None, 'hand': {'kind': _by(by, 'words', None)}}
        if name not in d['panes']:
            raise LookupError(f'no pane is called {name!r}. There are: {", ".join(d["panes"]) or "none yet"}')
        p = d['panes'][name]
        code, hand = p['code'] or {}, p['hand']
        kind = code.get('kind') or hand['kind']['is']
        if mark is not None:
            if mark not in code.get('marks', {}):
                raise LookupError(f'{name!r} has no mark called {mark!r}. It has: {", ".join(code.get("marks", {})) or "none"}')
            code = code['marks'][mark]
            known, kind, over = MARKS[code['mark']], code['mark'], _shape(code)
            hand = hand.setdefault('marks', {}).setdefault(mark, {'over': over})
            hand['over'] = over
        else:
            known = FIELDS[kind]
        wrong = [k for k in to if k not in known]
        if wrong:
            raise TypeError(f'a hand cannot change {wrong[0]}= of {name!r}, which is {_a(kind)}. It can: {", ".join(known)}, off')
        if off is not None:
            to['off'] = True if off else None
        for k, v in to.items():
            if v is None:
                hand.pop(k, None)
                continue
            v = v if k == 'off' else self.type_size(v) if k == 'size' and kind == 'words' else CHECKED[k](v)
            if k == 'box' and kind == 'picture' and len(v) == 2:            # it is moved, and stays as large as it is
                now = (hand.get('box') or {}).get('is') or code.get('box') or [0, 0, *self.size]
                v = [*v, *now[2:]]
            self._fits({k: v, 'kind': kind})
            hand[k] = _by(by, v, code.get(k))
        if to.get('source') is not None:            # it is said of the words that stand now, and of no others
            hand['source']['of'] = hand['text']['is'] if 'text' in hand else code.get('text')
        if mark is not None and set(hand) <= {'over'}:
            p['hand']['marks'].pop(mark)
            if not p['hand']['marks']:
                p['hand'].pop('marks')

    def marks(self, name):
        """The marks that a pen drew on a pane, by name, as they stand: a hand's changes are in them."""
        return {k: m for k, m in self._stand(self._read())[name].get('marks', {}).items()}

    # ---- what stands ----

    def _stand(self, d, hand=True):
        """Every pane as it is drawn, in order: the code's word with a hand's laid over it."""
        named = {n: i for i, n in enumerate(d['code']['named'])}
        out = {}
        for i, (name, p) in enumerate(d['panes'].items()):
            it = dict(p['code'] or {})
            if it.get('off'):
                it['off'] = it['off'] if isinstance(it['off'], str) else 'by the code'
            it['named'] = p['code'] is not None
            if hand:
                for k, v in p['hand'].items():
                    if k == 'marks':
                        it['marks'], it['aside'] = _marked(it.get('marks', {}), v)
                    elif k == 'kind':
                        it.setdefault('kind', v['is'])
                    else:
                        it[k] = f'taken away by {v["by"]}' if k == 'off' else v['is']
            if 'kind' not in it:                    # a hand's part that somebody left in the file without its pane
                continue
            if it.get('kind') == 'words':
                it['source'] = _sourced(p['code'] or {}, p['hand'] if hand else {})
            it['order'] = (it.get('z', named.get(name, len(named) + i)), named.get(name, len(named) + i))
            out[name] = it
        return steps.resolved(dict(sorted(out.items(), key=lambda kv: kv[1]['order'])))

    def _fits(self, p):
        """Refuses a picture's box that is far larger than the page: it was typed in pixels."""
        w, h = [*(p.get('box') or [])[2:], 0, 0][:2]
        if p['kind'] == 'picture' and (w > FAR * self.size[0] or h > FAR * self.size[1]):
            raise ValueError(f'box= is in millimetres of the page, and the page is {self.size[0]:g} x {self.size[1]:g} mm: a picture of '
                             f'{w:g}{f" x {h:g}" if h else ""} mm is more than {FAR} times as large. Pixels of the master go to at= and size=')

    def _picture(self, on, whose):
        """The picture that something hangs on, or a refusal in words."""
        stands = self._stand(self._read())
        if on not in stands or stands[on].get('kind') != 'picture':
            have = ', '.join(n for n, p in stands.items() if p.get('kind') == 'picture') or 'none yet'
            raise LookupError(f'on={on!r}: {whose!r} hangs on a picture of this page, and there is none of that name. Pictures: {have}')
        return stands[on]

    # ---- laid out ----

    def box(self, name):
        """Left, top, width, height of a picture on the page, in mm, as it is drawn."""
        return self._place(self._picture(name, name)).box

    def at(self, name, x, y):
        """Where a place of a picture lies on the page, in mm. x, y as everywhere: the master's."""
        return self._place(self._picture(name, name)).mm(x, y)

    def where(self, x, y):
        """What lies at a place of the page, in mm: (the picture's name, the master's x, y), or None beside all pictures."""
        for name, p in reversed(self._stand(self._read()).items()):
            if p.get('kind') == 'picture' and not p.get('off'):
                q = self._place(p)
                if q.box[0] <= x < q.box[0] + q.box[2] and q.box[1] <= y < q.box[1] + q.box[3]:
                    return (name, *q.back(x, y))
        return None

    def _place(self, p):
        return laid.Place(self, p, self._source(p['of']))

    def _source(self, of):
        """The pixels behind a pane, read once for each state that they have."""
        key = laid.key(self.S, of)
        if key not in self._kept:
            self._kept = {k: v for k, v in list(self._kept.items())[-3:]}
            self._kept[key] = laid.Source(self, of)
        return self._kept[key]

    def _drawn(self, k=None, view=None):
        """The page as it is looked at, flat or pulled apart: an apart.Drawing, and what there is to say about it."""
        k, view = k or self.dpi / 25.4, view or self._view()
        lies = apart.flat(view)
        out, told = self._lay(k, flat=lies)
        stands = self._stand(self._read())
        if lies:
            return apart.pressed(self, out, stands), told
        shows = {n: p | {'shows': p['of']['show']} if steps.is_step(p) and p['of']['ns'] else p for n, p in stands.items()}
        drawing = apart.drawn(self, out, shows, view, k, sum(mk.rgb(self._setting('colour', 'black'))) > 1.5)
        self._room(k, drawing.size)
        return drawing, told

    def _develops(self, stands):
        """Says how many pictures of steps are still to be developed, and refuses where the disk has no room for them."""
        import shutil
        many, size = steps.needed(self.S, stands)
        if not many:
            return
        free = shutil.disk_usage(self.S.folder).free
        if 2 * size > free:
            raise MemoryError(f'{many} pictures of the steps are not made yet and take {size / 1e9:.1f} GB on disk. {free / 1e9:.1f} GB are free there')
        if size > 1e8:
            print(f'  {many} pictures of the steps are not made yet: a develop each, and {size / 1e9:.1f} GB on disk')

    def _lay(self, k=None, flat=True):
        """All marks of the page, in mm and lying flat, and what there is to say about them. Without `flat` the steps of the photograph are drawn
        as S.steps(show=) asked, and not as pictures."""
        d = self._read()
        k = k or self.dpi / 25.4
        self._room(k)
        light = sum(mk.rgb(d['code'].get('colour', 'black'))) > 1.5
        stands, out, told = self._stand(d), [], []
        for name, p in stands.items():
            if _amiss(p) and not p.get('off'):
                raise ValueError(f'{name!r} cannot be drawn: {_amiss(p)}. It stands so in {self.file}')
        places, behind, beside = {}, {}, laid.beside(self, self._stand(d, hand=False))
        self._develops(stands)                      # before the first of them is opened, for that makes it
        for name, p in stands.items():
            if p.get('kind') == 'picture' and not p.get('off'):
                places[name] = self._place(p)
        for p in stands.values():
            if p.get('kind') == 'pen' and not p.get('off') and p['on'] in places:
                behind.setdefault(p['on'], []).extend(m for m in p['marks'].values() if m['mark'] == 'behind' and not m.get('off'))
        for name, p in stands.items():
            if p.get('off'):
                continue
            on = p.get('on')
            if on and on not in places:
                told.append(f'{name!r} hangs on {on!r}, which is not on the page: it is not drawn')
                continue
            it = laid.Drawer(self, name, places.get(on), light, k, out, told)
            if p.get('under'):
                it.step(places[name], self._place(p | {'of': p['under']}), p.get('strength', 1), 'after' if flat else p['of']['show'])
                if name in behind:
                    told.append(f'{name!r} is a step, and no light is laid under it: hang that on a picture of the whole')
            elif p['kind'] == 'picture':
                it.picture(places[name], behind.get(name, []), p.get('strength', 1))
            elif p['kind'] == 'pen':
                it.pen(p['marks'], p.get('strength', 1))
            elif p['kind'] == 'bar':
                it.bar(p)
            elif p['kind'] == 'sources':
                it.sources(p, stands)
            else:
                it.words(p, beside.get(name))
        shown = {n: p for n, p in stands.items() if not p.get('off')}
        if any(s == 'seen' for _, _, s, _ in laid.worded(shown)) and not any(p['kind'] == 'sources' for p in shown.values()):
            told.append("nothing on the page says what the small ring beside a word means. c.sources(box=...) lists where the words come from")
        told += self._of_steps(stands, flat)
        words = [m for m in out if isinstance(m, mk.Words) and m.line]
        for i, a in enumerate(out):                 # what is laid down later hides what lies under it
            for b in out[i + 1:] if isinstance(a, mk.Words) and a.line else ():
                if isinstance(b, mk.Image) and b.cover is None and laid.touch(laid.box_round(a), (*b.box[:2], b.box[0] + b.box[2], b.box[1] + b.box[3])):
                    told.append(f'{a.pane!r} lies under {b.pane!r}, which hides it')
        for i, a in enumerate(words):
            for b in words[i + 1:]:
                if (a.pane, a.key) != (b.pane, b.key) and laid.touch(laid.box_round(a), laid.box_round(b)):
                    told.append(f'{a.pane!r} and {b.pane!r} lie on each other')
            x0, y0, x1, y1 = laid.box_round(a)
            if x0 < 0 or y0 < 0 or x1 > self.size[0] or y1 > self.size[1]:
                told.append(f'{a.pane!r} runs over the edge of the page')
        return out, list(dict.fromkeys(told))

    def _of_steps(self, stands, flat):
        """What there is to say about the steps on a page."""
        mine = {n: p for n, p in stands.items() if steps.is_step(p)}
        if not mine:
            return []
        told = []
        if flat and any(p['of']['show'] != 'after' and p['of']['ns'] and not p.get('off') for p in mine.values()):
            told.append('the page is flat, so its steps are pictures and it is the photograph. What they did, as show= asked, is seen once it is '
                        'pulled apart, c.apart = 1')
        if self.S.frame:
            told.append('the steps are seen under the frame of the photograph, S.frame, as an export has it')
        new = steps.since(self.S, stands)
        if new:
            told.append(f'the photograph has {"a step" if len(new) == 1 else "steps"} that no sheet here shows: '
                        f'{", ".join(str(r.n) for r in new)}. compose(S, {self.name!r}, S.steps()) lays them too')
        told += steps.late(self.S, steps.switched_off(stands))
        its = steps.of(self.S)
        if any(not p['of']['ns'] and not p['of'].get('render') and not p.get('off') for p in mine.values()):
            told += [*its.left, *its.noticed]
        return told

    def _room(self, k, size=None):
        """Refuses a page that this PC has no memory for, before a dot of it is drawn."""
        import psutil
        w, h = (round(v * k) for v in size or self.size)
        need, free = w * h * A_DOT, psutil.virtual_memory().available
        if need > free / 2:
            wide, high = size or self.size
            raise MemoryError(f'a page of {wide:g} x {high:g} mm at {k * 25.4:.0f} dots an inch has {w} x {h} dots and takes '
                              f'about {need / 1e9:.1f} GB. {free / 1e9:.1f} GB are free here. Take fewer dots, dpi=')

    # ---- what comes out ----

    def picture(self, dpi=None):
        """The page as it stands, flat or pulled apart, [y, x, red green blue], sRGB codes of 16 bits."""
        k = (dpi or self.dpi) / 25.4
        drawing, self._told = self._drawn(k)
        self._drew = drawing.size
        return self._dots(drawing, k)

    def _dots(self, drawing, k):
        return draw.page([m for p in drawing.parts for m in p.marks], drawing.size, k, mk.rgb(self._setting('colour', 'black')), self._setting('faces', None))

    def write(self, out, *, dpi=None, outlines=False, bits=None):
        """Writes the page as a new file that prints at its size in mm: .png, 16 bits; .svg or .pdf, where lines are lines, words
        can be searched, and pictures have 8 bits and `dpi` dots an inch. `outlines=True` turns the words of these two into
        shapes, for a program that does not read the type inside a file. .psd is a file with layers, one for each pane under its name and one folder
        for each group, and the whole page flat behind them: 16 bits, or `bits=8` for a program that reads no more; .psb is the same for
        more than 30,000 dots a side or 2 GB. panes(file) reads it back. An old file is never written over, and none goes into a
        capture, into what Strehl's desktop keeps, or beside a master."""
        out = self._new(out, KINDS, LAYERED)
        kind = out.suffix.lower()
        layered = kind in LAYERED
        if outlines and kind not in ('.svg', '.pdf'):
            raise ValueError(f'outlines= is for .svg and .pdf: a {kind} holds dots')
        if bits is not None and (not layered or bits not in (8, 16)):
            raise ValueError('bits= is for .psd and .psb, 8 or 16')
        part, about, dots = out.with_name(f'{out.name}.{os.getpid()}.part'), [], dpi or self.dpi
        try:
            if kind != '.png':
                drawing, self._told = self._drawn(dots / 25.4)
                self._drew = drawing.size
            if layered:
                from .panes import write
                size, about = write(part, self, drawing, dots / 25.4, bits or 16, kind == '.psb')
            elif kind == '.png':
                a = self.picture(dpi)
                size = f'{a.shape[1]} x {a.shape[0]} pixels'
                draw.png(part, a, dots / 25.4)
                del a
            else:
                marks = [m for p in drawing.parts for m in p.marks]
                mine, ground = self._setting('faces', None), mk.rgb(self._setting('colour', 'black'))
                if kind == '.svg':
                    with open(part, 'w', encoding='utf-8', newline='\n') as file:
                        vector.svg(file, marks, drawing.size, ground, mine, self.name, outlines)
                else:
                    vector.pdf(part, marks, drawing.size, ground, mine, self.name, outlines)
                about = [f'  {line}' for line in vector.said(marks, mine, outlines)]
                size = f'pictures at {dots:g} dots an inch, {part.stat().st_size / 1e6:.1f} MB'
            _put_down(part, out)
        finally:
            part.unlink(missing_ok=True)
        print('\n'.join([f'{out}: {self._drew[0]:g} x {self._drew[1]:g} mm, {size}', *about, self.said]))
        return out

    def by_hand(self, out, *, dpi=200):
        """Writes the page as one .html for its person: opened from disk in a browser it needs no program and no network. A mouse
        or a finger drags words, a line, an area, or either end of a pointer; words are retyped, taken away or added; and a button copies
        what changed as a few lines of text. Give them to c.read. The file holds the photograph: it stays on this PC, unless
        somebody sends it."""
        out = self._new(out, ('.html',))
        part = out.with_name(f'{out.name}.{os.getpid()}.part')
        try:
            many = byhand.write(self, part, dpi)
            size = part.stat().st_size / 1e6
            _put_down(part, out)
        finally:
            part.unlink(missing_ok=True)
        print(f'{out}: {size:.1f} MB, {many} things that a hand can move. Its person opens it, changes the page, presses "Copy my '
              "changes\" and pastes what it copied. Then c.read(text).")
        return out

    def read(self, text, by='its person'):
        """Lays in what a hand changed on the page of c.by_hand: `text` is what its button copied. All of it or nothing. What it
        changed stands from then on, as with c.hand."""
        rows = byhand.parse(text, self.name)
        with self._open() as d, _noted(d, by):
            for pane, mark, what, v in rows:
                if what == 'new':
                    self._hand(d, pane, by, None, None, pane not in d['panes'], {'text': v[2], 'box': v[:2]})
                else:
                    self._hand(d, pane, by, mark, v if what == 'off' else None, False, {} if what == 'off' else {what: v})
        many = len(rows)
        print(f'{many} {"change" if many == 1 else "changes"} by {by} laid in.\n{self.said}')

    def take_over(self, why=''):
        """Takes back in the photograph what is switched off on this page: the steps of agents, all of them or none, each by an undo of its own
        with its line in the history. Then the photograph as it stands is what the page shows. Gives the numbers of those lines:
        undo(S, step=a number) brings that step back."""
        return steps.taken_over(self, why)

    def _new(self, out, kinds, layered=()):
        """Where a new file goes: checked, and its folder made."""
        out = pathlib.Path(out).resolve()
        if out.suffix.lower() not in (*kinds, *layered):
            also = f'or with layers as {" or ".join(layered)}, ' if layered else ''
            raise ValueError(f'a page is written as {", ".join(kinds[:-1])}{" or " if kinds[1:] else ""}{kinds[-1]} here, {also}not {out.suffix!r}')
        if out.exists():
            raise FileExistsError(f'{out} is there already. Take a new name: an old file would look like this one.')
        closed.refuse(out)
        if any(out.parent == p.parent.resolve() for p in self.S.renders) or out.parent.is_dir() and any(
                p.suffix.lower() in ('.tif', '.tiff') and ph.is_master(p) for p in out.parent.iterdir()):
            raise ValueError(f'{out.parent} holds a master. Nothing is written beside a master; name a folder of your own.')
        out.parent.mkdir(parents=True, exist_ok=True)
        return out

    @property
    def said(self):
        """What is on the page, what a hand changed, where the words come from, and what to look at."""
        d = self._read()
        stands = self._stand(d)
        on = {n: p for n, p in stands.items() if not p.get('off')}
        many = lambda kind: sum(p['kind'] == kind for p in on.values())
        out = [f'{self.name}: {self.size[0]:g} x {self.size[1]:g} mm. ' + ', '.join(
            f'{n} {word if n == 1 else more}' for n, word, more in (
                (many('picture'), 'picture', 'pictures'), (many('words'), 'pane of words', 'panes of words'),
                (many('pen'), 'drawing', 'drawings'), (many('bar'), 'size bar', 'size bars')) if n) + '.']
        if why := steps.barred(self.S, stands):
            return f'{out[0]}\n  It cannot be drawn: {why}'
        for name, p in on.items():
            if steps.is_step(p):
                out.append(f'  {steps.spoken(self, name, p)}.')
            elif p['kind'] == 'picture':
                out.append(f'  {name!r} shows {self._source(p["of"]).said}.')
            if p['kind'] == 'picture':
                cut = '' if p.get('size') or p.get('under') else self._source(p['of']).cut
                if cut:
                    out.append(f'  What {name!r} shows runs out of its frame {cut}. What lies beyond no picture says: leave it open on the page, or '
                               'name a record.')
        out += [f'  {line}' for line in _hands(d, stands)]
        gone = [f'{n!r}' + (', as its code said' if 'taken away by the code' in p['off'] else '') for n, p in stands.items()
                if p.get('off') and not p['off'].startswith('taken away by') or p.get('off') == 'taken away by the code']
        if gone:
            out.append(f'  Switched off, and still in the file: {", ".join(gone)}.')
        out += [f'  {line}' for line in _spoken(laid.worded(on))]
        for name, p in on.items():
            if p['kind'] != 'bar' or p['on'] not in on:
                continue
            source = self._source(on[p['on']]['of'])
            s = scale.of(self.S, source.master) if source.sure else None
            out.append(f'  {name!r}: {s.said}.' if s else f'  {name!r} counts pixels of {"the master" if source.sure else source.what}: '
                       f'{laid.strange(source, self.S)}.')
        view = self._view()
        if not apart.flat(view):
            out.append(f'  {apart.said(view, self.size, len(apart.sheets(stands, self._lay()[0])))}.')
        if self._told is None:
            self._told = self._drawn()[1]
        out += [f'  Look: {t}.' for t in self._told]
        return '\n'.join(out)

    def __repr__(self):
        self._told = None
        return self.said


# ---- the file, in parts ---------------------------------------------------------------------------------

@contextlib.contextmanager
def _alone(folder):
    """One program at a time in a page's folder. The PC itself holds the lock, and lets go when its program ends, however it ends. One
    that cannot be had within `WAIT` seconds ends in words."""
    folder.mkdir(parents=True, exist_ok=True)
    lock, end, handle = folder / 'page.lock', time.monotonic() + WAIT, None
    while True:
        try:
            handle = os.open(lock, os.O_CREAT | os.O_RDWR)
            _hold(handle)
            break
        except OSError as e:
            who = ''
            if handle is not None:
                who = os.read(handle, 20).decode('ascii', 'replace').strip('\0 ')
                os.close(handle)
                handle = None
            if time.monotonic() > end:
                raise TimeoutError(f'{lock} could not be had for {WAIT} s: ' + (f'program {who} holds it' if who else f'{type(e).__name__}, {e.strerror}')
                                   + '. Nothing was changed') from None
            time.sleep(.02)
    try:
        os.write(handle, f'{os.getpid():<20}'.encode())
        yield
    finally:
        os.close(handle)
        if os.name == 'nt':                         # it refuses while another program has it open, and that is as it should be
            with contextlib.suppress(OSError):
                lock.unlink()


def _hold(handle):
    """The lock itself, or OSError where another has it. It lies on a byte that nobody writes, so that everybody can read whose it is."""
    if os.name == 'nt':
        import msvcrt
        os.lseek(handle, 4096, os.SEEK_SET)
        try:
            msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
        finally:
            os.lseek(handle, 0, os.SEEK_SET)
    else:
        import fcntl
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _put_down(part, out):
    """A finished file gets its name, unless a file of that name came while it was made: that one stays."""
    try:
        closed.named(part, out)
    except FileExistsError:
        raise FileExistsError(f'{out} came while the page was drawn, and it stays. Nothing was written: take a new name') from None


def _amiss(p):
    """Why a pane cannot be drawn, in words, or ''."""
    kind, box = p.get('kind'), p.get('box')
    if kind == 'picture':
        if (p.get('at') is None) != (p.get('size') is None):
            return 'a detail needs both: at=, its middle, and size=, how many pixels of the master it is wide'
        if box and (len(box) < 3 or min(box[2:]) <= 0):
            return 'it is a picture, and its box needs a width: (left, top, width, height) in mm'
    elif kind == 'words':
        if p.get('at') is not None and p.get('on') is None:
            return 'at= is a place on a picture, and these words hang on none'
        if not box and p.get('at') is None:
            return 'these words have no place: box=(left, top) in mm'
    elif kind == 'pen':
        for key, m in p['marks'].items():
            if m['mark'] == 'picture' and not m.get('off') and _amiss(m | {'kind': 'picture'}):
                return f'{key}: {_amiss(m | {"kind": "picture"})}'
    return ''


def _sourced(code, hand):
    """Where the words that stand come from. A source belongs to the words that it was said of, and to no others."""
    text = hand['text']['is'] if 'text' in hand else code.get('text')
    said = hand.get('source')
    if said and said.get('of', text) == text:
        return said['is']
    return code.get('source') if text == code.get('text') else f'given: {hand["text"]["by"]}'


@contextlib.contextmanager
def _noted(d, by):
    """Writes down what the block does to the hands' parts, as one step: field by field, what stood there and what stands now."""
    before = _fields(d)
    yield
    after = _fields(d)
    changes = [{'where': list(k), 'before': before.get(k), 'after': after.get(k)} for k in dict.fromkeys([*before, *after])
               if before.get(k) != after.get(k)]
    if changes:
        log = d.setdefault('log', [])
        log.append({'n': len(log) + 1, 'by': ' '.join(str(by).split()), 'when': time.strftime('%Y-%m-%d %H:%M'), 'changes': changes})


def _fields(d):
    out = {}
    for name, p in d['panes'].items():
        for k, v in p['hand'].items():
            if k != 'marks':
                out[name, None, k] = dict(v)
                continue
            for mark, change in v.items():
                out |= {(name, mark, f): dict(w) if isinstance(w, dict) else w for f, w in change.items()}
    return out


def _at(d, where):
    name, mark, k = where
    hand = d['panes'].get(name, {}).get('hand', {})
    return (hand if mark is None else hand.get('marks', {}).get(mark, {})).get(k)


def _put(d, where, v):
    name, mark, k = where
    p = d['panes'].setdefault(name, {'code': None, 'hand': {}})
    hand = p['hand'] if mark is None else p['hand'].setdefault('marks', {}).setdefault(mark, {})
    if v is None:
        hand.pop(k, None)
    else:
        hand[k] = v
    if mark is not None and not hand:
        p['hand']['marks'].pop(mark)
    if not p['hand'].get('marks', True):
        p['hand'].pop('marks')
    if p['code'] is None and not p['hand']:         # words of a hand's own, and the hand took them back
        d['panes'].pop(name)


def _step(s):
    """What one step did, in a few words."""
    out = {}
    for c in s['changes']:
        name, mark, k = c['where']
        if k in ('over', 'kind') or k == 'source' and any(o['where'] == [name, mark, 'text'] for o in s['changes']):
            continue
        word = {'box': 'moved', 'at': 'its end moved', 'points': 'moved', 'off': 'taken away'}.get(k, f'its {k} changed')
        if c['after'] is None:
            word = f'let go of its {k}'
        elif k == 'text':
            word = f'now {textwrap.shorten(c["after"]["is"], 40, placeholder=" ...")!r}'
        out.setdefault(repr(name) + (f', {mark}' if mark else ''), []).append(word)
    return '; '.join(f'{n} {", ".join(w)}' for n, w in out.items())


def _short(what):
    if isinstance(what, (str, pathlib.Path)):
        return repr(pathlib.PurePath(what).name)
    return f'what you laid on it, {type(what).__name__},'


def _by(who, is_, over):
    return {'is': is_, 'by': who, 'over': over, 'when': time.strftime('%Y-%m-%d %H:%M')}


def _seal(code):
    return ph.digest(code)[:12]


def _shape(mark):
    """What a mark is, whatever it looks like: a hand's change stays with it when only its width or colour changed."""
    return ph.digest({k: mark.get(k) for k in ('mark', 'points', 'mask', 'at', 'text', 'box', 'of')})[:12]


def _marked(marks, hands):
    """A pen's marks with a hand's changes in them, and the changes that found no mark. One with a name keeps its change;
    one with only a number does if it is still what it was, or another of the same shape is."""
    out, aside, taken = dict(marks), {}, set()
    for key, change in hands.items():
        same = lambda n: n in marks and n not in taken and (marks[n].get('named') and n == key or _shape(marks[n]) == change.get('over'))
        hit = key if same(key) else next((n for n in marks if same(n)), None)
        if hit is None:
            aside[key] = change
            continue
        taken.add(hit)
        out[hit] = marks[hit] | {k: v['is'] for k, v in change.items() if k != 'over'}
        if out[hit]['mark'] == 'words':
            out[hit]['source'] = _sourced(marks[hit], change)
    return out, aside


def _hands(d, stands):
    """What a hand changed and what became of it, in sentences."""
    out, aside = [], []
    what = {'box': 'moved', 'at': 'its end moved', 'points': 'its points moved', 'size': 'its size changed', 'z': 'its depth changed',
            'colour': 'its colour changed', 'face': 'its type changed', 'length': 'its length changed'}
    for name, p in d['panes'].items():
        said = []
        code, now = p['code'] or {}, stands.get(name, {})
        for k, v in p['hand'].items():
            if k in ('marks', 'kind'):
                continue
            if k == 'source' and v.get('of', now.get('text')) != now.get('text'):
                said.append(f'its source, {v["is"]!r} by {v["by"]}, was said of {v["of"]!r} and is not said of these words')
                continue
            if k == 'source' and 'text' in p['hand']:
                continue
            word = f'retyped {v["is"]!r} for {v["over"]!r}' if k == 'text' and v['over'] is not None else \
                'taken away' if k == 'off' else 'written' if k == 'text' else what.get(k, f'its {k} changed')
            moved = p['code'] is not None and k != 'off' and code.get(k) != v['over']
            said.append(f'{word} by {v["by"]}' + (f' (the code has since said {code.get(k)!r})' if moved else ''))
        for key, change in p['hand'].get('marks', {}).items():
            lost = key in now.get('aside', {})
            each = {}                               # what each hand did to it
            for k, v in change.items():
                if k == 'over' or k == 'source' and 'text' in change:
                    continue
                each.setdefault(v['by'], []).append('taken away' if k == 'off' else f'retyped {v["is"]!r}' if k == 'text' else
                                                    what.get(k, f'its {k} changed'))
            words = ', '.join(f'{", ".join(w)} by {by}' for by, w in each.items())
            (aside if lost else said).append((f'{name!r}, ' if lost else '') + f'{key}: {words}')
        if said:
            why = 'no code and no words of a hand say what it is' if not now else '' if 'off' in p['hand'] else \
                'the code no longer names this pane' if now.get('off') == 'not named by the last run' else 'the code took it away' if now.get('off') else \
                f'it hangs on {now["on"]!r}, which is not on the page' if now.get('on') and stands.get(now['on'], {'off': True}).get('off') else ''
            out.append(f'A hand: {name!r} {"; ".join(said)}. ' + (f'It is kept, and not drawn: {why}.' if why else 'It stands.'))
    if aside:
        out.append('Set aside, for the code no longer draws what the hand changed: ' + '; '.join(aside)
                   + '. Give a mark a name=, and a hand\'s change stays with it.')
    return out


def _spoken(words):
    words = list(words)
    brief = lambda t: repr(textwrap.shorten(t, 40, placeholder=' ...'))
    few = lambda w: ', '.join(brief(t) for _, t, *_ in w[:6]) + (f' and {len(w) - 6} more' if len(w) > 6 else '')
    out = []
    for word, hit in (('Read off the picture by an agent, and checked by nobody', lambda s, hung: s == 'seen'),
                      ('Open, until somebody says', lambda s, hung: s == 'open'),
                      ('On the picture, and they say no source', lambda s, hung: s is None and hung),
                      ('They say no source, which only a title or a heading needs not', lambda s, hung: s is None and not hung)):
        w = [x for x in words if hit(x[2], x[3])]
        if w:
            out.append(f'{word}: {few(w)}.')
    for kind, before in (('record', 'From records'), ('given', 'Given')):
        w = [x for x in words if str(x[2]).startswith(kind + ':')]
        if w:
            who = 'by ' if kind == 'given' else ''
            out.append(f'{before}: ' + ', '.join(f'{brief(t)} ({who}{s.partition(": ")[2]})' for _, t, s, _ in w[:12]) + '.')
    return out


def _a(kind):
    return {'words': 'words', 'picture': 'a picture', 'pen': 'drawn by a pen', 'bar': 'a size bar', 'sources': 'the list of sources',
            'line': 'a line', 'area': 'an area', 'behind': 'a light under the pane'}[kind]

"""Open a photograph: `stack(name)`, `stacks()`, and what comes with `S`.

Where things lie. BENCH_STORE is a folder of your own (without it, one among the temporary files). In it
`stacks.json` says which photographs there are:

    {"stacks": {"green-scarab": {"renders": ["G:/masters/green-scarab"], "settings": "edits.json", "turn": 1}}}

`renders` are masters or folders that hold some; `settings` is the person's own Develop file for the photograph
(a copy); `presets` a copy of the person's export presets; `theirs` the picture its person already made; `master` the
one to begin with; `scale` a copy of the scale that Strehl keeps for the subject, as it was on the day of the copy, with
"master", the render that it was read for: nobody tells the bench when that changes. Everything a call keeps
goes to BENCH_STORE/photographs/<name>/. Nothing is ever written beside a master.
"""
import hashlib
import json
import os
import pathlib
import re
import sys
import threading
import time

import numpy as np
import tifffile

from . import _upright, closed
from .help import call

MASTER = 'Strehl scene-linear master'
_open = []                                          # the stack opened last: a bare function is looked at on it
_heard = []                                         # lists of whoever wants to know what is opened while a function runs


for _stream in (sys.stdout, sys.stderr):            # a plain Windows shell knows 256 signs; no other one may end a program
    if getattr(_stream, 'errors', None) == 'strict' and hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(errors='replace')


def home():
    return closed.home()


def read(path, otherwise=None):
    path = pathlib.Path(path)
    return json.loads(closed.patiently(lambda: path.read_text('utf-8'))) if path.is_file() else otherwise


def write(path, what):
    """Whole or not at all: a file that is half there is worse than none."""
    path = pathlib.Path(path)
    closed.folder(path.parent).mkdir(parents=True, exist_ok=True)
    part = path.with_name(f'{path.name}.{os.getpid()}-{threading.get_ident()}.part')
    try:
        part.write_text(json.dumps(what, indent=1, ensure_ascii=False), 'utf-8')
        closed.patiently(lambda: part.replace(path))
    finally:
        part.unlink(missing_ok=True)


# Names that mean something else to Windows than a folder.
_DEVICES = re.compile(r'(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?', re.I)


def folder_of(name):
    """The folder of a photograph's notes. Its name comes out of stacks.json, and the bench writes and deletes in it: so it must
    lie in the store, and belong to one photograph alone."""
    name = str(name)
    if not name or name.strip(' .') != name or re.search(r'[\\/:*?"<>|\x00-\x1f]', name) or _DEVICES.fullmatch(name):
        raise ValueError(f'the name {name!r} cannot name a folder: letters, figures, - and _ can. Change it in '
                         f'{home() / "stacks.json"}')
    root = home() / 'photographs'
    for other in root.iterdir() if root.is_dir() else ():
        if other.name != name and other.name.casefold() == name.casefold():
            raise ValueError(f'{name!r} and {other.name!r} differ in capitals alone, and Windows has the same folder for both. '
                             'Give one of them another name')
    return closed.folder(root / name)                   # a folder of the store may be a link to anywhere


def digest(*what):
    """A short name for any mixture of bytes, text, numbers, lists and dicts."""
    h = hashlib.sha256()
    for w in what:
        h.update(w if isinstance(w, bytes) else json.dumps(w, sort_keys=True, default=str).encode())
        h.update(b'\0')
    return h.hexdigest()[:20]


def fingerprint(path):
    """The SHA-256 of a file, read once for each size and time of change."""
    path = pathlib.Path(path).resolve()
    s = path.stat()
    note = home() / 'known' / (digest(str(path), s.st_size, s.st_mtime_ns) + '.json')
    known = read(note)
    if known is None:
        known = closed.sha(path)
        write(note, known)
    return known


def age(when):
    s = max(0, time.time() - when)
    for n, word in ((86400, 'day'), (3600, 'hour'), (60, 'minute')):
        if s >= n:
            return f'{s / n:.0f} {word}{"s" if round(s / n) != 1 else ""} old'
    return 'just made'


def is_master(path):
    try:
        with tifffile.TiffFile(path) as t:
            tag = t.pages[0].tags.get('ImageDescription')
            return bool(tag) and str(tag.value).startswith(MASTER)
    except (OSError, ValueError, tifffile.TiffFileError):
        return False


def opened(path):
    """Any TIFF's pixels, from disk without reading them all where that can be done."""
    try:
        return tifffile.memmap(path, mode='r')
    except ValueError:
        return tifffile.imread(path)


@call
def stacks():
    """Lists the photographs that this bench knows, by name.

    When: What is there to work on?
    Changes: nothing. It never asks.
    Group: Beside the calls
    Asked as: list, which photographs, which captures, which animals, names, what is there, library
    Arguments: none.
    Example:
        stacks()
    Gives: a list of names for stack(name).
    Costs: nothing.
    Cannot: find a capture by itself. They stand in stacks.json in the bench's folder, BENCH_STORE:
        {"stacks": {"green-scarab": {"renders": ["a folder of masters"], "settings": "edits.json"}}}.
        stack also takes the path of a master.
    Near: stack
    """
    return sorted(read(home() / 'stacks.json', {}).get('stacks', {}))


@call
def stack(which, *, name=None, author=None, master=None):
    """Opens a photograph by its name and prints what is there.

    When: I have a merged beetle and want to work on its picture.
    Changes: nothing of the photograph, and nothing is written beside a master. It keeps a folder of notes for each
        photograph, photographs/<name> in BENCH_STORE. Delete that, and its kept pictures, masks, hunts and offers
        are gone. Opened by a path, its name is the file's and a code of that path, so that two files called alike
        never share a folder. A name in stacks.json that cannot be a folder's, or that differs from another's in capitals
        alone, is refused, and so is a store inside a capture. A file that is moved, or whose folder is renamed, begins
        a new one, without its frame, masks and offers: they stay in the old folder. Name it in stacks.json before you draw. It never asks.
    Group: Open a photograph
    Asked as: open, begin, start, photograph, folder, take over, crop, straighten, frame, which way is up, address,
        coordinates, yesterday, last night
    Arguments:
        which (one of stacks(), a path, or a list of them): the path of a master, or of a folder with masters. 'made' is a small
            shell that a program drew; 'made with settings' is one with a settings file beside it, and 'made crossed'
            the same shell under a crossed polariser. A list, as ['harsh', 'crossed'], is several captures of one
            subject that did not move: S is the first in all, its settings too, and S.passes[1] the other, to be laid on it.
        name (a word): for such a list, the name of the notes that the bench keeps of the pair.
        author (a name): signs masks, kept pictures, files and offers. Without it BENCH_AUTHOR, or else 'agent'.
        master (a render's name): the one to work on, as renders(S) prints it. It is remembered, as
            S.master = 'name' is: the next session begins with it.
    Example:
        S = stack('made')
        S.frame = dict(crop=(60, 60, 480, 780), margin=20)      # one cut for every version
        x, y = S.where('frame', 100, 100)                # a place of the finished picture, in the master
        S.frame = None                                   # the whole again
        S
    Gives: a photograph: .master, .renders, .size, .turn, .frame, .settings, .scale, .where(file, x, y), .hunts. help(S) says
        what each is. A place is x, y in the upright, full-size master; an array is a[y, x]. It prints the names of
        the pictures that were kept, and how many offers are open. .history() is there where a history is kept.
    Costs: reading some small files. 'made' is drawn at its first call.
    Cannot: tell you that another agent set S.frame, S.turn, S.scale or S.master anew: they carry no name, the last one
        counts for everybody, and no call brings the one before it back. renders(S) says which master it is.
        Open a capture that was never merged: window(folder, at=(x, y)) opens a place of one. It knows no history
        of steps, only the pictures, masks, hunts and offers that were kept here.
    Near: renders, look, stacks
    """
    if isinstance(which, (list, tuple)):
        S = _several([str(w) for w in which], name, author)
    elif name is not None:
        raise TypeError("name= is for several captures: stack(['harsh', 'crossed'], name='two lights'). One has its own name")
    else:
        S = Stack(*_named(which), author)
    if master:
        S.master = master
    _open[:] = [S]
    for heard in _heard:
        heard.append(S)
    print(S)
    return S


def _several(names, name, author):
    if len(names) < 2 or len(set(names)) < len(names):
        raise ValueError('several captures are two or more different ones: stack([\'harsh\', \'crossed\'], name=\'two lights\')')
    each = [Stack(*_named(n), author) for n in names]
    S = Stack(re.sub(r'[^\w -]+', '-', name or ' on '.join(q.name for q in reversed(each))), each[0].entry, author)
    if S.name in [q.name for q in each] or S.name in read(home() / 'stacks.json', {}).get('stacks', {}):
        raise ValueError(f'{S.name!r} is the name of one photograph already. Give the pair another with name=')
    S.remember(**{k: v for k, v in each[0].state.items() if k in ('master', 'turn', 'frame')} | S.state)
    S = Stack(S.name, S.entry, author)
    S._passes = each
    for other in each[1:]:
        other._lies_on = S
    return S


def _named(name):
    """A photograph's name and its lines in stacks.json."""
    known = read(home() / 'stacks.json', {}).get('stacks', {})
    if str(name) in known:
        entry = known[str(name)]
    elif pathlib.Path(name).exists():
        from .arrays import stands
        path, up = pathlib.Path(name).resolve(), stands(name)
        entry, name = {'renders': [str(name)]}, f"{re.sub(r'[^\w-]+', '-', path.stem)}-{digest(os.path.normcase(path))[:8]}"
        entry |= up
    elif name == 'made':
        from .small import made
        entry = made(home() / 'made')
    elif name == 'made with settings':
        from .small import made_with_settings
        entry = made_with_settings(home() / 'made-with-settings', home() / 'made')
    elif name == 'made crossed':
        from .small import made_crossed
        entry = made_crossed(home() / 'made-crossed')
    else:
        near = ', '.join(sorted(known)) or 'none yet'
        raise LookupError(f'no photograph called {name!r}. There are: {near}. A path to a master works too; '
                          f'or add it to {home() / "stacks.json"}.')
    return str(name), entry


def current():
    if not _open:
        raise LookupError("no photograph is open. Begin with S = stack('name'); stacks() lists them.")
    return _open[-1]


class Stack:
    """A photograph: its masters, its person's settings, the pictures made of it here. `name`, `author`, who signs;
    `renders`, the files of its masters; `folder`, where the bench keeps its notes; `entry`, its lines in stacks.json;
    `lying`, width and height of the master's file as it lies; `description`, what Strehl wrote in that file."""

    _called = 'photograph'                             # help(S) calls it so
    _passes = _lies_on = None                         # `_on` is the history's: the version that S goes on from

    def __init__(self, name, entry, author=None):
        self.name, self.entry = name, entry
        self.author = author or os.environ.get('BENCH_AUTHOR') or 'agent'
        if ' '.join(str(self.author).split()).casefold() in ('person', 'the person', 'its person', 'my person', 'strehl'):
            raise ValueError(f'{self.author!r} is how the bench speaks of somebody else: sign with a name of your own')
        self.folder = folder_of(name)
        self.renders = _masters(entry.get('renders', []))
        if not self.renders:
            shots = [p for p in map(pathlib.Path, [*(entry.get('renders') or []), *filter(None, [entry.get('path')])])
                     if p.is_dir() and any(q.name == 'events.jsonl' or re.search(r'\.(arw|dng)(\.straw)?$', q.name, re.I) for q in p.iterdir())]
            raise LookupError(f'{name}: no master among {entry.get("renders") or "its files, for none is named"}' + (
                '. There are shots that nobody has merged. peek(folder) looks at them before a long capture, and window(folder, '
                'at=(x, y)) merges them and opens one place. ask and offer need a photograph that has a master: until there is '
                'one, write your questions to your person yourself' if shots else ''))
        self.folder.mkdir(parents=True, exist_ok=True)
        kept = self.state.get('master') or entry.get('master')
        self._master = self._find(kept) if kept else max(self.renders, key=lambda p: p.stat().st_mtime)
        self._begun = 'chosen before' if self.state.get('master') else 'named for it' if kept else 'the newest'
        with tifffile.TiffFile(self._master) as t:
            page = t.pages[0]
            self.lying = (page.imagewidth, page.imagelength)
            self.description = page.tags['ImageDescription'].value

    @property
    def marks(self):
        """The words that its pictures carry where its master is no camera's; empty for a camera's."""
        from .arrays import of_master
        return of_master(self._master, self.description)

    # ---- what is remembered ----

    @property
    def state(self):
        """What the bench keeps about it, from disk."""
        return read(self.folder / 'state.json', {})

    def remember(self, **what):
        """Keep something in `state`. A dict goes in beside what others keep under the same word; anything else takes its place."""
        with closed.alone(self.folder / 'state.json'):
            now = self.state
            for kind in ('pictures', 'masks'):
                for name in what.get(kind, {}):
                    self.may_keep(kind, name)
            write(self.folder / 'state.json', now | {
                k: now.get(k, {}) | v if k in ('pictures', 'masks') else v for k, v in what.items()})

    def may_keep(self, kind, name):
        """Refuse a name of 'pictures' or 'masks' that somebody else keeps: his would be gone, and no call brings it back."""
        whose = self.state.get(kind, {}).get(name, {}).get('author')
        if whose not in (None, self.author):
            raise ValueError(f'{name!r} was kept by {whose}, and you sign as {self.author}. Nothing was kept: take another name')

    # ---- which master ----

    def _find(self, name):
        path = pathlib.Path(name)
        hits = [p for p in self.renders if p == path or str(name) in (p.stem, p.parent.name, label(p, self))]
        if len(hits) != 1:
            raise LookupError(f'{name!r} names {len(hits)} of the renders: '
                              + ', '.join(label(p, self) for p in self.renders))
        return hits[0]

    @property
    def master(self):
        """The merge that everything here is made from. Set it by a name that `renders(S)` prints."""
        return self._master

    @master.setter
    def master(self, name):
        path = self._find(name)
        self.remember(master=str(path))
        passes, on = self._passes, self._lies_on
        self.__init__(self.name, self.entry, self.author)
        self._passes, self._lies_on = passes, on

    def history(self, everything=False):
        """Who did what to its settings and why, what was tried and dropped, what is held, and what stands now: the last 40 lines, or
        all with True. Only where its history is kept, with STREHL_EDIT_HISTORY=on."""
        from .history import Kept
        return Kept.history(self, everything)

    def steps(self, show='did', merges=()):
        """The steps that are on, in order, each with the picture .before and .after it. compose(S, 'how it was made', S.steps()) lays each as a
        sheet. python scripts/bench steps is its page."""
        from .history import steps
        return steps(self, show=show, merges=merges)

    @property
    def passes(self):
        """The captures of `stack(['harsh', 'crossed'])`: `S.passes[1]` is the other, a photograph of its own, with its own settings
        and master. Of one capture alone it holds that one."""
        return list(self._passes or [self])

    @property
    def fit(self):
        """How another pass lies on the first, measured at its first use; None for a photograph that is laid on nothing."""
        from .passes import fit
        return fit(self._lies_on, self) if self._lies_on is not None else None

    @property
    def light(self):
        """The master, upright: linear light, float32 [y, x, red green blue], 1.0 the sensor's white."""
        return np.rot90(opened(self._master), self.turn)

    # ---- addresses ----

    @property
    def turn(self):
        """Quarter turns to the left that stand the master upright."""
        known = self.state.get('turn', self.entry.get('turn'))
        return known if known is not None else (1 if self.lying[0] > self.lying[1] and not self.marks else 0)          # arrays stand as they are given

    @turn.setter
    def turn(self, quarters):
        self.remember(turn=int(quarters) % 4)

    @property
    def upright(self):
        """'given' or 'guessed'."""
        return 'given' if self.state.get('turn', self.entry.get('turn')) is not None or self.marks else 'guessed'

    @property
    def size(self):
        """Width and height of the upright master."""
        return self.lying[::-1] if self.turn % 2 else self.lying

    def lies(self, rect):
        """An upright rectangle x, y, width, height in the file as it lies."""
        return _upright(rect, self.size, -self.turn)

    @property
    def frame(self):
        """How the finished picture is cut: `S.frame = dict(turn=1.5, crop=(x, y, w, h), margin=200)`.

        `crop` a rectangle of the upright master (or a mask: the box round it); `margin` in pixels round the
        crop, black where the photograph ends; `turn` in degrees, clockwise, about the middle of the crop: 90
        lays a high crop on its side, 1.5 straightens. The same for every version and page. No address moves
        with it. `S.frame = None` takes it off."""
        f = self.state.get('frame')
        return f and Frame(self, **f)

    @frame.setter
    def frame(self, what):
        if what is None:
            self.remember(frame=None)
            return
        what = dict(what)
        unknown = set(what) - {'turn', 'crop', 'margin'}
        if unknown:
            raise TypeError(f'S.frame has turn=, crop= and margin=, no {", ".join(sorted(unknown))}=')
        crop = what.get('crop')
        if isinstance(crop, np.ndarray):
            ys, xs = np.nonzero(np.asarray(crop) > 0)
            step = self.size[0] / crop.shape[1]
            crop = [xs.min() * step, ys.min() * step, (np.ptp(xs) + 1) * step, (np.ptp(ys) + 1) * step]
        w, h = self.size
        x, y, cw, ch = (int(round(v)) for v in crop) if crop is not None else (0, 0, w, h)
        if cw < 1 or ch < 1 or x >= w or y >= h or x + cw <= 0 or y + ch <= 0:
            raise ValueError(f'the crop {x, y, cw, ch} shows nothing of a picture of {w} x {h}')
        self.remember(frame={'turn': float(what.get('turn') or 0), 'crop': [x, y, cw, ch],
                             'margin': int(what.get('margin') or 0)})

    def where(self, picture, x, y):
        """The master's address of a place read off a finished picture: a file that `develop` wrote here, a
        picture of this photograph under its frame, or 'frame'."""
        frame = self.frame
        size = None
        if isinstance(picture, (str, pathlib.Path)) and str(picture) != 'frame':
            note = read(home() / 'files' / (fingerprint(picture) + '.json'))
            if note is None or note['stack'] != self.name:
                raise LookupError(f'{picture} was not written by develop from {self.name}, so nobody knows its '
                                  'frame. A place in it cannot be turned into the master\'s.')
            frame, size = note['frame'] and Frame(self, **note['frame']), note['size']
        frame = frame or Frame(self)
        if size:
            x, y = x * frame.size[0] / size[0], y * frame.size[1] / size[1]
        return tuple(int(np.floor(v)) for v in frame.master(x + .5, y + .5))

    # ---- how large ----

    @property
    def scale(self):
        """Micrometres a pixel of the master, and how that is known; None where nobody knows. `S.scale = 4.1` keeps one here, as
        does dict(um_per_px=4.1, slide='stage micrometre') or dict(magnification=2, pitch_um=3.76). From a photograph T of a slide,
        taken with the lens as it stood for this animal, it is measured: dict(slide='stage micrometre', of=T, line=((x, y), (x,
        y)), every=100) finds the rulings, 100 µm apart, that a line crosses. That
        they are 100 µm apart is believed. Its error is what the spread of the rulings tells, and can be too small: with the first and
        the last ruling of a drawn slide 1.9 px off it said 0.11 in 100, and 0.15 was true. Two that you read,
        dict(slide=..., between=((x, y), (x, y)), um=1000), or any other number that you type, are called given, never measured. A scale is said of one master: another one,
        also of this photograph, has none until you say it again. `scale` in stacks.json is a copy, of the day it was made, of the one
        that Strehl keeps for the subject, and names its master, "master": as renders(S) prints it."""
        from . import scale
        return scale.of(self)

    @scale.setter
    def scale(self, what):
        from .scale import Scale
        self.remember(scale=None if what is None else Scale.of(what, self.author, S=self).note())

    # ---- its person's settings ----

    @property
    def settings(self):
        """The person's own Develop settings for this photograph, or Strehl's plain ones."""
        path = self.settings_file
        return read(path) if path else {'version': 1}

    @property
    def settings_file(self):
        """Where they lie, or None."""
        path = self.entry.get('settings')
        if path is None:
            return None
        path = home() / path                        # a full path stays what it is
        if not path.is_file():
            raise FileNotFoundError(f'the settings of {self.name} are not at {path}')
        return path

    @property
    def hunts(self):
        """The hunts of this photograph, the oldest first: `S.hunts[-1].score(found)`."""
        from .hunt import Hunt, _key
        return [Hunt(p) for p in sorted((self.folder / 'hunts').glob('*/')) if _key(p).is_file()]

    def __repr__(self):
        w, h = self.size
        lines = [f'{self.name}: {w} x {h} upright ({self.upright}), {len(self.renders)} render'
                 f'{"s" if len(self.renders) > 1 else ""}. It begins with {label(self._master, self)!r}, '
                 f'{self._begun}, {age(self._master.stat().st_mtime)}.']
        if len(self.renders) > 1:
            lines.append('  renders(S) shows them side by side and what each was made from. Do that first.')
        if self.marks:
            from .arrays import smoothed_in
            lines += [f'  THIS IS NO CAMERA\'S PICTURE: {m}.' for m in self.marks] + [f'  {t}.' for t in smoothed_in(self._master)]
        if self.upright == 'guessed':
            lines.append('  Which way is up was guessed; S.turn = 0, 1, 2 or 3 quarter turns to the left mends it.')
        lines.append('  Settings: ' + ("its person's own" if self.entry.get('settings') else
                                       "Strehl's plain ones; none of a person's are known here") + '.')
        if len(self.passes) > 1:
            lines.append(f'  Passes: {", ".join(q.name for q in self.passes[1:])} lies on it, S.passes[1] and on. '
                         'S.passes[1].fit says how, measured at its first use.')
        f = self.frame
        if f:
            lines.append(f'  Frame: {f}')
        named = self.state.get('pictures', {})
        if named:
            lines.append('  Pictures kept by name: ' + ', '.join(named))
        if self.entry.get('theirs'):
            lines.append("  Its person already made a picture: look('theirs')")
        from .offer import rows
        waiting = [r for r in rows(self) if r.open]
        if waiting:
            lines.append(f'  {len(waiting)} question{"s" if len(waiting) > 1 else ""} open: asks(S)')
        return '\n'.join(lines)


class Frame:
    """The turn, crop and margin of a finished picture, over the master's addresses. `size` is the finished
    picture's; `rect` what it takes from the upright master; `note` a dict that makes it again."""

    def __init__(self, S, turn=0.0, crop=None, margin=0):
        self.S, self.turn, self.margin = S, float(turn), int(margin)
        self.crop = tuple(crop or (0, 0, *S.size))

    @property
    def size(self):
        w, h = self.rect[2:]
        return (h, w) if self._quarters() % 2 else (w, h)

    @property
    def rect(self):
        x, y, w, h = self.crop
        m = self.margin
        return x - m, y - m, w + 2 * m, h + 2 * m

    def _quarters(self):
        return round(self.turn / 90)

    def _middle(self):
        x, y, w, h = self.rect
        return x + w / 2, y + h / 2

    def master(self, x, y):
        """A point of the finished picture, in the master."""
        (cx, cy), (w, h) = self._middle(), self.size
        t = np.radians(self.turn)
        dx, dy = x - w / 2, y - h / 2
        return cx + np.cos(t) * dx + np.sin(t) * dy, cy - np.sin(t) * dx + np.cos(t) * dy

    def finished(self, x, y):
        """A point of the master, in the finished picture."""
        (cx, cy), (w, h) = self._middle(), self.size
        t = np.radians(self.turn)
        dx, dy = x - cx, y - cy
        return w / 2 + np.cos(t) * dx - np.sin(t) * dy, h / 2 + np.sin(t) * dx + np.cos(t) * dy

    def note(self):
        return {'turn': self.turn, 'crop': list(self.crop), 'margin': self.margin}

    def plate(self):
        """What `strehl develop` reads: the frame in fractions of the file as it lies."""
        S = self.S
        x, y, w, h = S.lies(self.rect)
        W, H = S.lying
        return {'min': [x / W, y / H], 'max': [(x + w) / W, (y + h) / H],
                'angle_deg': 90.0 * self._quarters() - self.turn, 'turns': (self._quarters() - S.turn) % 4}

    def __repr__(self):
        w, h = self.size
        return (f'{w} x {h}: the master from {self.crop[0]}, {self.crop[1]} on, {self.crop[2]} x {self.crop[3]}, '
                f'margin {self.margin}' + (f', turned {self.turn:g} degrees clockwise' if self.turn else ''))


def _masters(places):
    found = []
    for place in places:
        place = pathlib.Path(place)
        if place.is_file():
            found.append(place)
        elif place.is_dir():
            found += sorted(p for q in ('*.tif*', '*/*.tif*') for p in place.glob(q))
    seen, out = set(), []
    for p in found:
        if p.resolve() not in seen and is_master(p):
            seen.add(p.resolve())
            out.append(p)
    return out


def called(S):
    """The master of a photograph as a sentence names it: a stack from arrays is called one wherever its picture is spoken of."""
    return label(S.master, S) + (f' ({", ".join(S.marks)})' if S.marks else '')


def label(path, S):
    """A render's name: its file's, or its folder's where the files are all called alike."""
    path = pathlib.Path(path)
    alike = sum(p.stem == path.stem for p in S.renders) > 1 or path.stem == 'master'
    if not alike:
        return path.stem
    same = sum(p.parent.name == path.parent.name for p in S.renders) > 1
    return f'{path.parent.parent.name}/{path.parent.name}' if same else path.parent.name

"""Strehl's own Develop, as a call; and pictures that know what made them."""
import atexit
import copy
import itertools
import json
import os
import pathlib
import re
import shutil
import tempfile
import time

import cv2
import numpy as np
import tifffile

from . import _environment, _program, pace
from . import photograph as ph
from .place import Code

HALO = 192                                          # Develop reads this far round a pixel, at most (glints: 96)
SIDE = {'relief': ('strehl-relief.json', '.relief'), 'plate': ('strehl-plate.json', '.plate'),
        'ground_spots': ('strehl-ground-spots.json', '.ground-spots'), 'key_areas': ('strehl-key-areas.json', '.key-areas')}
SLIDERS = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'vibrance', 'saturation', 'temperature', 'tint')
_count = itertools.count()
_scratch = {}


def develop(S, settings=None, *, name=None, out=None, layers=True, version=None, like=None, size=None, hdr=False,
            quality=None, frame=None, after=None, inside=None, margin=None, handles=None, strength=1.0):
    """Makes the picture from a master as Strehl's Develop does, and writes the file.

    When: I want the finished picture, a little brighter, as a file.
    Changes:
        - without name= and out= nothing. It never asks.
        - name= keeps a picture under that name, and out= writes a new file. An old file is never written over.
    Group: Change the picture
    Asked as: export, write, save, file, tiff, jpeg, png, avif, hdr, print, sliders, brightness, brighter, darker,
        contrast, tone, curve, exposure, colour, saturation, plain picture, finished, black ground
    Arguments:
        S (a photograph, a picture or a function): with a function Develop takes the light that it gives; see look.
        settings (a dict, or a Develop file): what differs from its person's own settings. Sliders by their names in
            Develop, {'exposure': 0.5, 'shadows': 20}: exposure in stops, the others -100 to 100. Also 'relief' 0 to
            1.25, and 'ground', 'black' or 'as shot'. A file is taken whole.
        name (a word): keeps the picture under it, for look, offer and the next agent.
        out (a new file): .tiff and .png with 16 bits, .jpg with 8, .avif with 10. Cut by S.frame.
        layers (True or False): taken, and changes nothing yet, for no layer can be kept yet.
        version (a kept name): that picture, instead of settings. 'theirs' is the one its person made.
        like (a photograph): whose settings a function goes through. Without it the one opened last.
        size (pixels): the long edge of the file. Without it full size.
        hdr (True or False): an .avif for a bright screen.
        quality (1 to 100): of .jpg and .avif. Without it Strehl's own.
        frame (x, y, width, height in pixels): cuts this one file so, and leaves S.frame alone.
        after, inside, margin, handles, strength (as in look): for a function.
    Example:
        import tempfile
        S = stack('made')
        bright = develop(S, {'exposure': 0.7}, name='bright')
        file = develop(S, version='bright', out=tempfile.mkdtemp() + '/bright.tiff').file
        print(S.where(file, 10, 10))                     # a place of the file, in the master
        look([S, bright], at='whole')
    Gives: a picture, for look, offer and develop. Nothing is made before somebody looks or writes. .said is what made
        it; .file, where it was written; .whole(), its pixels, [y, x, 3], 0 to 65535.
    Costs:
        - nothing before somebody looks.
        - a whole picture of 60 million pixels takes about 2 GB of memory and 0.4 GB of disk. The bench keeps 12 GB
          of them (BENCH_KEEP_GB) and drops the oldest that has no name.
    Cannot: retouch, or draw. What the sliders cannot do, a function of yours can: look(function).
    Not yet:
        fit: moving the sliders towards another picture. Set them by eye, with look(picture, beside=other).
        paper: a page in millimetres. size= takes pixels: millimetres / 25.4 * dots an inch.
    Near: look, offer, renders
    """
    del layers
    if version is not None:
        if settings is not None:
            raise TypeError('develop takes settings or version=, not both')
        picture = named(S, version)
    elif isinstance(S, (Picture, Finished)):
        picture = S
    elif isinstance(S, ph.Stack):
        picture = Picture(S, settings)
    elif callable(S):
        stack = like or ph.current()
        picture = Picture(stack, settings, Code(stack, S, after=after, inside=inside, margin=margin, handles=handles,
                                                strength=strength))
    else:
        raise TypeError(f'develop takes a photograph, one of its pictures or a function, not {type(S).__name__}')
    if name:
        picture.keep(name)
    if out:
        picture.write(out, size=size, hdr=hdr, quality=quality, frame=frame)
    elif size or hdr or quality or frame:
        raise TypeError('size=, hdr=, quality= and frame= belong to a file: name it with out=')
    return picture


def plain(S):
    """What everything else has to beat."""
    return Picture(S)


def named(S, name):
    kept = S.state.get('pictures', {})
    if name in kept:
        note = kept[name]
        if note.get('code'):
            whole = S.folder / 'pictures' / note['key'] / 'whole.tiff'
            if not whole.is_file():
                raise LookupError(f'the picture {name!r} came from code that is not running now, and its pixels are gone')
            p = Finished(whole, S, name=name, whole=True)
            p.said = note['said']
            return p
        p = Picture(S, note['settings'], master=note['master'], full=True)
        p.name, p.asked = name, note.get('asked')
        return p
    if name == 'plain':
        return plain(S)
    if name == 'theirs' and S.entry.get('theirs'):
        what = S.entry['theirs']
        what = what if isinstance(what, dict) else {'file': what}
        return Finished(what['file'], S, name='theirs', corner=what.get('corner'))
    have = ', '.join(['plain', *kept, *(['theirs'] if S.entry.get('theirs') else [])])
    raise LookupError(f'{S.name} has no picture called {name!r}. It has {have}.')


# ---- settings ----

def persons(S):
    """The person's settings with the files beside them, and the frame they hold, which goes to S.frame."""
    file = S.settings_file
    full = {'version': 1, **copy.deepcopy(S.settings)}
    if file:
        full |= _beside(file)
    crop, plate = full.pop('crop', None), full.pop('plate', None)
    if (crop or plate) and 'frame' not in S.state:
        p = {'angle_deg': 0.0, 'turns': 0, **(plate or crop)}
        W, H = S.lying
        cx, cy = ((p['min'][i] + p['max'][i]) / 2 * (W, H)[i] for i in (0, 1))
        w, h = ((p['max'][i] - p['min'][i]) * (W, H)[i] for i in (0, 1))
        from . import _upright
        up = _upright((round(cx - w / 2), round(cy - h / 2), round(w), round(h)), S.lying, S.turn)
        S.frame = {'crop': up, 'turn': -p['angle_deg'] + 90 * ((p['turns'] + S.turn) % 4)}
        print(f"  frame: taken from its person's settings, {S.frame}")
    return full


def _beside(file):
    """Relief, dots and areas lie in files of their own beside a Develop file."""
    found = {}
    stem = file.name.removesuffix('.strehl-edits.json') if file.name.endswith('.strehl-edits.json') else None
    for name, (long, short) in SIDE.items():
        path = file.with_name(f'{stem}.{long}') if stem else file.with_suffix(short)
        what = ph.read(path)
        if what is not None:
            found[name] = what['relief'] if name == 'relief' else what['plate'] if name == 'plate' else what
    return found


def _mixed(S, settings):
    """The whole settings that a call means."""
    if settings is None:
        return persons(S)
    if isinstance(settings, (str, pathlib.Path)):
        file = pathlib.Path(settings)
        if not file.is_file():
            raise FileNotFoundError(f'{file}: no such Develop file')
        full = {'version': 1, **ph.read(file), **_beside(file)}
        full.pop('plate', None), full.pop('crop', None)
        return full
    full = persons(S)
    settings = copy.deepcopy(dict(settings))
    ground = settings.pop('ground', None)
    if ground not in (None, 'black', 'as shot'):
        raise ValueError("'ground' is 'black' or 'as shot'")
    if ground == 'as shot':
        full.pop('backdrop', None)
        full['ground_key_seeded'] = True            # taken off, and not to be laid on again
    elif ground == 'black':
        full['ground_key_seeded'] = False
        full.pop('backdrop', None)
    for k, v in settings.items():
        if k in SLIDERS:
            full.setdefault('global', {})[k] = v
        elif k == 'global':
            full.setdefault('global', {}).update(v)
        elif k in ('relief', 'ground_spots', 'key_areas', 'glints', 'heals', 'regions', 'spatial', 'backdrop',
                   'ground_key_seeded', 'version', 'hdr', 'layers_order', 'scale_bar'):
            full[k] = v
        else:
            raise TypeError(f'Develop has no setting {k!r}. Sliders: {", ".join(SLIDERS)}, relief, glints, ground. '
                            'The place of a crop is S.frame.')
    return full


# ---- running Strehl ----

def _strehl(S, master, out, settings, plate, extra=(), limit=None, seed=False, heavy=None):
    """One run of `strehl develop`. Nothing of this PC's owner is read: settings folder and cache are empty ones."""
    work = pathlib.Path(tempfile.mkdtemp(prefix='develop-', dir=_folder(ph.home() / 'tmp')))
    try:
        recipe = {k: v for k, v in settings.items() if k not in SIDE}
        (work / 'r.json').write_text(json.dumps(recipe), 'utf-8')
        sides = {'plate': {'format': 1, 'plate': plate}}
        if settings.get('relief'):
            sides['relief'] = {'format': 1, 'relief': settings['relief']}
        sides |= {k: settings[k] for k in ('ground_spots', 'key_areas') if settings.get(k)}
        for k, what in sides.items():
            (work / ('r' + SIDE[k][1])).write_text(json.dumps(what), 'utf-8')
        switches = {'STREHL_COLOUR_LIMIT': ','.join(f'{k}={v}' for k, v in limit.items()) if limit else 'say'}
        return pace.run([_program(None), 'develop', master, '--recipe', work / 'r.json', '--side-files',
                         *(['--seed-ground-key'] if seed else []), '--out', out, *extra],
                        _environment(work, switches), work / 'log.txt', heavy=heavy)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _weight(S):
    """Whether a whole picture of this size takes the PC's one lock: up to 8 million pixels it does not."""
    return 'a whole picture' if S.lying[0] * S.lying[1] > 8e6 else None


def _folder(path):
    path.mkdir(parents=True, exist_ok=True)
    return path


def _patched(S, code, rect):
    """A copy of the master with the code's light at one place. One copy a process; the old place is put back."""
    known = _scratch.get(S.master)
    if known is None:
        room = _folder(ph.home() / 'tmp')
        for old in room.glob('master-*.tiff'):      # left by a process that is gone
            if not _alive(old):
                old.unlink(missing_ok=True)
        path = room / f'master-{os.getpid()}-{next(_count)}.tiff'
        need = S.master.stat().st_size
        if shutil.disk_usage(room).free < 4 * need:
            raise OSError(f'{room} has too little room: {need / 1e9:.1f} GB are needed, and as much again to spare')
        shutil.copyfile(S.master, path)
        atexit.register(lambda: path.unlink(missing_ok=True))
        known = _scratch[S.master] = [path, None]
    path, before = known
    image = tifffile.memmap(path, mode='r+')
    try:
        if before:
            (x, y, w, h), values = before
            image[y:y + h, x:x + w] = values
            known[1] = None
        x, y, w, h = S.lies(rect)
        known[1] = ((x, y, w, h), np.array(image[y:y + h, x:x + w]))
        image[y:y + h, x:x + w] = np.rot90(code.run(rect), -S.turn)
        image.flush()
    finally:
        del image
    return path


def _alive(path):
    import psutil
    pid = path.stem.split('-')[1]
    return pid.isdigit() and psutil.pid_exists(int(pid))


# ---- pictures ----

class Picture:
    """One picture of a photograph: its master, its settings, perhaps your code. Made only where it is looked at."""

    kind = 'true'

    def __init__(self, S, settings=None, code=None, *, master=None, full=False):
        self.S, self.code = S, code
        if master and str(S.master) != master:
            self.S = S = ph.Stack(S.name, S.entry, S.author)
            S._master = S._find(master)
        self.asked = dict(settings) if isinstance(settings, dict) and not full else settings and not full and str(settings)
        self.settings = copy.deepcopy(settings) if full else _mixed(S, settings)
        self.name = code.name if code else 'plain' if settings is None else 'settings'
        self.made = time.time()
        self.program = ph.fingerprint(_program(None))
        self._resolved = None
        self.key = ph.digest(self.program, ph.fingerprint(S.master), S.turn, self.settings, code and code.key)
        self.folder = S.folder / 'pictures' / self.key
        if code and code.after:
            code._source = _Under(Picture(S, self.settings, full=True))

    # What Strehl works out by itself, from the whole picture and once for all: the ground key, and the edge of pure
    # colour. Both are read off the untouched master, for a place and for the whole alike.

    def _known(self):
        if self._resolved is None:
            self._resolved = ph.read(self._note())
        return self._resolved

    def _note(self):
        return self.S.folder / 'settled' / (ph.digest(self.program, ph.fingerprint(self.S.master), self.settings) + '.json')

    def _run(self, out, rect=None, master=None, extra=(), heavy=None, frame=None):
        S = self.S
        plate = (frame or ph.Frame(S, crop=rect)).plate()
        known = self._known()
        if known is None:
            said = _strehl(S, S.master if master is None else master, out, self.settings, plate, extra, seed=True, heavy=heavy)
            with tifffile.TiffFile(out) as t:
                text = t.pages[0].tags['ImageDescription'].value
            recipe, _ = json.JSONDecoder().raw_decode(text[text.index('recipe: ') + 8:])
            recipe |= {k: self.settings[k] for k in ('relief', 'ground_spots', 'key_areas') if self.settings.get(k)}
            limits = dict(re.findall(r'^colour limit    : ([\w-]+)=\S+ \(([0-9a-f]{8})\)', said, re.M))
            self._resolved = {'settings': recipe, 'limit': limits}
            ph.write(self._note(), self._resolved)
            return said
        return _strehl(S, S.master if master is None else master, out, known['settings'], plate, extra,
                       limit=known['limit'] or None, heavy=heavy)

    def recipe(self):
        """The settings as Strehl settled them, with the ground key that it measured."""
        if self._known() is None:
            out = _folder(self.folder) / f'{next(_count)}-{os.getpid()}.tiff'
            Picture(self.S, self.settings, full=True)._run(out, (0, 0, 64, 64))
            out.unlink()
        return self._known()['settings']

    def _far(self):
        """Settings that carry light from anywhere to anywhere. With them a place cannot stand for the whole."""
        r = self.recipe()
        return [w for w, on in (('Relief', r.get('relief')), ('a heal', r.get('heals')),
                                ('an older Strehl', not self._known()['limit'])) if on]

    def crop(self, rect):
        """An upright rectangle, 16 bits as the export has them. What reaches past the picture is not there."""
        x, y, w, h = rect
        whole = self.folder / 'whole.tiff'
        if whole.is_file():
            return np.array(self.whole()[y:y + h, x:x + w])
        kept = self.folder / f'{x}-{y}-{w}-{h}.npy'
        if kept.is_file():
            return np.load(kept)
        _folder(self.folder)
        code = self.code
        if code and code.after:
            a = _coded(code.run(rect))
            self.kind = 'not true' if code.reaches_further(rect) else 'true'
        elif code and self._far():
            print(f'  the whole picture is made, for {" and ".join(self._far())} carries light from far away')
            return np.array(self.whole()[y:y + h, x:x + w])
        else:
            out = self.folder / f'{next(_count)}-{os.getpid()}.tiff'
            if code:
                W, H = self.S.size
                x0, y0 = max(0, x - HALO), max(0, y - HALO)
                grown = (x0, y0, min(W, x + w + HALO) - x0, min(H, y + h + HALO) - y0)
                self.kind = 'not true' if code.reaches_further(rect) else 'true'
                self._run(out, rect, master=_patched(self.S, code, grown))
            else:
                self._run(out, rect)
            a = tifffile.imread(out)
            out.unlink()
        if self.kind == 'true':
            np.save(kept, a)
        return a

    def whole(self):
        """All of it, upright, from disk."""
        file = self.folder / 'whole.tiff'
        if self.code:
            self.kind = self._judged()
        if not file.is_file():
            _folder(self.folder)
            part = self.folder / f'part-{os.getpid()}.tiff'
            part.unlink(missing_ok=True)
            code = self.code
            if code and code.after:
                self._after(part)
            elif code:
                self.recipe()
                master = ph.home() / 'tmp' / f'master-{os.getpid()}-{next(_count)}.tiff'
                with pace.held(_weight(self.S)):
                    try:
                        shutil.copyfile(self.S.master, master)
                        self._light(master)
                        self._run(part, master=master, heavy=_weight(self.S))
                    finally:
                        master.unlink(missing_ok=True)
            else:
                self._run(part, heavy=_weight(self.S))
            part.replace(file)
            _tidy(self.S, self)
        return ph.opened(file)

    def _judged(self):
        """The whole is made in strips. Code that reaches further than its margin would leave seams there, so three
        places are made with a wider margin as well."""
        note = self.folder / 'kind.json'
        kind = ph.read(note)
        if kind is None:
            W, H = self.S.size
            w, h = min(W, 400), min(H, 400)
            kind = 'not true' if any(self.code.reaches_further((int((W - w) * i), int((H - h) * i), w, h))
                                     for i in (.3, .5, .7)) else 'true'
            ph.write(note, kind)
        return kind

    def _light(self, master):
        S = self.S
        W, H = S.size
        image = tifffile.memmap(master, mode='r+')
        up = np.rot90(image, S.turn)
        for y in range(0, H, 512):
            up[y:y + 512] = self.code.run((0, y, W, min(512, H - y)))
        image.flush()

    def _after(self, file):
        S = self.S
        W, H = S.size
        base = self.code._source.picture
        base.whole()
        with tifffile.TiffFile(base.folder / 'whole.tiff') as t:
            icc = t.pages[0].tags['InterColorProfile'].value
        with pace.held(_weight(self.S)):
            out = np.empty((H, W, 3), np.uint16)
            for y in range(0, H, 512):
                out[y:y + 512] = _coded(self.code.run((0, y, W, min(512, H - y))))
            _tiff(file, out, icc)

    def finished(self):
        """The file that an export under S.frame holds, 16 bits, and the frame."""
        frame = self.S.frame or ph.Frame(self.S)
        file = self.folder / ('whole.tiff' if frame.rect == (0, 0, *self.S.size) and not frame.turn else
                              f'framed-{ph.digest(frame.note())}.tiff')
        if file.name == 'whole.tiff':
            self.whole()
        elif not file.is_file():
            part = file.with_name(f'part-{os.getpid()}-{file.name}')
            part.unlink(missing_ok=True)
            if frame.turn:
                self._export(part, frame)
            else:
                self.whole()
                x, y, w, h = frame.rect
                W, H = self.S.size
                a = np.zeros((h, w, 3), np.uint16)
                x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
                a[y0 - y:y1 - y, x0 - x:x1 - x] = self.whole()[y0:y1, x0:x1]
                with tifffile.TiffFile(self.folder / 'whole.tiff') as t:
                    _tiff(part, a, t.pages[0].tags['InterColorProfile'].value)
            part.replace(file)
        return file, frame

    def _export(self, out, frame, extra=()):
        """A file through Strehl itself, whatever made the light."""
        code = self.code
        if not code:
            self._run(out, frame=frame, extra=extra, heavy=_weight(self.S))
        elif code.after:
            self.whole()
            _strehl(self.S, self.folder / 'whole.tiff', out, {'version': 1, 'ground_key_seeded': True},
                    ph.Frame(_Stood(self.S), frame.turn, frame.crop, frame.margin).plate(), extra, heavy=_weight(self.S))
        else:
            self.recipe()
            master = ph.home() / 'tmp' / f'master-{os.getpid()}-{next(_count)}.tiff'
            with pace.held(_weight(self.S)):
                try:
                    shutil.copyfile(self.S.master, master)
                    self._light(master)
                    self._run(out, master=master, frame=frame, extra=extra, heavy=_weight(self.S))
                finally:
                    master.unlink(missing_ok=True)

    def write(self, out, *, size=None, hdr=False, quality=None, frame=None):
        """What develop(..., out=) does."""
        out = pathlib.Path(out).resolve()
        ends = ('.tif', '.tiff', '.png', '.jpg', '.jpeg', '.avif')
        if out.suffix.lower() == '.html' or out.suffix.lower() == '.mp4':
            raise NotImplementedError(f'develop writes {", ".join(ends)}. A page or a film belongs to a composition.')
        if out.suffix.lower() not in ends:
            raise ValueError(f'develop writes {", ".join(ends)}, not {out.suffix!r}')
        if out.exists():
            raise FileExistsError(f'{out} is there already. Take a new name: an old file would look like this one.')
        if any(out.parent == p.parent for p in self.S.renders):
            raise ValueError(f'{out.parent} holds a master. Nothing is written beside a master; name a folder of your own.')
        if hdr and (out.suffix.lower() != '.avif' or (self.code and self.code.after)):
            raise ValueError('an HDR file is an .avif, and it is made from linear light: code after the curve has none')
        extra = (['--long-edge', size] if size else []) + (['--hdr'] if hdr else []) + (
            ['--color-space', 'srgb'] if out.suffix.lower() == '.avif' and not hdr else []) + (
            ['--quality', quality] if quality else [])
        if frame is None:
            frame = self.S.frame or ph.Frame(self.S)
        else:
            x, y, w, h = (int(v) for v in frame)
            if w < 1 or h < 1 or x >= self.S.size[0] or y >= self.S.size[1] or x + w <= 0 or y + h <= 0:
                raise ValueError(f'frame={x, y, w, h} shows nothing of a picture of {self.S.size[0]} x {self.S.size[1]}')
            frame = ph.Frame(self.S, crop=(x, y, w, h))
        self._known() or self.recipe()
        out.parent.mkdir(parents=True, exist_ok=True)
        if self.code and self._judged() != 'true':
            print(f'  {self.code.name} reaches further than its margin of {self.code.margin} px: this file may have seams. '
                  'Take a larger margin=, or measure the whole once with p.once.')
        self._export(out, frame, extra)
        w, h = frame.size
        k = min(1, size / max(w, h)) if size else 1
        ph.write(ph.home() / 'files' / (ph.fingerprint(out) + '.json'), {
            'stack': self.S.name, 'frame': frame.note(), 'size': [round(w * k), round(h * k)], 'made_by': self.said,
            'picture': self.name, 'key': self.key, 'author': self.S.author, 'when': time.strftime('%Y-%m-%d %H:%M')})
        self.file = out
        print(f'{out}: {round(w * k)} x {round(h * k)}, {self.said}')
        return out

    def keep(self, name):
        """What develop(..., name=) does."""
        if name in ('plain', 'theirs') and (name == 'theirs' or self.key != plain(self.S).key):
            raise ValueError(f'the name {name!r} is taken: it always means '
                             + ("Strehl's own with this person's settings" if name == 'plain' else "its person's picture"))
        note = {'key': self.key, 'settings': self.settings, 'master': str(self.S.master), 'said': self.said, 'asked': self.asked,
                'author': self.S.author, 'code': bool(self.code), 'when': time.time()}
        if self.code:
            self.whole()                            # another process cannot run this code again
        self.S.remember(pictures=self.S.state.get('pictures', {}) | {name: note})
        self.name = name

    @property
    def said(self):
        """What made it, in one line."""
        S = self.S
        own = "its person's settings" if S.entry.get('settings') else "Strehl's plain settings"
        words = [f'master {ph.label(S.master, S)}', own if not self.asked else f'{own}, {_short(self.asked)}'
                 if isinstance(self.asked, dict) else f'settings {pathlib.Path(self.asked).name}']
        if self.code:
            words.append(f'own code {self.code.name!r} {"after" if self.code.after else "before"} the curve, not declared')
        return '; '.join(words)

    def __repr__(self):
        return f'<{self.S.name}, {self.name}: {self.said}>'


class _Under:
    """The finished picture that code after the curve works on."""

    def __init__(self, picture):
        self.picture, self.key = picture, picture.key

    def __call__(self, rect):
        return self.picture.crop(rect)


class _Stood:
    """A stack whose file stands upright already."""

    def __init__(self, S):
        self.size = self.lying = S.size
        self.turn = 0

    def lies(self, rect):
        return rect


class Finished:
    """A picture that is a file: one that its person made, or that any program made. `crop`, `whole` and
    `finished` as for any picture; `write` and `keep` are refused, for it is a file already."""

    kind, code = 'true', None

    def __init__(self, path, S=None, name=None, corner=None, whole=False):
        self.path, self.S = pathlib.Path(path), S
        self.name = name or self.path.stem
        self.made = self.path.stat().st_mtime
        self.array = _image(self.path)
        self.key = ph.digest(ph.fingerprint(self.path))
        self.high, self.wide = self.array.shape[:2]
        note = ph.read(ph.home() / 'files' / (ph.fingerprint(self.path) + '.json'))
        self.said = note['made_by'] if note else f'the file {self.path.name}'
        self.frame, self.scale = None, 1.0
        if S is not None:
            if note and note['stack'] == S.name:
                self.frame = ph.Frame(S, **note['frame'])
                self.scale = self.wide / self.frame.size[0]
            elif corner:
                self.frame = ph.Frame(S, crop=(*corner, self.wide, self.high))
            elif whole or (self.wide, self.high) == tuple(S.size):
                self.frame = ph.Frame(S)
        self.at_home = self.frame is not None and not self.frame.turn and self.scale == 1

    @property
    def addresses(self):
        """Whose x, y its places are."""
        return "the master's" if self.at_home else 'its own: nobody knows its frame'

    def crop(self, rect):
        x, y, w, h = rect
        dx, dy = self.frame.rect[:2] if self.at_home else (0, 0)
        out = np.zeros((h, w, 3), np.uint16)
        x0, y0, x1, y1 = max(x - dx, 0), max(y - dy, 0), min(x - dx + w, self.wide), min(y - dy + h, self.high)
        if x0 >= x1 or y0 >= y1:
            raise LookupError(f'{self.name} does not reach x {x}, y {y}')
        out[y0 + dy - y:y1 + dy - y, x0 + dx - x:x1 + dx - x] = self.array[y0:y1, x0:x1]
        return out

    def whole(self):
        return self.array

    def finished(self):
        return self.path, self.frame if self.at_home else None

    def write(self, out, **_):
        raise TypeError(f'{self.name} is a file already: {self.path}')

    keep = write

    def __repr__(self):
        return f'<{self.name}: {self.said}>'


def _image(path):
    if path.suffix.lower() in ('.tif', '.tiff'):
        a = ph.opened(path)
        if a.dtype == np.uint8:
            a = a[..., :3].astype(np.uint16) * 257
        if a.dtype != np.uint16 or a.ndim != 3:
            raise ValueError(f'{path.name} holds {a.dtype} {a.shape}: not a finished picture of 8 or 16 bits. A master is '
                             'opened with stack(path).')
        return a[..., :3]
    a = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise ValueError(f'{path.name}: not a picture that the bench reads (TIFF, PNG, JPEG)')
    a = a[..., :3][..., ::-1] if a.ndim == 3 else np.repeat(a[..., None], 3, 2)
    return a.astype(np.uint16) * 257 if a.dtype == np.uint8 else a


def _coded(values):
    return np.round(np.clip(values, 0, 1) * 65535).astype(np.uint16)


def _tiff(path, a, icc):
    tifffile.imwrite(path, a, photometric='rgb', iccprofile=icc, metadata=None, software='Strehl bench',
                     description='sRGB / BT.709 primaries, D65, sRGB transfer', rowsperstrip=64)


def _short(settings):
    return ', '.join(f'{k} {v:+g}' if isinstance(v, (int, float)) and not isinstance(v, bool) else
                     f'{k} {v}' if isinstance(v, str) else k for k, v in settings.items())


def _tidy(S, but):
    """Whole pictures are 0.4 GB each. The oldest go when they pass BENCH_KEEP_GB (12); a kept name's never do."""
    limit = float(os.environ.get('BENCH_KEEP_GB', 12)) * 1e9
    held = {n['key'] for n in S.state.get('pictures', {}).values()} | {but.key}
    files = sorted((S.folder / 'pictures').glob('*/*.tiff'), key=lambda p: p.stat().st_mtime, reverse=True)
    total = 0
    for f in files:
        total += f.stat().st_size
        if total > limit and f.parent.name not in held:
            try:
                f.unlink()
            except OSError:                         # somebody looks at it now
                pass

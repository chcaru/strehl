"""Strehl's own Develop, as a call; and pictures that know what made them."""
import atexit
import copy
import hashlib
import inspect
import itertools
import json
import os
import pathlib
import re
import shutil
import tempfile
import time
import tomllib
import types

import cv2
import numpy as np
import tifffile

from . import _environment, _program, closed, pace
from . import photograph as ph
from .help import call
from .place import Code

HALO = 192                                          # Develop reads this far round a pixel, at most (glints: 96)
SIDE = {'relief': ('strehl-relief.json', '.relief'), 'plate': ('strehl-plate.json', '.plate'),
        'ground_spots': ('strehl-ground-spots.json', '.ground-spots'), 'key_areas': ('strehl-key-areas.json', '.key-areas')}
SLIDERS = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'vibrance', 'saturation', 'temperature', 'tint')
# What Strehl's desktop offers for export to somebody who changed nothing (crates/strehl-ui/src/export-presets.rs).
_image_preset = lambda n, name, on, **settings: {'id': f'{n:032x}', 'name': name, 'enabled': on,
                                                 'output': {'kind': 'image', 'settings': settings}}
STARTING = {'version': 1, 'template': '{subject}', 'presets': [
    _image_preset(1, 'Web', True, format='jpeg', color_space='srgb', hdr=False, quality=90,
                  resize={'long_edge': 2560, 'filter': 'mitchell'}),
    _image_preset(2, 'HDR', True, format='avif', color_space='rec2020', hdr=True, quality=100),
    _image_preset(3, 'Print', False, format='tiff', color_space='display_p3', hdr=False, quality=100)]}
_count = itertools.count()
_scratch = {}


@call
def develop(S, settings=None, *, name=None, out=None, layers=True, version=None, like=None, size=None, hdr=False,
            quality=None, frame=None, after=None, inside=None, margin=None, handles=None, strength=1.0):
    """Makes the picture from a master as Strehl's Develop does, and writes the file.

    When: I want the finished picture, a little brighter, as a file.
    Changes:
        - without name= and out= nothing. It never asks.
        - name= keeps a picture under that name; the same name again means the new one, and there is no undo. A name
          that another author keeps is refused.
        - out= writes a new file, whole or not at all. An old file is never written over, and no file goes into a
          folder that holds a master, of this photograph or of another, nor into a capture or what Strehl's desktop
          keeps. A program that is ended by force leaves a folder .part-... beside the place: delete it.
    Group: Change the picture
    Asked as: export, write, save, file, tiff, jpeg, png, avif, hdr, print, sliders, brightness, brighter, darker, far
        too dark, lift the shadows, contrast, tone, curve, exposure, colour, saturation, plain picture, finished, black
        ground, which light is white, value that counts as white
    Arguments:
        S (a photograph, a picture, a page of compose or a function): a page goes to out= and takes nothing else, as c.write
            does it. With a function Develop takes the light that it gives; see look.
        settings (a dict, or a Develop file): what differs from its person's own settings. Sliders by their names in
            Develop, {'exposure': 0.5, 'shadows': 20}: exposure in stops; contrast, highlights, shadows, whites, blacks,
            vibrance, saturation, temperature and tint -100 to 100. Also 'relief' 0 to 1.25, and 'ground', 'black' or
            'as shot'. A file is taken whole, in place of its person's.
        name (a word): keeps the picture under it, for look, offer and the next session.
        out (a new file): .tiff and .png with 16 bits, .jpg with 8, .avif with 10. Cut by S.frame.
        layers (True or False): False leaves out the layers that a photograph's history has. A kept picture that a
            function made has them in its pixels: if its settings hold layers, False is refused, and else it changes nothing.
        version (a kept name): that picture, instead of settings; with out= its file. Of one that a function made only the
            pixels were kept: its .settings are those that its light went through, and are not used again.
            'plain' is the one without any change of yours, and 'theirs' the file of its person, if stacks.json names one.
        like (a photograph): whose settings a function goes through. Without it the one opened last.
        size (pixels): the long edge of the file. Without it full size; larger than that it never gets.
        hdr (True or False): an .avif for a bright screen.
        quality (1 to 100): of .jpg and .avif. Without it Strehl's own.
        frame (x, y, width, height in pixels): cuts this one file so, in the master's x, y, and leaves S.frame alone.
        after, inside, margin, handles, strength (as in look): for a function.
    Example:
        import tempfile
        S = stack('made')
        bright = develop(S, {'exposure': 0.7}, name='bright')
        file = develop(S, version='bright', out=tempfile.mkdtemp() + '/bright.tiff').file
        print(S.where(file, 10, 10))                     # a place of the file, in the master
        look([S, bright], at='whole')
    Gives: a picture, for look, offer and develop. .said is what made it; .file, where it was written; .whole(), its
        pixels, [y, x, 3], 0 to 65535, read from the disk: the file stays open while you hold them.
        .white() is the light that its settings show as white, as `pure` of the shelf wants it in white=; a finished file and a
        kept picture that a function made have no .white().
        Of a function .said names the numbers that it ran with. A kept one has its text beside it, and
        develop(S, version=name).text reads it in another session.
        With a file it says how bright the animal came out: its middle, and its brightest tenth.
        It also says how much of the animal's light went black: pixels at 8 of 255 or more with the ground as shot,
        now at 2 or less, as a share of the animal's lit pixels. It speaks from a quarter of a place of 64 px on,
        or a whole block of 16; silence does not mean that nothing went. The animal's outline is reckoned.
        Where two ways to draw it give two answers there is no figure. A dim part wider than some 300 px of 9,504 is
        taken for ground, enclosed or not, and is not in the figure: look at the places named as ground;
        field(S, 'subject', points) draws it by hand.
    Costs:
        - nothing before somebody looks. With a function, name= makes the whole at once.
        - a file is one full develop. The first time for these settings a short run goes before it, and one or two
          full ones follow, to see how bright it came out and what the ground key took. They are kept: 0.4 GB each for
          60 million pixels. The bench keeps 12 GB of them for each photograph, or BENCH_KEEP_GB, and drops the oldest
          without a name.
        - where BENCH_LOCKS is set, a file or a whole of a photograph of more than 8 million pixels waits its turn for
          the card by itself: see the page `queue`.
    Cannot: retouch, or draw. What the sliders cannot do, a function of yours can: look(function).
        A sheet in millimetres is compose's; size= takes pixels.
    Not yet:
        fit: moving the sliders towards another picture. Set them by eye, with look(picture, beside=other).
    Near: look, offer, compose, renders
    """
    if version is not None:
        if settings is not None:
            raise TypeError('develop takes settings or version=, not both')
        picture = named(S, version)
    elif getattr(S, '_called', '') == 'composition':
        if not out or any(v is not None and v is not False for v in (settings, name, like, size, quality, frame, after, inside)) or hdr:
            raise TypeError('a page is written by develop(c, out=), as c.write(out) does it, which also takes dpi= and outlines=')
        return S.write(out)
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
    if not layers and isinstance(picture, Kept) and picture.settings.get('layers'):
        raise ValueError(f'the layers are in the pixels of {picture.name}, and of a picture that a function made only those were kept: '
                         'give its function once more, develop(function, settings, layers=False)')
    if not layers and picture.kind != 'the file as it is' and picture.settings.get('layers'):
        picture = Picture(picture.S, numbered({k: v for k, v in picture.settings.items() if k != 'layers'}),
                          picture.code, full=True)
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
            p = Kept(whole, S, name=name, whole=True)
            p.said, p.folder, p.turned = note['said'], whole.parent, note.get('turn', S.turn)
            p.settings = note['settings']           # those that its light went through; they are in its pixels already
            p.master = pathlib.Path(note['master']) if note.get('master') else None
            text = whole.with_name(note.get('text') or 'none')
            p.text = text.read_text('utf-8') if text.is_file() else None
            if False in (ph.read(whole.with_name('judged.json')) or {}).values():
                p.kind = 'not true'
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
            if name == 'relief' and what.get('bare'):
                found['relief_bare'] = True         # its numbers are the subject's alone, without its covers and regions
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
    if 'relief' in settings and 'version' not in settings:
        # As the model has it: who sets Relief gets the one that covers and regions do not move, where the history is on.
        sets = settings['relief'] and settings['relief'] != full.get('relief') and os.environ.get('STREHL_EDIT_HISTORY') == 'on'
        settings |= {'relief_bare': True} if sets else {}
        if not settings['relief']:
            full.pop('relief_bare', None)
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
        elif k in ('layers', 'relief', 'relief_bare', 'ground_spots', 'key_areas', 'glints', 'heals', 'regions', 'spatial', 'backdrop',
                   'ground_key_seeded', 'version', 'hdr', 'layers_order', 'scale_bar'):
            full[k] = v
        else:
            raise TypeError(f'Develop has no setting {k!r}. Sliders: {", ".join(SLIDERS)}, relief, glints, ground. '
                            'The place of a crop is S.frame.')
    if 'version' in settings and 'layers' not in settings:
        full.pop('layers', None)                    # whole settings, as offered(S) gives them: a layer beyond the limit is off
    return numbered(full)


def numbered(settings):
    """Settings with their number, as strehl_edit has it: 2 with a layer, 3 where one carries debts, 1 without any."""
    layers = settings.get('layers')
    return {k: v for k, v in settings.items() if k != 'layers' or v} | {
        'version': 3 if any(q.get('owed') for q in layers or []) else 2 if layers else 1}


# ---- running Strehl ----

def _strehl(S, master, out, settings, plate, extra=(), limit=None, seed=False, heavy=None):
    """One run of `strehl develop`. Nothing of this PC's owner is read: settings folder and cache are empty ones."""
    work = pathlib.Path(tempfile.mkdtemp(prefix='develop-', dir=_folder(ph.home() / 'tmp')))
    try:
        recipe = {k: v for k, v in settings.items() if k not in SIDE and k != 'relief_bare'}
        (work / 'r.json').write_text(json.dumps(recipe), 'utf-8')
        sides = {'plate': {'format': 1, 'plate': plate}}
        if settings.get('relief'):
            sides['relief'] = {'format': 1, 'relief': settings['relief']} | ({'bare': True} if settings.get('relief_bare') else {})
        sides |= {k: settings[k] for k in ('ground_spots', 'key_areas') if settings.get(k)}
        for k, what in sides.items():
            (work / ('r' + SIDE[k][1])).write_text(json.dumps(what), 'utf-8')
        switches = {'STREHL_COLOUR_LIMIT': ','.join(f'{k}={v}' for k, v in limit.items()) if limit else 'say'}
        return pace.run([_program(None), 'develop', master, '--recipe', work / 'r.json', '--side-files',
                         *(['--layers', _layers(S)] if settings.get('layers') else []),
                         *(['--seed-ground-key'] if seed else []), '--out', out, *extra],
                        _environment(work, switches), work / 'log.txt', heavy=heavy)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _layers(S):
    """The folder where the photograph's history keeps the pixels of its layers."""
    from .history import _edits
    file = pathlib.Path(_edits(S))
    return file.with_name(file.name.removesuffix('.strehl-edits.json') + '.strehl-history')


def _record(picture):
    """The file beside a picture that says what its layers did to the light."""
    return picture.with_name(picture.name + '.made.toml')


def _moves(part, file):
    """A picture that is ready gets its name, and what is said beside it goes along."""
    if _record(part).is_file():
        _record(part).replace(_record(file))
    part.replace(file)


def _goes(picture):
    _record(picture).unlink(missing_ok=True)
    picture.unlink()


def _marks(settings):
    """What the layers in these settings did to the light, each word once; and the marks of the renders whose light they brought."""
    layers = settings.get('layers', [])
    return list(dict.fromkeys([m for q in layers for m in q['marks']] + run_marks(_owed(settings))))


def _owed(settings):
    return list(dict.fromkeys(w for q in settings.get('layers', []) for w in q.get('owed', [])))


RUN_MARKS = ('EXPERIMENT', 'NOT CLEARED', 'NOT TIMED', 'REFUSED AS A DEFAULT')


def run_marks(owed):
    """The marks among a layer's debts. Debts without any of them have a check open."""
    return [w for w in owed if w in RUN_MARKS] or (['NOT CLEARED'] if owed else [])


def marks_of(p):
    """The same of any picture: one that was made here, or a file whose record says it. And what was handed in as its light."""
    if not as_it_is(p):
        return list(dict.fromkeys(_marks(p.settings) + handed_in(p)))
    said = _said_beside(p)
    return list(dict.fromkeys(said.get('layers', []) + said.get('marks', []) + _told_beside(p.path, 'handed') + _told_beside(p.path, 'lent')))


def _said_beside(p):
    """What the record beside a finished file says of its layers. One without layers says nothing here."""
    note = _record(p.path) if isinstance(p, Finished) else None
    said = tomllib.loads(note.read_text('utf-8')) if note and note.is_file() else {}
    return {k: said[k] for k in ('layers', 'marks', 'owed') if k in said} if said.get('layers') else {}


def handed_in(p):
    """What a picture says of a merge that was handed in as its light, as `finish(w, light=...)` was: by which rule, and what it owes."""
    return list(p.code.marks) if p.code else _told_beside(p.path, 'handed') if isinstance(p, Finished) else []


def _told_beside(picture, what):
    note = _record(picture)
    said = re.search(rf'^{what} = (\[.*\])', note.read_text('utf-8'), re.M) if note.is_file() else None
    return json.loads(said[1]) if said else []


def _say_handed(picture, code):
    """Beside a picture: that its light is a merge which was handed in, and by which rule."""
    if not code or not code.marks:
        return
    told = _told_beside(picture, 'handed')           # a rule that was named there stays named
    note, line = _record(picture), f'handed = {json.dumps(told + [m for m in code.marks if m not in told])}\n'
    there = note.read_text('utf-8') if note.is_file() else ''
    if not there:
        line += f'picture = {json.dumps(picture.name)}\npicture_sha256 = "{hashlib.sha256(picture.read_bytes()).hexdigest()}"\n'
    # In front: what Strehl wrote may end in a table, and a line after it would be a part of that. Once: a record with the
    # line twice could not be read any more.
    note.write_text(line + re.sub(r'^handed = .*\n', '', there, flags=re.M), 'utf-8')


def _with_record(master, copy_):
    """A master's copy, with the record beside it: the marks of its own render are in there, and Develop reads them."""
    shutil.copyfile(master, copy_)
    if _record(master).is_file():
        shutil.copyfile(_record(master), _record(copy_))


def _say_marks(picture, of):
    """The record of a picture that was not written by Strehl itself: of a picture made here, or of a finished file. It says what its
    layers did, and what its layers and the render whose light it is still owe."""
    handed = _told_beside(of.path, 'handed') if isinstance(of, Finished) else []
    if as_it_is(of):
        said = _said_beside(of)
    else:
        from .renders import Row
        owed, master = _owed(of.settings), getattr(of, 'master', None) or of.S.master
        render = Row(master, of.S) if master.is_file() else types.SimpleNamespace(marks=[], owed=[])
        marks = [*(run_marks(owed) if owed else []), *render.marks]
        said = {'layers': [m for m in _marks(of.settings) if m not in RUN_MARKS]}
        if marks:
            said |= {'marks': list(dict.fromkeys(marks)), 'owed': list(dict.fromkeys(w for w in owed + render.owed if w not in RUN_MARKS))}
        if not said['layers']:                      # what Strehl wrote says it already, and more
            del said['layers']
            if not marks or set(marks) <= set(_told_beside(picture, 'marks')):
                said = {}
    if said:
        sha = hashlib.sha256(picture.read_bytes()).hexdigest()
        lines = {'picture': picture.name, 'picture_sha256': sha} | said
        _record(picture).write_text(''.join(f'{k} = {json.dumps(v)}\n' for k, v in lines.items()), 'utf-8')
    _say_handed(picture, types.SimpleNamespace(marks=handed))


def _say_origin(picture, S):
    """Beside a picture of a stack that is no camera's: that it is none. Strehl writes the record itself and leaves out marks that it does not know."""
    note, marks = _record(picture), [m.upper() for m in S.marks]
    if not marks:
        return
    there = note.read_text('utf-8') if note.is_file() else ''
    told = _told_beside(picture, 'marks')
    line = f'marks = {json.dumps([*marks, *(m for m in told if m not in marks)])}\n'
    if not there:
        line += f'picture = {json.dumps(picture.name)}\npicture_sha256 = "{hashlib.sha256(picture.read_bytes()).hexdigest()}"\n'
    note.write_text(line + re.sub(r'^marks = \[.*\]\n', '', there, flags=re.M), 'utf-8')          # in front, and once: as in `_say_handed`


def _weight(S):
    """Whether a whole picture of this size takes a lock of the PC: up to 8 million pixels it does not."""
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
            if re.fullmatch(r'master-\d+-\d+', old.stem) and not _alive(old):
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
    """One picture of a photograph, made only where it is looked at. `S`, the photograph; `settings`, all that Develop
    gets; `asked`, what of that was asked for here; `code`, your function, or None; `name`; `key`, a short name for all
    that makes it; `folder`, where its pixels are kept; `kind`, what the last look at it was; `whole_settings`, whether they were
    given whole, as those of a kept name are, and do not follow the photograph's own."""

    _called = 'picture'
    kind = 'true'
    text = None                                     # of a kept picture that a function made: see `named`

    def __init__(self, S, settings=None, code=None, *, master=None, full=False):
        self.S, self.code = S, code
        if master and str(S.master) != master:
            self.S = S = ph.Stack(S.name, S.entry, S.author)
            S._master = S._find(master)
        self.whole_settings = full                  # given whole: they do not follow the photograph's own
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
        elif code and any(q['curve'] == 'before' for q in self.settings.get('layers', [])):
            from .overlay import Beneath               # as layer(S, code) lays it: over the layers before the curve, not under them
            code.beneath = Beneath(S, self.settings)
            self.key = ph.digest(self.key, code.beneath.key)
            self.folder = S.folder / 'pictures' / self.key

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
        if known is not None and master is not None and self.code and self.code.beneath:
            # Those before the curve are in this light already. At strength 0 they are not laid twice, and still say their marks.
            known = known | {'settings': known['settings'] | {'layers': [
                q | {'strength': 0.0} if q['curve'] == 'before' else q for q in known['settings']['layers']]}}
        if known is None:
            said = _strehl(S, S.master if master is None else master, out, self.settings, plate, extra, seed=True, heavy=heavy)
            with tifffile.TiffFile(out) as t:
                text = t.pages[0].tags['ImageDescription'].value
            recipe, _ = json.JSONDecoder().raw_decode(text[text.index('recipe: ') + 8:])
            recipe |= {k: self.settings[k] for k in ('relief', 'relief_bare', 'ground_spots', 'key_areas', 'layers') if self.settings.get(k)}
            recipe = numbered(recipe)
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
            _goes(out)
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
        if self.code:
            self.kind = self.judged(rect)
        if whole.is_file():
            return np.array(ph.opened(whole)[y:y + h, x:x + w])
        kept = self.folder / f'{x}-{y}-{w}-{h}.npy'
        said = kept.with_suffix('.handed.json')
        if kept.is_file():
            if self.code:                           # its code does not run now, so what it said while it ran is read
                self.code.marks += [m for m in ph.read(said, []) if m not in self.code.marks]
            return np.load(kept)
        _folder(self.folder)
        code = self.code
        if code and code.after:
            a = _coded(code.run(rect))
        elif code and self._far():
            print(f'  the whole picture is made, for {" and ".join(self._far())} carries light from far away')
            a = np.array(self.whole()[y:y + h, x:x + w])
            self.kind = self.judged(rect)           # of this place, and not of the whole
            return a
        else:
            out = self.folder / f'{next(_count)}-{os.getpid()}.tiff'
            if code:
                W, H = self.S.size
                x0, y0 = max(0, x - HALO), max(0, y - HALO)
                grown = (x0, y0, min(W, x + w + HALO) - x0, min(H, y + h + HALO) - y0)
                self._run(out, rect, master=_patched(self.S, code, grown))
            else:
                self._run(out, rect)
            a = tifffile.imread(out)
            _goes(out)
        if self.kind == 'true':
            if code and code.marks:
                ph.write(said, code.marks)          # before the pixels: they are never there without it
            closed.keep(kept, lambda f: np.save(f, a))
        return a

    def whole(self):
        """All of it, upright, from disk."""
        file = self.folder / 'whole.tiff'
        if self.code:
            self.kind = self.judged()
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
                        _with_record(self.S.master, master)
                        self._light(master)
                        self._run(part, master=master, heavy=_weight(self.S))
                    finally:
                        master.unlink(missing_ok=True)
                        _record(master).unlink(missing_ok=True)
            else:
                self._run(part, heavy=_weight(self.S))
            _say_handed(part, code)
            _moves(part, file)
            _tidy(self.S, self)
        elif self.code:                             # made before: its code did not run now, and its record knows
            self.code.marks += [m for m in _told_beside(file, 'handed') if m not in self.code.marks]
        return ph.opened(file)

    def judged(self, rect=None):
        """'true', or 'not true' where the code reaches further than its margin: a place cannot stand for the whole then,
        and the whole, which is made in strips, would show seams. Every place that was looked at is judged and remembered;
        the whole is as bad as the worst of them and of some places of its own."""
        note = self.folder / 'judged.json'
        known = ph.read(note, {})
        W, H = self.S.size
        rects = [rect]
        if rect is None:
            w, h = min(W, 400), min(H, 400)
            at = [((W - w) * i + w / 2, (H - h) * i + h / 2) for i in (.3, .5, .7)]
            if self.code.inside is not None:        # and where the code acts: the middle, the two ends
                m = np.asarray(self.code.inside, np.float32)
                ys, xs = np.nonzero(m > .5)
                step = getattr(self.code.inside, 'step', None) or W / m.shape[1]
                ox, oy = getattr(self.code.inside, 'at', None) or (0, 0)
                at += [(ox + (xs[i] + .5) * step, oy + (ys[i] + .5) * step) for i in {0, len(ys) // 2, len(ys) - 1}] if len(ys) else []
            rects = [(int(min(max(x - w / 2, 0), W - w)), int(min(max(y - h / 2, 0), H - h)), w, h) for x, y in at]
        for r in rects:
            key = '-'.join(str(int(v)) for v in r)
            if key not in known:
                known[key] = not self.code.reaches_further(r)
                ph.write(note, ph.read(note, {}) | known)
        return 'true' if all(known.values() if rect is None else [known['-'.join(str(int(v)) for v in rect)]]) else 'not true'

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
            _say_marks(file, self)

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
                _say_marks(part, self)
                _say_handed(part, self.code)
            _moves(part, file)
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
            _say_marks(out, self)                   # its layers are in these pixels, and Strehl was not told of them
        else:
            self.recipe()
            master = ph.home() / 'tmp' / f'master-{os.getpid()}-{next(_count)}.tiff'
            with pace.held(_weight(self.S)):
                try:
                    _with_record(self.S.master, master)
                    self._light(master)
                    self._run(out, master=master, frame=frame, extra=extra, heavy=_weight(self.S))
                finally:
                    master.unlink(missing_ok=True)
                    _record(master).unlink(missing_ok=True)
        _say_handed(out, code)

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
        beside = out.with_name(out.name + '.made.toml')
        if beside.exists():
            raise FileExistsError(f'{beside} is there already: the record of another picture, which would seem to speak of this one. '
                                  'Take a new name')
        closed.refuse(out)
        if any(out.parent == p.parent.resolve() for p in self.S.renders) or out.parent.is_dir() and any(
                p.suffix.lower() in ('.tif', '.tiff') and ph.is_master(p) for p in out.parent.iterdir()):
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
        if self.code and self.judged() != 'true':
            print(f'  {self.code.name} reaches further than its margin of {self.code.margin} px: this file may have seams. '
                  'Take a larger margin=, or measure the whole once with p.once.')
        from .look import gone_black, how_bright
        with pace.held(_weight(self.S)):            # one turn for the file and for what is asked about it
            with closed.new(out) as part:           # it is there whole, or not at all
                self._export(part, frame, extra)
                _say_origin(part, self.S)
            lost = [*how_bright(self), *gone_black(self)]
        w, h = frame.size
        k = min(1, size / max(w, h)) if size else 1
        left = [q.get('name') or f'the layer of step {q["id"]}' for q in self.settings.get('layers', []) if hdr and q['curve'] == 'after']
        said = self.said + (f'; left out, for HDR has no such values: {", ".join(left)}, after the curve' if left else '')
        ph.write(ph.home() / 'files' / (ph.fingerprint(out) + '.json'), {
            'stack': self.S.name, 'frame': frame.note(), 'size': [round(w * k), round(h * k)], 'made_by': said,
            'true': k == 1 and not hdr and out.suffix.lower() in ('.tif', '.tiff', '.png') and self.judged_true(),
            'light': ph.fingerprint(self.S.master), 'code': bool(self.code),        # of which master, for a scale is said of one
            'picture': self.name, 'key': self.key, 'author': self.S.author, 'when': time.strftime('%Y-%m-%d %H:%M')})
        self.file = out
        print('\n    '.join([f'{out}: {round(w * k)} x {round(h * k)}, {said}', *lost]))
        return out

    def judged_true(self):
        """Whether its pixels are those of the export, all over."""
        return not self.code or self.judged() == 'true'

    def white(self):
        """The least grey light, 1.0 the sensor's white, that these settings show as white, 254.5 of 255 or more: what a tool such as
        `pure` wants as white=. None where light up to 64 is still darker, and then it says how light that comes out. A stair of
        grey is laid into the middle of a copy of the master, and Strehl develops it: a run or two of Develop, or the
        whole picture where a setting carries light from far away, as Relief does."""
        many, side, step = 9, 48, 1 / 8                 # blocks a row, their side in pixels, stops from one to the next
        (W, H), wide = self.S.size, many * side
        if min(W, H) < wide:
            raise ValueError(f'the stair of grey is {wide} pixels wide, and the picture {W} x {H}')
        left, top = (W - wide) // 2, (H - wide) // 2
        order = np.arange(many * many).reshape(many, many)
        order[1::2] = order[1::2, ::-1]                 # to and fro, so that no block has a much brighter one beside it
        light = np.float32(2.) ** (order * step - 4)

        def stair(p):
            out = p.light if hasattr(p, 'light') else p
            y, x = (np.clip((np.arange(n) + at - start) // side, 0, many - 1) for n, at, start in (
                (out.shape[0], p.at[1], top), (out.shape[1], p.at[0], left)))
            return np.repeat(light[np.ix_(y, x)][..., None], 3, 2)

        a = Picture(self.S, self.settings, Code(self.S, stair), full=True).crop((left, top, wide, wide)).min(-1)
        a = a.reshape(many, side, many, side)[:, 16:32, :, 16:32].mean((1, 3))[np.unravel_index(np.argsort(order.ravel()), order.shape)].ravel()
        over = np.flatnonzero(a >= 254.5 * 257)
        if not len(over):
            print(f'  no grey light up to {light.max():g} is white here: the brightest comes out at {a.max() / 257:.1f} of 255')
            return None
        k = int(over[0])
        part = (254.5 * 257 - a[k - 1]) / (a[k] - a[k - 1]) if k else 1
        return round(float(2. ** ((k - 1 + part) * step - 4)), 4)

    def as_preset(self, name):
        """The file that an export with this preset writes, made once and kept: see `look(..., preset=)`."""
        return Exported(self, name)

    def keep(self, name):
        """What develop(..., name=) does."""
        if name in ('plain', 'theirs') and (name == 'theirs' or self.key != plain(self.S).key):
            raise ValueError(f'the name {name!r} is taken: it always means '
                             + ("Strehl's own with this person's settings" if name == 'plain' else "its person's picture"))
        self.S.may_keep('pictures', name)
        if self.code:
            self.whole()                            # another process cannot run this code again
        note = {'key': self.key, 'settings': self.settings, 'master': str(self.S.master), 'said': self.said, 'asked': self.asked,
                'author': self.S.author, 'code': bool(self.code), 'when': time.time(), 'turn': self.S.turn,
                'light': ph.fingerprint(self.S.master)}
        text = self.code and _text_of(self.code.f)
        if text:                                    # another process cannot run this code again, but it can read it
            text = f'# {self.said}\n{text}'.encode()            # two functions may differ in name and words alone, and share a key
            note['text'] = f'code-{ph.digest(text.decode())}.txt'
            closed.keep(self.folder / note['text'], lambda f: f.write(text))
        self.S.remember(pictures={name: note})
        self.name = name

    @property
    def said(self):
        """What made it, in one line."""
        S = self.S
        own = "its person's settings" if S.entry.get('settings') else "Strehl's plain settings"
        words = [f'master {ph.called(S)}', own if not self.asked else f'{own}, {_short(self.asked)}'
                 if isinstance(self.asked, dict) else f'settings {pathlib.Path(self.asked).name}']
        if self.code:
            with_ = f' ({self.code.numbers})' if self.code.numbers else ''
            words.append(f'own code {self.code.name!r}{with_} {"after" if self.code.after else "before"} the curve, not declared')
            words += [f'its light: {", ".join(self.code.marks)}'] if self.code.marks else []
        words += [f'layer {layer.get("name") or layer["id"]!r}: {" and ".join(layer["marks"] + run_marks(layer.get("owed", [])))}'
                  for layer in self.settings.get('layers', [])]
        return '; '.join(words)

    def __repr__(self):
        return f'<{self.S.name}, {self.name}: {self.said}>'


def _text_of(f):
    """The text of a function, or of the file of a tool from the shelf; '' where nothing holds it, as for one typed at a prompt."""
    if isinstance(getattr(f, 'text', None), str):
        return f.text
    try:
        return inspect.getsource(f if inspect.isroutine(f) else type(f))
    except (TypeError, OSError):
        return ''


def presets(S):
    """Its person's export presets by name, and the file that holds them; without one Strehl's own that it starts with."""
    if S.entry.get('presets'):
        file = ph.home() / S.entry['presets']
        if not file.is_file():
            raise FileNotFoundError(f'the presets of {S.name} are not at {file}')
        what = ph.read(file)
    else:
        what = STARTING
        file = ph.home() / 'known' / f'presets-{ph.digest(what)}.json'
        if not file.is_file():
            ph.write(file, what)
    return {q['name']: {'format': 'avif', 'hdr': True} | q['output'].get('settings', {}) for q in what['presets']
            if q.get('output', {}).get('kind') == 'image'}, file


def preset_words(q):
    """What a preset does to the pixels, in a few words."""
    if q.get('hdr'):
        return 'HDR'
    size = q.get('resize') or {}
    return ', '.join([str(q.get('format', 'avif')).upper(), *([f'{size["long_edge"]} px'] if size else []),
                      *(['sharpened'] if q.get('sharpen') else []),
                      *({'display_p3': ['Display P3'], 'rec2020': ['Rec. 2020']}.get(q.get('color_space'), []))])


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

    _called = 'picture'
    kind, code, text = 'the file as it is', None, None

    def __init__(self, path, S=None, name=None, corner=None, whole=False):
        self.path, self.S = pathlib.Path(path), S
        self.name, self.labelled = name or self.path.stem, bool(name)
        self.made = self.path.stat().st_mtime
        self.array = _image(self.path)
        self.space = _space(self.path)
        self.key = ph.digest(ph.fingerprint(self.path))
        self.high, self.wide = self.array.shape[:2]
        note = ph.read(ph.home() / 'files' / (ph.fingerprint(self.path) + '.json'))
        self.said = note['made_by'] if note else '; '.join([f'the file {self.path.name}', *(
            f'light of its layers: {m}' for m in _told_beside(self.path, 'layers')), *(
            f'its light: {m}' for m in _told_beside(self.path, 'handed'))])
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
        if whole or note and note.get('true'):
            self.kind = 'true'
        elif self.space:
            self.kind += f', its {self.space} turned into sRGB for the eye'

    @property
    def addresses(self):
        """Whose x, y its places are."""
        return "the master's" if self.at_home else 'its own: it was turned or made smaller' if self.frame is not None else \
            'its own: nobody knows its frame'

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


class Kept(Finished):
    """A picture that code made, kept under a name: its pixels lie on disk, and the code may be gone. Its file is an export of
    these pixels by Strehl itself, as for code that acts after the curve."""

    settings = {}                                   # those that its light went through; their layers say its marks
    master = None                                   # the one that it was made on, where its note says so

    def write(self, out, *, hdr=False, **more):
        if hdr:
            raise ValueError(f'an HDR file is made from linear light, and of {self.name} only the finished pixels were kept: '
                             'give its function once more, develop(function, settings, out=..., hdr=True), if it acts before the curve')
        self._stands()
        return Picture.write(self, out, **more)

    def crop(self, rect):
        self._stands()
        return super().crop(rect)

    def whole(self):
        self._stands()
        return super().whole()

    def keep(self, name):
        raise ValueError(f'this picture is kept already, under the name {self.name!r}')

    def finished(self):
        self._stands()
        return Picture.finished(self)

    def _stands(self):
        if self.turned != self.S.turn:
            raise ValueError(f'{self.name} was kept while the photograph stood another way up, S.turn = {self.turned}, and now it is '
                             f'{self.S.turn}. Turn it back for this file, or make the picture anew')
        if (self.wide, self.high) != tuple(self.S.size):
            raise ValueError(f'{self.name} is {self.wide} x {self.high} pixels, and the photograph is {self.S.size[0]} x {self.S.size[1]}: '
                             'it was made of a master of another size. Choose that master again, or make the picture anew')

    def _known(self):
        return True

    def judged_true(self):
        return self.kind == 'true'

    def _export(self, out, frame, extra=()):
        _strehl(self.S, self.path, out, {'version': 1, 'ground_key_seeded': True},
                ph.Frame(_Stood(self.S), frame.turn, frame.crop, frame.margin).plate(), extra, heavy=_weight(self.S))
        _say_marks(out, self)                       # its layers are in these pixels, and Strehl was not told of them


def as_it_is(p):
    """Whether a picture is somebody's own file, whose frame nobody changes. One that code made and that was kept is none."""
    return isinstance(p, Finished) and not isinstance(p, Kept)


class Exported(Finished):
    """The file of one export preset, written by Strehl with the code that the desktop's export runs."""

    def __init__(self, picture, name):
        S = picture.S
        have, library = presets(S)
        real = next((n for n in have if n.lower() == str(name).lower()), None)
        if real is None:
            raise LookupError(f'no export preset is called {name!r}. There are: {", ".join(have)}.')
        q = have[real]
        if q.get('hdr'):
            raise ValueError(f'the preset {real} writes for a bright screen, and no sheet can show that. Write the file and '
                             "open it there: develop(S, out='new.avif', hdr=True)")
        end = {'tiff': '.tiff', 'png': '.png', 'jpeg': '.jpg'}.get(q.get('format'))
        if end is None:
            raise ValueError(f'the preset {real} writes AVIF, which the bench cannot read back. Without preset= the look shows '
                             'the pixels before the packing')
        frame = S.frame or ph.Frame(S)
        file = picture.folder / f'preset-{ph.digest(q, real, frame.note())}{end}'
        if not file.is_file():
            picture.recipe()
            part = _folder(picture.folder) / f'part-{os.getpid()}-{file.name}'
            part.unlink(missing_ok=True)
            picture._export(part, frame, ['--export-presets', library, '--preset', real])
            _moves(part, file)
        super().__init__(file, S, name=f'{picture.name} as {real}')
        self.said, self.frame, self.at_home = picture.said, frame, False
        self.scale = self.wide / frame.size[0]
        self.kind = f'the file of the preset {real}' + (f', its {self.space} turned into sRGB for the eye' if self.space else '')
        if not picture.judged_true():
            self.kind = 'NOT TRUE: the code reaches further than its margin; ' + self.kind

    addresses = "the master's"

    def near(self, place, edge):
        """`edge` pixels of the file round a place of the master; and the master's rectangle that they show."""
        x, y = (v * self.scale for v in self.frame.finished(place[0] + .5, place[1] + .5))
        w, h = min(edge, self.wide), min(edge, self.high)
        x0, y0 = (int(min(max(v - n // 2, 0), most - n)) for v, n, most in ((x, w, self.wide), (y, h, self.high)))
        return np.array(self.array[y0:y0 + h, x0:x0 + w]), (x0, y0, w, h)

    def master(self, x, y):
        """A pixel of the file, in the master."""
        return tuple(int(v) for v in self.frame.master((x + .5) / self.scale, (y + .5) / self.scale))


# ---- files ----

def _profile(path):
    """The colour profile that a file carries, or None."""
    if path.suffix.lower() in ('.tif', '.tiff'):
        with tifffile.TiffFile(path) as t:
            tag = t.pages[0].tags.get('InterColorProfile')
            return bytes(tag.value) if tag else None
    from PIL import Image
    most, Image.MAX_IMAGE_PIXELS = Image.MAX_IMAGE_PIXELS, None
    try:
        with Image.open(path) as f:
            return f.info.get('icc_profile')
    finally:
        Image.MAX_IMAGE_PIXELS = most


def _colours(icc):
    """What a profile of three primaries and a curve says: the name, the matrix to CIE XYZ under D50, the curve as 4096
    steps of light. None where it is built otherwise. The layout is that of ICC.1:2010, 7 to 10."""
    tags = {}
    for i in range(int.from_bytes(icc[128:132], 'big')):
        at = 132 + 12 * i
        start, size = (int.from_bytes(icc[at + k:at + k + 4], 'big') for k in (4, 8))
        tags[icc[at:at + 4]] = icc[start:start + size]
    fixed = lambda b: np.frombuffer(b, '>i4').astype(np.float64) / 65536
    if not all(k in tags for k in (b'rXYZ', b'gXYZ', b'bXYZ', b'rTRC')) or b'A2B0' in tags:
        return None
    matrix = np.stack([fixed(tags[k][8:20]) for k in (b'rXYZ', b'gXYZ', b'bXYZ')], 1)
    t, x = tags[b'rTRC'], np.linspace(0, 1, 4096)
    if t[:4] == b'curv':
        n = int.from_bytes(t[8:12], 'big')
        v = np.frombuffer(t[12:12 + 2 * n], '>u2')
        curve = x if n == 0 else x ** (v[0] / 256) if n == 1 else np.interp(x, np.linspace(0, 1, n), v / 65535)
    elif t[:4] == b'para':
        kind = int.from_bytes(t[8:10], 'big')
        g, *more = fixed(t[12:12 + 4 * (1, 3, 4, 5, 7)[kind]])
        a, b, c, d, e, f = [*more, 0, 0, 0, 0, 0, 0][:6] if more else (1, 0, 0, 0, 0, 0)
        if kind in (1, 2):
            d, c, e, f = -b / a, 0, c, c
        curve = np.where(x >= d, np.maximum(a * x + b, 0) ** g + e, c * x + f)
    else:
        return None
    words = tags.get(b'desc', b'')
    text = words[12:12 + int.from_bytes(words[8:12], 'big')].decode('latin-1') if words[:4] == b'desc' else \
        words[28:].decode('utf-16-be', 'replace')
    return text.strip('\0 ').split(' (')[0].removeprefix('Strehl ').removeprefix('strehl ') or 'own colour space', matrix, curve


_SRGB = np.array([[.436075, .385065, .143080], [.222504, .716879, .060617], [.013932, .097105, .714173]])     # under D50


def _space(path):
    """The name of a file's colour space, where it is another than sRGB."""
    icc = _profile(path)
    found = _colours(icc) if icc else None
    if icc and found is None:
        return 'unknown profile'
    if icc is None:
        return None
    x = np.linspace(0, 1, 4096)
    usual = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    return None if np.abs(found[1] - _SRGB).max() < .002 and np.abs(found[2] - usual).max() < .004 else found[0]


def _in_srgb(path, a):
    """The pixels in sRGB, 16-bit codes. What sRGB cannot hold is cut off at its edge."""
    if _space(path) is None:
        return a
    found = _colours(_profile(path))
    if found is None:
        raise ValueError(f'{path.name} carries a colour profile that the bench cannot turn into sRGB, so its colours would lie. '
                         'Write it in sRGB, Display P3 or any space of three primaries')
    from .look import _curve
    _, matrix, curve = found
    to, table = (np.linalg.inv(_SRGB) @ matrix).T.astype(np.float32), np.interp(np.arange(65536) / 65535, np.linspace(0, 1, 4096),
                                                                              curve).astype(np.float32)
    return np.concatenate([_coded(_curve(table[a[y:y + 256]] @ to)) for y in range(0, a.shape[0], 256)])


def _image(path):
    if path.suffix.lower() == '.avif':
        raise ValueError(f'{path.name}: the bench does not read AVIF. Write the same picture as .tiff or .png and look at that')
    a = _pixels(path)
    return _in_srgb(path, a)


def _pixels(path):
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
    ours = re.compile(r'[0-9a-f]{20}/(?:whole|framed-[0-9a-f]{20}|preset-[0-9a-f]{20})\.tiff')       # and nothing that somebody laid there
    files = sorted((p for p in (S.folder / 'pictures').glob('*/*.tiff') if ours.fullmatch(f'{p.parent.name}/{p.name}')),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    total = 0
    for f in files:
        total += f.stat().st_size
        if total > limit and f.parent.name not in held:
            try:
                f.unlink()
            except OSError:                         # somebody looks at it now
                pass

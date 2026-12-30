"""A tool of the shelf run from its card alone: what it starts from, what it is handed, and the picture of before and after.

    python scripts/shelf.py --run NAME START OUT [name=value ...]

START is the folder of a kept window, the file of a picture, or the word `made`. OUT is a new folder. No call lives here: the command
comes through `on`. Nothing of a start is written into.
"""
import ast
import contextlib
import json
import os
import pathlib
import re
import tempfile

import numpy as np

from . import closed

SIDE = 900                                             # px: the side of the part that is run on, where nobody says another
SHOWN = 900                                            # px: the longer side of one pane that is still drawn pixel for pixel
PICTURES = ('.tif', '.tiff', '.png', '.jpg', '.jpeg', '.npy')
# The camera's sensor steps to linear light of a screen, for a window that holds no numbers of its whole picture: the matrix of
# studies/kit.py, fitted on one beetle and one camera. Near, and said so in the record.
CAMERA = np.float32([[2.0375e-4, -5.3227e-5, -3.242e-5], [-2.6789e-5, 1.3970e-4, -2.3916e-5], [-3.4526e-5, -9.4305e-5, 2.8784e-4]])


class Cannot(ValueError):
    """What this start cannot be used for, and what would do."""


class Start:
    """Where a tool begins: `light`, linear light of a screen [i, j, red green blue]; `w`, the opened place or None; `at`, the middle in
    the upright picture; `said`, what it is, without a path or a name; `colours`, how the light came by its colours."""

    def __init__(self, light, w=None, at=(0, 0), said='a picture', colours='its own'):
        self.light, self.w, self.at, self.said, self.colours = light, w, at, said, colours


def seen(w, light=None):
    """(A merge of a window in linear light of a screen, how its colours were led there.)"""
    light = np.asarray(w.whole if light is None else light, np.float32)
    file = pathlib.Path(w.folder) / 'finish.json'
    told = json.loads(file.read_text('utf-8')) if file.is_file() else {}
    if told.get('matrix') and told.get('gains'):
        xyz = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
        to = np.array(told['matrix'][0], float) @ xyz                     # white is 1 in each, and its rows make white of white
        back = np.linalg.inv(to / to.sum(1, keepdims=True))
        full = w.about.get('white', 15360.) - w.about.get('black', 512.)
        return (light * np.float32(np.array(told['gains'][:3], float) / full) @ np.float32(back.T)), 'the numbers of its whole picture'
    return light @ CAMERA, 'one matrix of one camera, near and not exact'


def picture(file):
    """A finished picture, or numbers, as linear light, upright as it lies."""
    from .look import _linear
    file = pathlib.Path(file)
    if file.suffix.lower() == '.npy':
        a = np.load(file, mmap_mode='r', allow_pickle=False)
        if a.ndim != 3 or a.shape[2] != 3 or a.dtype.kind != 'f':
            raise Cannot(f'{file.name} is no light: rows x columns x 3, numbers with a point')
        return a, 1
    if file.suffix.lower() in ('.tif', '.tiff'):
        from . import photograph as ph
        a = ph.opened(file)
        if ph.is_master(file):
            return np.rot90(a[..., :3], 1), 1 if a.dtype.kind == 'f' else 65535
    else:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        with Image.open(file) as im:
            a = np.asarray(im.convert('RGB'))
    if a.ndim != 3 or a.shape[2] < 3:
        raise Cannot(f'{file.name} is no picture in three colours')
    if a.dtype.kind == 'f':
        return a[..., :3], 1
    top = np.iinfo(a.dtype).max
    return _Codes(a[..., :3], lambda v: _linear(np.asarray(v, np.float32) / top)), 1


class _Codes:
    """A finished picture whose light is worked out for the part that is asked for."""

    def __init__(self, a, light):
        self.a, self.light, self.shape = a, light, a.shape

    def __getitem__(self, part):
        return self.light(self.a[part])


def start(where, at=None, size=None):
    """What a tool begins from: a kept window's folder, a picture's file, `made`, a window that is open, or an array of light."""
    if type(where).__name__ == 'Window':
        light, colours = seen(where)
        return Start(light, where, where.where(light.shape[0] // 2, light.shape[1] // 2), 'a kept window', colours)
    if isinstance(where, np.ndarray):
        return _part(where, 1, at, size, 'an array of light')
    if str(where) == 'made':
        from . import made_stack, window
        m = made_stack()
        w = window(m.stack, at=at or m.places['pit'], size=size or 400, store=m.store)
        return start(w)
    where = pathlib.Path(where)
    if (where / 'window.json').is_file():
        from . import window
        if size == 'whole':
            raise Cannot('a window is a piece, and shows no whole: start from a picture')
        w = window(where, at=at, size=size) if at or size else window(where)
        return start(w)
    if where.is_file() and where.suffix.lower() in PICTURES:
        a, top = picture(where)
        return _part(a, top, at, size, 'a picture')
    raise Cannot('a tool starts from the folder of a kept window, the one with window.json in it, from a picture '
                 f"({', '.join(PICTURES)}), or from the word made")


def _part(a, top, at, size, said):
    h, w = a.shape[:2]
    if size == 'whole':                                    # all of it, made small by whole pixels: a strip at a time
        k = -(-max(h, w) // SIDE)
        light = np.empty((h // k, w // k, 3), np.float32)
        for y in range(0, h // k, 64):
            part = np.asarray(a[y * k:min(y + 64, h // k) * k, :w // k * k], np.float32) / np.float32(top)
            light[y:y + 64] = part.reshape(-1, k, w // k, k, 3).mean((1, 3))
        return Start(light, None, (w // 2, h // 2), f'a whole picture, 1 px for {k}' if k > 1 else 'a whole picture')
    size = size or SIDE
    x, y = at or (w // 2, h // 2)
    r, c = (int(np.clip(v - size // 2, 0, max(0, n - size))) for v, n in ((y, h), (x, w)))
    light = np.array(a[r:r + size, c:c + size], np.float32) / np.float32(top)
    return Start(light, None, (c + light.shape[1] // 2, r + light.shape[0] // 2), said)


def _second(file, s, at, size):
    """The light of a second picture that a tool is told: whole where it is as large as the start, and else the same part of it."""
    if file.is_file():
        a, top = picture(file)
        if a.shape[:2] == s.light.shape[:2]:
            return np.array(a[:], np.float32) / np.float32(top)
    return start(file, at, size).light


def words(given):
    """name=value, as typed: a number, a list, a colour, or a word. The path of a picture or of a kept window becomes its light."""
    out = {}
    for one in given:
        name, equals, value = one.partition('=')
        if not equals or not name.isidentifier():
            raise Cannot(f'{one!r}: what a tool is told is typed as name=value, a list as places="[(100, 200)]"')
        try:
            out[name] = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            there = pathlib.Path(value)
            out[name] = there if there.is_file() or (there / 'window.json').is_file() else value
    return out


def _handed(t, s):
    """What the program of a tool is handed: the window where its first argument is called w, the light where it is not."""
    first = next(iter(t.__signature__.parameters), '')
    if first != 'w':
        return s.light
    if s.w is None:
        raise Cannot(f'{t.name} works on the planes of a stack: start it from the folder of a kept window, or from made')
    return s.w


def _parts(got, s, planes=False):
    """(The light that came out or None, {name: another picture}, {name: a number or words}) of whatever a tool gave."""
    if not isinstance(got, dict):
        got = {'light': got} if isinstance(got, np.ndarray) else dict(enumerate(got)) if isinstance(got, tuple) else {'gave': got}
    light, more, told = None, {}, {}
    for name, v in got.items():
        name = f'part {name + 1}' if isinstance(name, int) else str(name)
        if hasattr(v, 'light') and not isinstance(v, np.ndarray):         # what fold, replay and finish give: in the camera's colours, or not
            v = v.light if type(v).__module__.endswith('.finish') else seen(s.w, v.light)[0]
        if isinstance(v, np.ndarray) and v.ndim in (2, 3) and min(v.shape[:2]) > 1:
            if name == 'light':                                            # out of the planes it comes in the camera's own colours
                light = seen(s.w, v)[0] if planes and v.shape[-1] == 3 else np.asarray(v, np.float32)
            else:
                more[name] = np.asarray(v, np.float32)
        else:
            told[name] = _plain(v)
    return light, more, told


def _plain(v):
    if isinstance(v, (np.generic,)):
        v = v.item()
    if isinstance(v, float):
        return float(f'{v:.4g}')
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v[:40]]
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in list(v.items())[:40]}
    if isinstance(v, np.ndarray):
        return [_plain(x) for x in v.ravel()[:40]]
    return v if isinstance(v, (int, str, bool, type(None))) else str(v)


def pane(a, top):
    """Light, or one number a pixel, as the bytes of a screen."""
    from .look import _curve
    a = np.nan_to_num(np.asarray(a, np.float32))
    if a.ndim == 2:
        low, high = float(min(a.min(), 0)), float(max(a.max(), 1e-9))
        a = np.repeat(((a - low) / max(high - low, 1e-9))[..., None], 3, 2)
        return (a * 255 + .5).astype(np.uint8)
    return (_curve(a / top) * 255 + .5).astype(np.uint8)


def drawn(panes, top, words=''):
    """All panes side by side under one light, each with its name, and a line of words below."""
    from PIL import Image, ImageDraw, ImageFont
    some = []
    for name, a in panes:
        im = Image.fromarray(pane(a, top))
        if max(im.size) > SHOWN:
            k = max(1, -(-max(im.size) // SHOWN))
            im, name = im.reduce(k), f'{name}, 1 px for {k}'
        some.append((name, im))
    face = ImageFont.load_default(15)
    out = Image.new('RGB', (sum(im.width + 8 for _, im in some) - 8, max(im.height for _, im in some) + 26 + 22 * bool(words)), (58, 58, 58))
    pen, x = ImageDraw.Draw(out), 0
    for name, im in some:
        out.paste(im, (x, 0))
        pen.text((x + 4, im.height + 4), name, fill=(240, 240, 240), font=face)
        x += im.width + 8
    if words:
        pen.text((4, out.height - 22), words[:160], fill=(200, 200, 200), font=face)
    return out


def ruled(s):
    """The start as it is, with a line each 100 px and its number: to read places off."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.fromarray(pane(s.light, _top(s.light)))
    pen, face = ImageDraw.Draw(im, 'RGBA'), ImageFont.load_default(13)
    for v in range(0, max(im.size), 100):
        pen.line([(v, 0), (v, im.height)], fill=(255, 255, 255, 70))
        pen.line([(0, v), (im.width, v)], fill=(255, 255, 255, 70))
        pen.text((v + 2, 1), str(v), fill=(255, 220, 90, 255), font=face)
        pen.text((1, v + 1), str(v), fill=(255, 220, 90, 255), font=face)
    return im


def _top(light):
    return max(float(np.percentile(light[::4, ::4], 99.5)), 1e-6)


def _place(out, where):
    """The new folder that a run writes, refused where nothing of ours is written."""
    from .shelf import ROOT
    real = closed.refuse(out)
    if real.exists():
        raise Cannot(f'{real.name} is there already: name a new folder. Nothing is written over')
    if any(real.is_relative_to(ROOT / d) for d in ('shelf', 'studies', 'finishes', 'scripts')):
        raise Cannot('that lies on the shelf that belongs to everybody. Name a folder of your own')
    if isinstance(where, (str, pathlib.Path)) and where != 'made' and real.is_relative_to(pathlib.Path(where).resolve()):
        raise Cannot('that lies in what the run starts from. Name a folder of your own')
    for above in list(real.parents)[:-1][:4]:
        if (above / 'window.json').is_file() or next(above.glob('*/window.json'), None):
            raise Cannot('that lies in a store of kept windows, which are only read. Name a folder of your own')
    real.parent.mkdir(parents=True, exist_ok=True)
    return real


@contextlib.contextmanager
def _whole(out):
    """A new folder, whole or not at all: it gets its name when all of it is written."""
    room = pathlib.Path(tempfile.mkdtemp(prefix='.part-', dir=out.parent))
    try:
        yield room
        closed.folder(out.parent)
        os.rename(room, out)
    finally:
        if room.exists():
            closed.discard(room)


def numbers(before, after):
    """What a run did, in numbers that anybody can work out again from before.npy and after.npy."""
    if before.shape != after.shape:
        return {'px before': list(before.shape[1::-1]), 'px after': list(after.shape[1::-1])}
    a, b = np.asarray(before, np.float64), np.asarray(after, np.float64)
    return {'px moved': int((a != b).any(-1).sum()), 'px': a.shape[0] * a.shape[1], 'most': float(np.abs(a - b).max()),
            'mean before': float(a.mean()), 'mean after': float(b.mean())}


def see(where, out, at=None, size=None):
    """The start as it is, ruled, in a new .png, so that somebody can name places on it."""
    out = pathlib.Path(out)
    if out.suffix.lower() != '.png':
        raise Cannot('the picture is written as a .png: name one')
    s, file = start(where, at, size), _place(out, where)
    with closed.new(file) as part:
        ruled(s).save(part, 'PNG')
    return file, s


def on(t, where, out, at=None, size=None, warn='', **given):
    """Runs tool `t` on a start. Gives (the folder, the record as a dict). A new folder, or none: before.npy, after.npy where light came
    out, a file for each further picture, picture.png with all of them, and record.json. The record's `ending` is 'did it' or
    'found nothing to do'; a run that could not is refused, and leaves nothing."""
    from .shelf import Refused, _git, did
    folder = _place(out, where)
    s = where if isinstance(where, Start) else start(where, at, size)
    given = {k: _second(v, s, at, size) if isinstance(v, pathlib.Path) else v for k, v in given.items()}
    if t.form == 'recipe line':
        if s.w is None:
            raise Cannot(f'{t.name} is a line of a merge: start it from the folder of a kept window, or from made')
        before, light, told = _merged(t, s)
        more = {}
    else:
        before, lift, handed = s.light, given.pop('lift', 1.) if hasattr(t, 'join') else None, _handed(t, s)
        try:
            got = t(handed, **given)
        except Refused:
            raise
        except (ValueError, TypeError) as why:                             # what it says of itself, and no trace of Python
            raise Cannot(f'{t.name} could not: {why}') from None
        light, more, told = _parts(got, s, handed is s.w and s.w is not None)
        if light is None and lift is not None and isinstance(got, tuple):  # a tool that takes light apart, and puts it together again
            light = np.asarray(t.join(got[0] * np.float32(2. ** lift), *got[1:]), np.float32)
            told['its first part'] = f'{lift:g} stops up, and all put together again'
    if light is not None and not np.isfinite(light).all():
        raise Cannot(f'{t.name} gave {int((~np.isfinite(light)).sum())} values that are no number, so nothing is written')
    same = light is not None and light.shape == before.shape and np.array_equal(light, before)
    ending = 'found nothing to do' if same or 'nothing' in told else 'did it'
    note = {'tool': t.name, 'text': t.hash, 'form': t.form, 'ending': ending, 'start': s.said, 'colours': s.colours,
            'what it saw': f'{"a window" if s.w is not None else "a part of a picture"} of {before.shape[1]} x {before.shape[0]} px, one place',
            'given': {k: _plain(v) if not isinstance(v, np.ndarray) else 'a picture' for k, v in given.items()},
            'did': did(before, light) if light is not None and light.shape == before.shape else '',
            'numbers': numbers(before, light) if light is not None else {}, 'told': told,
            'bench': _git('rev-parse', '--short=9', 'HEAD').strip() or 'a copy without git'}
    if t.form == 'recipe line' and os.environ.get('BENCH_PROGRAM'):
        note['strehl'] = closed.sha(os.environ['BENCH_PROGRAM'])[:16]
        note['folded on'] = 'the processor' if os.environ.get('STREHL_GPU_FOLD') == 'off' else 'the graphics card, if there is one'
    if warn:
        note['warning'] = warn
    panes = [('before', before)] + ([('after', light)] if light is not None else []) + list(more.items())
    line = '. '.join(filter(None, [warn, ending, note['did'] or '; '.join(f'{k}: {v}' for k, v in told.items())]))
    with _whole(folder) as room:
        drawn(panes, _top(before), line).save(room / 'picture.png', 'PNG')
        for name, a in panes:
            np.save(room / (re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') + '.npy'), np.asarray(a, np.float32))
        (room / 'record.json').write_text(json.dumps(note, indent=1, ensure_ascii=False), 'utf-8')
    return folder, note


def _merged(t, s):
    """A recipe line before and after: by `fold`, or by `finish` where its switches act after the merge."""
    from . import finish, fold
    if all(s.w.recipe.get(k) == v for k, v in dict(t).items()):
        light = seen(s.w)[0]
        return light, light, {'nothing': 'the recipe of this window holds this line already'}
    lines, after = dict(t), any(k.startswith(('STREHL_GLINT_LAYER', 'STREHL_RESTORE')) for k in t)
    by, told = {}, {'through': 'finish' if after else 'fold'}
    program = os.environ.get('BENCH_PROGRAM')
    if program and not closed.sha(program).startswith(s.w.build[:12]):     # before and after are of one build all the same
        by, told['filled by'] = {'filled_by': s.w.build[:12]}, 'another build than the one that folds: for a look only'
    try:
        a, b = (merge(s.w, r, **by) for merge in [finish if after else fold] for r in (s.w.recipe, s.w.recipe | lines))
    except RuntimeError as why:
        if 'acts before the merge' not in str(why):
            raise
        raise Cannot(f'{t.name} acts while the shots are read, before a window is kept. It takes the shots once more: '
                     f"window(S, at=..., switches=dict(use('{t.name}')))") from None
    if after:
        return a.light, b.light, told
    return seen(s.w, a.light)[0], seen(s.w, b.light)[0], told

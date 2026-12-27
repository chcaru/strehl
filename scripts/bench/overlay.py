"""What `layer` lays when it is handed no array: the light that a function makes, or the picture of another capture. Either is
reckoned here, in this process, and kept as pixels; nothing of it runs again by itself."""
import contextlib
import inspect
import json
import pathlib
import sys
import types

import numpy as np

from . import passes, photograph as ph
from .place import Code, _names, leans_on

TILE, ROWS, LARGE = 256, 1024, 8e6                  # LARGE: pixels, above which a place is made in strips
COVERS = {'drawn', 'added'}                         # layers whose light closes something that the captures show


class Pixels:
    """A layer's file, as strehl_edit::layers reads it: its light and its mask at any upright rectangle."""

    def __init__(self, file, S):
        with open(file, 'rb') as f:
            if f.readline() != b'STREHL-LAYER 1\n':
                raise ValueError(f'{file} is no layer')
            self.head, at = json.loads(f.readline()), f.tell()
        self.S, self.data, self.tiles = S, np.memmap(file, '<u1', 'r'), {}
        self.before = self.head['curve'] == 'before'
        W, H = self.head['size']
        for tx, ty, low, high, masked in self.head['tiles']:
            w, h = min(TILE, W - tx * TILE), min(TILE, H - ty * TILE)
            self.tiles[tx, ty] = (at, w, h, low, high, masked)
            at += w * h * (8 if masked else 6)

    def at(self, rect):
        x, y, w, h = self.S.lies(rect)
        light, mask = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
        for ty in range(y // TILE, (y + h - 1) // TILE + 1):
            for tx in range(x // TILE, (x + w - 1) // TILE + 1):
                if (tx, ty) not in self.tiles:
                    continue
                at, tw, th, low, high, masked = self.tiles[tx, ty]
                read = lambda start, n: np.frombuffer(self.data[start:start + 2 * n].tobytes(), '<u2').astype(np.float32) / 65535
                q = read(at, 3 * tw * th).reshape(th, tw, 3)
                q = low + (high - low) * q * q if self.before else q
                m = read(at + 6 * tw * th, tw * th).reshape(th, tw) if masked else np.ones((th, tw), np.float32)
                left, top = tx * TILE, ty * TILE
                x0, y0, x1, y1 = max(x, left), max(y, top), min(x + w, left + tw), min(y + h, top + th)
                here, there = np.s_[y0 - y:y1 - y, x0 - x:x1 - x], np.s_[y0 - top:y1 - top, x0 - left:x1 - left]
                light[here], mask[here] = q[there], m[there]
        return np.rot90(light, self.S.turn), np.rot90(mask, self.S.turn)


def pixels(S, settings, curve=None):
    """The layers that these settings draw, in their order: [(what the settings say of it, its pixels)]."""
    from .develop import _layers
    return [(q, Pixels(_layers(S) / q['sha256'], S)) for q in settings.get('layers', [])
            if q['strength'] > 0 and curve in (None, q['curve'])]


class Beneath:
    """The master's light with the layers before the curve over it, as Develop reads it at that place. The heals of Develop are
    not in it: they are made there anew."""

    def __init__(self, S, settings):
        self.S, self.over = S, pixels(S, settings, 'before')
        self.key = ph.digest([[q['sha256'], q['strength']] for q, _ in self.over])

    def __call__(self, rect):
        x, y, w, h = rect
        return self.over_it(np.array(self.S.light[y:y + h, x:x + w], np.float32), rect)

    def over_it(self, v, rect):
        """These layers over other light of the same rectangle, as a finished place is."""
        for q, its in self.over:
            light, mask = its.at(rect)
            a = (mask * np.float32(q['strength']))[..., None]
            v = np.where(a >= 1, light, v + (light - v) * a)
        return v


def covered(S, settings, rect, heals_only=False):
    """1 where something of the photograph is covered at an upright rectangle: a heal, or a layer that was drawn or added."""
    x, y, w, h = rect
    lx, ly, lw, lh = S.lies(rect)
    W, H = S.lying
    out = np.zeros((lh, lw), np.float32)
    gy, gx = np.mgrid[ly:ly + lh, lx:lx + lw].astype(np.float32) + .5
    for q in settings.get('heals') or []:
        if q.get('enabled', True):
            (cx, cy), (rx, ry) = q['center'], q['radius']
            out[np.hypot((gx / W - cx) / rx, (gy / H - cy) / ry) < 1] = 1
    out = np.array(np.rot90(out, S.turn))
    for q, its in [] if heals_only else pixels(S, settings):
        if COVERS & set(q['marks']):
            out[its.at(rect)[1] > 0] = 1
    return out


def whole_mask(S, inside):
    """The mask of `inside=`, one value for a pixel of the upright picture, and the box round what it covers."""
    from .field import Field, cut
    W, H = S.size
    if inside is None:
        return np.ones((H, W), np.float32), (0, 0, W, H)
    if not isinstance(inside, np.ndarray) and len(inside) == 4:
        x, y, w, h = (int(v) for v in inside)
        mask = np.zeros((H, W), np.float32)
        mask[max(y, 0):max(y + h, 0), max(x, 0):max(x + w, 0)] = 1
    else:
        a = inside if getattr(inside, 'S', None) is not None else np.asarray(inside, np.float32)
        if getattr(a, 'S', None) is None and (a.ndim != 2 or abs(a.shape[0] * W / a.shape[1] - H) > max(1, W / a.shape[1])):
            raise ValueError(f'inside= is {" x ".join(map(str, a.shape[::-1]))}: with a function or a picture it is a mask of the whole '
                             f'photograph, {W} x {H} or smaller in the same shape, a mask of field(S, name), or x, y, width, height')
        # A plain array is of this photograph, whichever another was opened last.
        a = a if getattr(a, 'S', None) is not None else Field.of(a, S, W / a.shape[1])
        mask = np.asarray(cut(a, (0, 0, W, H)), np.float32)
        if mask.shape != (H, W):
            raise ValueError(f'inside= covers {mask.shape[1]} x {mask.shape[0]} of the photograph, which is {W} x {H}: hand over all of '
                             'it, or x, y, width, height')
    if not (np.isfinite(mask).all() and mask.min() >= 0 and mask.max() <= 1):
        raise ValueError('inside= goes from 0 to 1')
    ys, xs = np.nonzero(mask.any(1))[0], np.nonzero(mask.any(0))[0]
    if not len(ys):
        raise ValueError('inside= is 0 everywhere: it would change nothing. Is it the mask you meant?')
    return mask, (int(xs[0]), int(ys[0]), int(xs[-1] - xs[0]) + 1, int(ys[-1] - ys[0]) + 1)


def its_own(S):
    """Refuse a photograph whose light is not read here, or is not the one that its history stands on."""
    from .history import Refused, _edits
    if not isinstance(S, ph.Stack):
        raise Refused('a function or a picture is laid on a photograph that stack(name) opened. For any other hand over an array')
    edits = pathlib.Path(_edits(S))
    stem = edits.name.removesuffix('.strehl-edits.json')
    beside = [p for p in (edits.with_name(stem + e) for e in ('.tiff', '.tif')) if p.is_file()]
    linear = edits.with_name('master.tiff')         # a render leaves it beside its result.tiff, and Develop opens it for that one
    if beside and linear.is_file():
        beside = [linear]
    if beside and all(ph.fingerprint(p) != ph.fingerprint(S.master) for p in beside):
        raise Refused(f'S.master is {ph.label(S.master, S)}, and the history belongs to {beside[0].name} beside it: light of the one '
                      f'would lie on the other. Set S.master to that render, or open it with stack(path)')


def strips(rect):
    x, y, w, h = rect
    rows = ROWS if w * h > LARGE else h
    return [(x, y + i, w, min(rows, h - i)) for i in range(0, h, rows)]


# ---- a function ----

def of_function(S, f, settings, *, after, inside, margin, handles):
    """What a function makes of the photograph as it stands: light, mask, corner, and what the history is to say of it."""
    from .develop import Picture, _Under
    from .history import Refused
    if hasattr(f, 'runs') and hasattr(f, 'entry'):  # a tool of the shelf that nobody has read says so before anything runs
        from .shelf import _known
        _known(f.entry, f.runs)
    its_own(S)
    mask, box = whole_mask(S, inside)
    full = None if inside is None else mask
    from .field import Field
    code = Code(S, f, after='curve' if after else None, inside=None if full is None else Field.of(full, S, 1), margin=margin,
                handles=handles)
    opened = []
    x, y, w, h = box
    if after:
        beneath = Picture(S, settings, full=True)
        if S.size[0] * S.size[1] <= LARGE or w * h > LARGE / 4:
            beneath.whole()
        code._source = _Under(beneath)
    else:
        code.beneath = Beneath(S, settings)
    ph._heard.append(opened)
    try:
        for r in looked_at(mask, box):
            if code.reaches_further(r):
                raise Refused(f'{code.name} reaches further than its margin of {code.margin} px, so what it gives would hang on how '
                              'much it is shown at once. Take a larger margin=, or measure the whole once with p.once')
        light = np.empty((h, w, 3), np.float32)
        for r in strips(box):
            light[r[1] - y:r[1] - y + r[3]] = code.made(r)[0]
    except Exception as error:
        error.add_note(f'Nothing was laid: {code.name} did not end, and the photograph is as it was.')
        raise
    finally:
        ph._heard[:] = [o for o in ph._heard if o is not opened]
    mask = mask[y:y + h, x:x + w]
    kept = 0
    if not after:
        closed = covered(S, settings, box, heals_only=True)
        kept = int(((mask > 0) & (closed > 0)).sum())
        mask = mask * (1 - closed)
    what = {'light': 'a function', 'function': code.name, 'text': _text(f), 'print': code.key, 'margin': code.margin,
            'handles': {k: _plain(v)[0] for k, v in code.handles.items()}, 'once': code.measured}
    if short := [k for k, v in code.handles.items() if not _plain(v)[1]]:
        what['not_kept'] = short
    if getattr(f, 'made_by', None):
        what['made_by'] = f.made_by
    if kept:
        print(f'  a heal stays as it is: {kept} pixels under it are left out, for this light is of before the heals')
    own, passes, owes = read_by(S, f, code.handles, opened)       # and what it opened itself
    return light, mask, (x, y), what, (own, passes), list(dict.fromkeys(_owing(code.marks) + owes))


def _owing(handed):
    """A merge that was handed in, as the debts of a layer: the marks of a render in front, in capitals, then what it is."""
    owes = ('not timed', 'not cleared')
    return [m.upper() for m in handed if m in owes] + [m for m in handed if m not in owes]


def looked_at(mask, box, side=400):
    """Up to three places inside a mask, for the question whether the code reaches further than its margin."""
    x, y, w, h = box
    if w <= side and h <= side:
        return [box]
    ys, xs = np.nonzero(mask[y:y + h:8, x:x + w:8] > 0)
    at = {0, len(ys) // 2, len(ys) - 1} if len(ys) else set()
    n, m = min(w, side), min(h, side)
    return [(int(min(max(x + 8 * xs[i] - n // 2, x), x + w - n)), int(min(max(y + 8 * ys[i] - m // 2, y), y + h - m)), n, m)
            for i in sorted(at)] or [(x, y, n, m)]


def _text(f):
    """The function's own text, for whoever reads the history. Not all have one."""
    if isinstance(getattr(f, 'text', None), str):
        return f.text[:20000]
    try:
        return inspect.getsource(f)[:20000]
    except (OSError, TypeError):
        return None


def _plain(v):
    """A handle as the history keeps it, and whether that is all of it: a long one is named by its kind and its length."""
    if isinstance(v, (np.ndarray, np.generic)):
        return (v.tolist(), True) if np.size(v) <= 64 else (f'{type(v).__name__} {np.shape(v)}', False)
    try:
        return (v, True) if len(json.dumps(v)) <= 2000 else (f'{type(v).__name__} of {len(v)}', False)
    except TypeError:
        return type(v).__name__, False


DEEP = 6                                            # objects that hold one another, as far as they are followed


def _held(what):
    """A function and all that it takes from around it, and what objects, classes and modules of one's own among that hold: six deep."""
    seen, now = {}, [what]
    for deep in range(DEEP + 1):
        found = [w for one in now for w in _leans(one, seen)]
        yield from found
        now = [held for w in found for held in _holds(w)] if deep < DEEP else []


def _leans(what, seen):
    """What place.leans_on gives, and the classes that it passes over: a class may hold a picture too."""
    if isinstance(what, type) and id(what) not in seen:
        seen[id(what)] = what
        yield what
    for w in leans_on(what, seen):
        yield w
        inside = [*(w.__globals__.get(n) for n in _names(w.__code__)), *_cells(w)] if isinstance(w, types.FunctionType) else \
            w.values() if isinstance(w, dict) else w if isinstance(w, (list, tuple, set, frozenset)) else ()
        for one in inside:
            if isinstance(one, type) and id(one) not in seen:
                seen[id(one)] = one
                yield one


def _cells(f):
    for cell in f.__closure__ or ():
        with contextlib.suppress(ValueError):       # a cell that is not filled yet
            yield cell.cell_contents


def _holds(w):
    """What one object of somebody's own holds: its attributes, its slots and those of its class; and of a module of somebody's own what
    a function names there. The bench's own objects, and those of a library, are not looked into."""
    if isinstance(w, types.FunctionType):
        names = _names(w.__code__)
        mine = [m for m in (*(w.__globals__.get(n) for n in names), *_cells(w)) if isinstance(m, types.ModuleType) and _own(m.__name__)]
        return [vars(m)[n] for m in mine for n in names if n in vars(m)]
    if isinstance(w, (types.MethodType, dict, list, tuple, set, frozenset)) or type(w).__module__.partition('.')[0] == __package__:
        return []
    kind = w if isinstance(w, type) else type(w)
    held = [] if w is kind else [*getattr(w, '__dict__', {}).values()]
    for k in kind.__mro__ if _own(kind.__module__) else ():
        held += [v for n, v in vars(k).items() if not isinstance(v, types.MemberDescriptorType) and (n == '__call__' or not n.startswith('__'))]
        if w is not kind:
            slots = vars(k).get('__slots__', ())
            held += [getattr(w, n) for n in ([slots] if isinstance(slots, str) else slots) if n != '__dict__' and hasattr(w, n)]
    return [getattr(v, '__func__', None) or getattr(v, 'fget', None) or v for v in held]


def _own(module):
    """Whether a module is somebody's own, and none of Python's, of a library that comes with the bench, or of the bench."""
    top = (module or '').partition('.')[0]
    return top == '__main__' or top not in {*sys.stdlib_module_names, __package__, 'numpy', 'scipy', 'PIL', 'tifffile'}


def read_by(S, *what):
    """Of the pictures and photographs that a function takes from around it: the marks of their layers, the masters of another
    capture whose light may be in what it gives, with the finished files, for the records beside both, and what the light of
    these pictures owes. An array has no such word on it."""
    from .develop import Finished, Picture, as_it_is, handed_in
    marks, other, files, owes = [], [], [], []
    for w in {id(v): v for one in what for v in _held(one)}.values():
        if isinstance(w, (Picture, Finished)):
            told, S2 = _of(w), w.S
            owes += _owing(handed_in(w))
            if as_it_is(w):
                files.append((w.name, w.path))      # the model reads what its record owes
            else:
                owes += [d for q in w.settings.get('layers', []) for d in q.get('owed', [])]
        elif isinstance(w, ph.Stack):
            told, S2 = [], w
        else:
            continue
        marks += told
        for one in [S2, *(S2.passes[1:] if S2 is S else [])] if S2 is not None else []:
            if not one.master.is_file():            # held by something, and gone: none of its light was read now
                continue
            if ph.fingerprint(one.master) != ph.fingerprint(S.master):
                other.append((one.name, one.master))
    return list(dict.fromkeys((['mixed'] if other else []) + marks)), list(dict.fromkeys(other + files)), owes


def _of(picture):
    """What a picture says of its light: the marks of its layers, and that code made it which said nothing. What a merge that was
    handed in says is no mark of a layer: it is owed."""
    from .develop import RUN_MARKS, Kept, handed_in, marks_of
    return [m for m in marks_of(picture) if m not in (*RUN_MARKS, *handed_in(picture))] + (['not declared'] if picture.code or isinstance(picture, Kept) else [])


# ---- the picture of another capture ----

def of_picture(S, picture, settings, *, after, inside, detail, covers):
    """A picture of this photograph or of another pass, laid on what stands here."""
    from .develop import Finished, Picture, as_it_is, handed_in
    from .history import Refused
    its_own(S)
    if detail not in ('mask', 'finer', 'below'):
        raise ValueError(f"detail= is 'mask', 'finer' or 'below', not {detail!r}")
    if isinstance(picture, ph.Stack):
        picture = Picture(picture)
    other = picture.S
    same = other is not None and ph.fingerprint(other.master) == ph.fingerprint(S.master)
    if not same and (other is None or other.name not in [p.name for p in S.passes[1:]]):
        raise Refused(f'{picture.name} is not a picture of this photograph, nor of a pass that lies on it. Open both as one: '
                      "S = stack(['this', 'the other'], name='both'), and lay develop(S.passes[1]) on that S")
    if isinstance(picture, Finished) and not (after and picture.at_home):
        raise Refused(f'{picture.name} is a file. ' + ('Nobody knows which place of the photograph each of its pixels shows: make it with '
                      'develop(S.passes[1], ...) here' if after else "Before the curve a pass gives its master: hand over S.passes[1]"))
    how = passes.SAME if same else passes.fit(S, other)
    mask, box = whole_mask(S, inside)
    x, y, w, h = box
    if after:
        if other.size[0] * other.size[1] <= LARGE or w * h > LARGE / 4:
            picture.whole()
        source = lambda r: picture.crop(r).astype(np.float32) / 65535
        under = Picture(S, settings, full=True)
        if detail != 'mask' and (S.size[0] * S.size[1] <= LARGE or w * h > LARGE / 4):
            under.whole()
        stands = lambda r: under.crop(r).astype(np.float32) / 65535
        marks = _of(picture)
        said = picture.said
    else:
        source, stands = Beneath(other, picture.settings), Beneath(S, settings)
        marks = list(dict.fromkeys(m for q, _ in source.over for m in q['marks']))
        said = f'master {ph.label(other.master, other)}, without its own settings, which lie after this place'
    under_it = {} if as_it_is(picture) else picture.settings
    owed = list(dict.fromkeys(w for q in under_it.get('layers', []) if after or q['curve'] == 'before' for w in q.get('owed', [])))
    size = (picture.wide, picture.high) if isinstance(picture, Finished) else other.size
    light, shown = np.empty((h, w, 3), np.float32), mask[y:y + h, x:x + w].copy()
    W, H = S.size
    for r in strips(box):
        rows = np.s_[r[1] - y:r[1] - y + r[3]]
        if detail == 'mask':
            light[rows] = passes.laid(source, size, how, r)
            continue
        m = passes.REACH
        x0, y0, x1, y1 = max(0, x - m), max(0, r[1] - m), min(W, x + w + m), min(H, r[1] + r[3] + m)
        grown = (x0, y0, x1 - x0, y1 - y0)
        out = passes.mixed(stands(grown), passes.laid(source, size, how, grown), mask[y0:y1, x0:x1], detail, bool(after))
        light[rows] = out[r[1] - y0:r[1] - y0 + r[3], x - x0:x - x0 + w]
    if detail != 'mask':
        shown = (shown > 0).astype(np.float32)      # the share of each is in the light already
    # Asked now that its light is made: a code may say only while it runs what it was handed.
    owed += [w for w in _owing(handed_in(picture)) if after and w not in owed]
    out_of_it = ~np.isfinite(light).all(-1) & (shown > 0)
    if out_of_it.any():
        shown[out_of_it] = 0
        print(f'  {picture.name if same else other.name} does not show {int(out_of_it.sum())} pixels of this mask: they stay as they are')
    if covers:
        closed = (covered(S, settings, box) > 0) & (shown > 0)
        if closed.any():
            shown[closed] = 0
            print(f'  a cover holds: {int(closed.sum())} pixels under heals and drawn or added layers stay as they are, for the other '
                  'picture shows what they hide. covers=False lays it over them')
    if not shown.any():
        raise Refused('nothing is left of this mask: it lies outside the other picture, or under covers. covers=False lays it over them')
    if detail == 'finer':
        print('  fine detail comes from whichever picture shows more of it, and only where inside= is above 0')
    what = {'light': 'a picture', 'picture': said, 'detail': detail, 'covers': bool(covers)}
    if not same:
        what |= {'mixed_from': [{'name': S.passes[0].name, 'master_sha256': ph.fingerprint(S.master)},
                                {'name': other.name, 'master_sha256': ph.fingerprint(other.master)}],
                 'fit': how.note, 'lies': str(how)}
        if how.left > .25:
            print(f'  {other.name} lies on it only within {how.left:.2f} px: fine detail of the two may stand side by side')
    if detail != 'mask':
        what['margin'] = passes.REACH
    others = [] if same else [(other.name, other.master)]
    if as_it_is(picture):
        others.append((picture.name, picture.path))
    return light, shown, (x, y), what, (list(dict.fromkeys(([] if same else ['mixed']) + marks)), others), owed

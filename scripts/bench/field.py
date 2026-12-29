"""Hand an array out: the master, the depth, the picture, a mask."""
import pathlib
import types

import cv2
import numpy as np
import tifffile

from . import bodies
from . import closed
from . import photograph as ph
from .help import call

ELSEWHERE = {                                       # what another call gives today, or a later step will
    'planes': 'window(stack, at=(x, y)).planes gives them at one place', 'noise': 'window(...).noise gives it at one place',
    'winner': 'fold(w, on="processor").winner gives it in a window', 'sure': 'fold(w, on="processor").sure gives it in a window',
    'weights': 'no call hands them out yet; fold(w, on="processor").sure is the winner\'s share',
    'merged': 'window(...).whole gives it at one place', 'shots': 'no call hands them out yet; read a shot with rawpy',
    'sum': 'no call hands it out yet', 'glints': 'no call hands it out yet', 'restored': 'no call hands it out yet',
    'lens': 'no call hands it out yet', 'eye': 'no call hands it out yet',
    'shine': "it needs a second pass under crossed light. S = stack(['harsh', 'crossed'], name='two lights') opens both as one and "
             'S.passes[1].fit says how they lie; no call takes the one from the other yet',
    'matte': "it is the picture of a second pass under crossed light: S.passes[1] of S = stack(['harsh', 'crossed'], name='two lights')",
}


class Field(np.ndarray):
    """An array that knows its place: `step` master pixels lie under one of its own, and `at` is the
    address of its first. `holds` and `made_by` say what it is, `S` whose it is. Arithmetic keeps the place.
    A part has `name`, `joints` [(x, y), ...], `hangs_on` and `body` besides; what is reckoned from it has none of them."""

    _called = 'array'

    @classmethod
    def of(cls, a, S, step=1.0, holds='', made_by='', at=(0, 0)):
        a = np.asarray(a).view(cls)
        a.S, a.step, a.at, a.holds, a.made_by = S, step, at, holds, made_by
        return a

    def __array_finalize__(self, other):
        for n, v in (('S', None), ('step', 1.0), ('at', None), ('holds', ''), ('made_by', '')):
            setattr(self, n, getattr(other, n, v))
        self.name = self.joints = self.hangs_on = self.body = None

    @property
    def length(self):
        """How many pixels a part measures along its joints; None without two."""
        from . import joints as J
        return float(J.lengths(J.chain(self.joints)).sum()) if self.joints and len(self.joints) > 1 else None


@call
def field(S, name, points=None, *, edge=6, joints=None):
    """Hands out any array of a photograph, and names a part of it as a mask.

    When: I want the numbers themselves. Or: this claw wants a name, so that I can work on it alone.
    Changes:
        - an array handed out changes nothing. It never asks.
        - points round a part keep a mask under that name, a small file in BENCH_STORE. The same name again puts a
          new one in its place, and there is no undo. A name that another author keeps is refused. A new 'body' takes the place of the old one in the same way.
        - on a finished file nothing is kept: the mask is handed out.
    Group: Take and give
    Asked as: array, raw numbers, depth, depth map, height, mask, outline, part, name a part, select, selection,
        joints, bones, body, name all the legs, what hangs on what, measurement, numpy, own program, external program, use numbers elsewhere
    Arguments:
        S (a photograph): from stack(...). Or the path of a finished picture, a TIFF or a PNG: then only parts and a body of it can be named, in that file's own pixels.
        name (a word): 'master', linear light, 1.0 the sensor's white; 'picture', the plain one, 0 to 65535; 'depth',
            the plane that is sharp there, from the file that Strehl writes beside a master; 'placement', the text
            of the warp map that stacks.json names; 'body', all parts at once; or a mask's name.
        points (a list of x, y in pixels, or an array from 0 to 1): three corners or more round the part, or a mask of
            the whole picture. The mask called 'subject' tells look and p.once what the animal is. For 'body' a dict, the later part on top: {'thigh': dict(points=..., hangs_on=None,
            joints=...), 'claw': dict(points=..., hangs_on='thigh', joints=...)}.
        edge (pixels): how far the mask fades to each side of its edge. 0 is a hard edge.
        joints (a list of x, y): where the part bends, from the end where it hangs on to its tip. retouch turns the bones between them.
    Example:
        S = stack('made')
        pit = field(S, 'pit', [(150, 400), (210, 400), (210, 460), (150, 460)])
        light = field(S, 'master')
        print(light[430, 180], light.holds)              # a[y, x]
        look(S, over=pit, at=(180, 430))
    Gives: a numpy array, upright, that knows its place: .step is how many master pixels lie under one of its own,
        .holds and .made_by say what it is. Masks add and subtract as arrays do: legs = animal - wings. A part has .name, .joints, .hangs_on and .length, px along its joints.
        A body is read like a dict, body['claw']; body.held('thigh') names what goes along with it, and body.told(animal) counts px in no part and in two.
    Costs:
        - the master is read from disk where you touch it. The picture is one full develop, then kept.
        - a mask is a small file.
    Cannot: take an array back into the merge or into the picture: what your light would look like shows
        look(function, at=...). Planes and winners of one place come from window and fold.
    Near: look, develop, window, retouch
    """
    if isinstance(S, (str, pathlib.Path)):
        return _of_file(S, name, points, edge, joints)
    if name == 'body':
        return _body(S, points, edge)
    masks = S.state.get('masks', {})
    if points is not None:
        if name in ELSEWHERE:
            raise ValueError(f'{name!r} is a word that the bench keeps for itself, so no mask can have it: {ELSEWHERE[name]}. '
                             f'Any other name will do: field(S, {"my " + name!r}, points).')
        if name in ('master', 'depth', 'placement', 'picture'):
            raise NotImplementedError(f'{name} is handed out, and not yet taken back in. To try your own light on '
                                      'the picture: look(your_function, at=place).')
        return _mask(S, name, points, edge, joints)
    if name == 'master':
        return Field.of(S.light, S, 1, 'linear light, 1.0 is the sensor\'s white', ph.label(S.master, S))
    if name == 'picture':
        from .develop import develop
        return Field.of(develop(S).whole(), S, 1, 'the plain picture as the file codes it, 0 to 65535')
    if name == 'depth':
        path = _beside(S, '.depth.tif')
        with tifffile.TiffFile(path) as t:
            a = t.pages[0].asarray()                # the second page is how sharp the peak was
        # the merge lays its grid on the reference plane, which the finished picture shows a little larger
        k = (ph.read(path.with_suffix('.json'), {}).get('cover') or {}).get('k') or 1
        step = S.lying[0] / a.shape[1] / k
        W, H = S.size
        return Field.of(np.rot90(a, S.turn), S, step, 'the plane that is sharp there, counted from 0', path.name,
                        (W / 2 * (1 - 1 / k), H / 2 * (1 - 1 / k)))
    if name == 'placement':
        path = S.entry.get('map')
        if not path:
            raise LookupError(f'nobody told the bench where the placement of {S.name} lies: "map" in stacks.json')
        return open(path, encoding='utf-8').read()
    if name in masks:
        m = masks[name]
        a = Field.of(np.rot90(np.load(S.folder / m['file']), S.turn), S, m['step'], 'a mask', f'by {m["author"]}')
        a.name, a.joints = name, m.get('joints')
        return a
    if name in ELSEWHERE:
        raise LookupError(f'field(S, {name!r}): {ELSEWHERE[name]}.')
    have = ', '.join(sorted(masks)) or 'none yet'
    raise LookupError(f'no field called {name!r}. Out come: master, depth, placement, picture, body. Masks here: {have}. '
                      f'Make one with field(S, {name!r}, points).')


def _beside(S, end):
    hits = sorted(S.master.parent.glob(f'{S.master.stem}*{end}')) or sorted(S.master.parent.glob(f'*{end}'))
    if len(hits) != 1:
        raise LookupError(f'{len(hits)} files *{end} lie beside {ph.label(S.master, S)}; one is needed. Strehl writes '
                          'it with STREHL_DEPTH_MAP=on.')
    return hits[0]


def _of_file(path, name, points, edge, joints):
    """A part, or a body, of a finished picture: handed out and not kept."""
    path = pathlib.Path(path)
    if not path.is_file():
        raise FileNotFoundError(f'{path} is no file, and no photograph either: stack(name) opens one')
    if path.suffix.lower() == '.png':
        a = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)
        if a is None:
            raise ValueError(f'{path.name} is no picture that can be read here')
        H, W = a.shape[:2]
    else:
        H, W = ph.opened(path).shape[:2]
    if points is None:
        raise LookupError(f'a finished file keeps no parts. Name one with points: field({path.name!r}, {name!r}, points, joints=...)')
    S = types.SimpleNamespace(size=(W, H), name=path.name)

    def part(name, points, edge=edge, joints=None):
        a, step = _drawn(S.size, name, points, edge)
        a = Field.of(a, S, step, 'a mask', path.name)
        a.name, a.joints = name, _places(joints)
        return a
    if name != 'body':
        return part(name, points, joints=joints)
    given = _checked(points)
    return bodies.Body(S.size, {n: {k: v for k, v in p.items() if k != 'points'} for n, p in given.items()}, lambda n: part(n, given[n]['points'], given[n].get('edge', edge)))


def _places(joints):
    from . import joints as J
    return None if joints is None else [tuple(float(v) for v in p) for p in J.chain(joints)]


def _checked(parts):
    if not isinstance(parts, dict) or not parts or not all(isinstance(p, dict) and 'points' in p for p in parts.values()):
        raise ValueError("a body is a dict of parts, {'left claw': dict(points=[(x, y), ...], hangs_on=None, joints=[(x, y), ...])}, the later on top")
    for n, p in parts.items():
        if strange := set(p) - {'points', 'hangs_on', 'joints', 'edge'}:
            raise ValueError(f'{n!r}: a part has points, joints, hangs_on and edge, and no {", ".join(sorted(strange))}')
        if n in ELSEWHERE or n in ('master', 'depth', 'placement', 'picture', 'body'):
            raise ValueError(f'{n!r} is a word that the bench keeps for itself, so no part can have it')
    bodies.order(parts)
    return {n: p | {'joints': _places(p.get('joints'))} for n, p in parts.items()}


def _body(S, parts, edge):
    if parts is not None:
        given = _checked(parts)
        for n in given:
            S.may_keep('masks', n)                  # all are asked before one is written
        for n, p in given.items():
            _mask(S, n, p['points'], p.get('edge', edge), p['joints'])
        S.remember(parts=[[n, p.get('hangs_on')] for n, p in given.items()])
    masks, known = S.state.get('masks', {}), S.state.get('parts')
    if known is None:
        raise LookupError(f"{S.name} has no body yet: field(S, 'body', {{'left claw': dict(points=[...], hangs_on=None, joints=[...])}}) names its parts")
    return bodies.Body(S.size, {n: {'hangs_on': on, 'joints': masks[n].get('joints')} for n, on in known if n in masks}, lambda n: field(S, n))


def _drawn(size, name, points, edge):
    """(the mask of points or of an array, how many px of the picture lie under one of its own)."""
    W, H = size
    if isinstance(points, np.ndarray) and points.ndim == 2 and points.shape[1] != 2:
        a = np.clip(np.asarray(points, np.float32), 0, 1)
        step = W / a.shape[1]
        if abs(H / a.shape[0] - step) > .02 * step:
            raise ValueError(f'a mask of {a.shape[1]} x {a.shape[0]} does not have the shape of {W} x {H}')
    else:
        pts = np.asarray(points, np.float64)
        if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 3:
            raise ValueError('a mask wants three points or more, [(x, y), ...], or an array of the whole picture')
        step = 2 if max(W, H) > 3000 else 1
        a = np.zeros((-(-H // step), -(-W // step)), np.uint8)
        cv2.fillPoly(a, [np.round(pts / step * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        a = a.astype(np.float32) / 255
        if edge:
            a = cv2.GaussianBlur(a, (0, 0), max(.3, edge / 2 / step))
        a = np.where(a < 1 / 512, 0, a)
    if not a.any():
        raise ValueError(f'the mask {name!r} is empty: are its points inside {W} x {H}?')
    return a.astype(np.float32), step


def _mask(S, name, points, edge, joints):
    a, step = _drawn(S.size, name, points, edge)
    S.may_keep('masks', name)
    file = S.folder / 'masks' / f'{ph.digest(a.tobytes())}.npy'
    file.parent.mkdir(exist_ok=True)
    closed.keep(file, lambda f: np.save(f, np.rot90(a, -S.turn).astype(np.float32)))
    S.remember(masks={name: {'file': f'masks/{file.name}', 'step': step, 'author': S.author, 'joints': _places(joints)}})
    return field(S, name)


def cut(a, rect):
    """An array of the whole picture, whatever its step, at an upright rectangle: one value a pixel."""
    x, y, w, h = rect
    if getattr(a, 'S', None) is not None:
        step = a.step
        ox, oy = a.at or (0, 0)
    else:
        W, H = ph.current().size
        step, (ox, oy) = W / a.shape[1], (0, 0)
    a = np.asarray(a)
    if step == 1:
        return np.array(a[y - oy:y - oy + h, x - ox:x - ox + w])
    ys = (np.arange(y, y + h) + .5 - oy) / step - .5
    xs = (np.arange(x, x + w) + .5 - ox) / step - .5
    if a.dtype != np.float32:                       # numbers of planes are not mixed with one another
        return a[np.ix_(np.clip(np.round(ys).astype(int), 0, a.shape[0] - 1),
                        np.clip(np.round(xs).astype(int), 0, a.shape[1] - 1))]
    y0, x0 = max(0, int(ys[0]) - 2), max(0, int(xs[0]) - 2)
    part = a[y0:int(ys[-1]) + 4, x0:int(xs[-1]) + 4]
    mx, my = np.meshgrid((xs - x0).astype(np.float32), (ys - y0).astype(np.float32))
    return cv2.remap(np.ascontiguousarray(part), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def lighter(S, light):
    """Where a small copy of the light is lighter than the ground that Strehl measured, 0 or 1; None where it found none."""
    from .develop import plain
    backdrop = plain(S).recipe().get('backdrop') or {}
    if backdrop.get('key') != 'ground':
        return None
    lum = light @ np.array([.2126, .7152, .0722], np.float32)
    m = cv2.morphologyEx((lum - backdrop.get('pedestal', 0) > 4 * backdrop['threshold']).astype(np.uint8), cv2.MORPH_OPEN,
                         np.ones((3, 3), np.uint8))
    return m if m.any() else None


def subject(S):
    """Where the animal is, as the bench can tell, and how it knows. A small mask."""
    from .place import STEP, small
    if 'subject' in S.state.get('masks', {}):
        return field(S, 'subject'), 'of the mask "subject"'
    light = np.asarray(small(S))
    m = lighter(S, light)
    if m is not None:
        return Field.of(m.astype(np.float32), S, STEP, 'a mask'), 'lighter than the ground'
    return (Field.of(np.ones(light.shape[:2], np.float32), S, STEP, 'a mask'),
            'of the whole picture: name the animal with field(S, "subject", points)')


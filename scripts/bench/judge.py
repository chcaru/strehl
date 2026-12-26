"""judge: two renders of one photograph, read blind beside the single shots, with checks that a careless reader fails.

Every review wrote its own blind read, so no two results could be laid side by side. The parts come from those: the places, the shots
and the checks of `qf-second`, the filed hash of `reviews/qf-pitcard/scarab3` (experiments/quality-fixes-2026-12-18)."""
import hashlib
import io
import json
import math
import os
import pathlib
import secrets
import shutil
import tempfile
import zlib

import cv2
import numpy as np
import tifffile

from . import closed, page as leaf, photograph as ph
from .blind import _by_chance
from .drawing import CELL, _band, _blur, _white
from .help import call
from .look import _curve, _shown

MANY = {'by lot': 10, 'largest': 10, 'flat dark': 4, 'the ground': 3, 'outside': 4}
WAYS = (0, 2)                   # stops brighter: the two rows of a card
SPREAD, FAR, BESIDE = 300, 120, 60      # pixels between two of the largest, between any two places, and between one of the largest and any other
ALIKE = 3                       # of 255: two sides that part by no more in either row are not shown
CROP = 120                      # pixels that are kept of each place; a card shows fewer
ROUND = 48                      # pixels: the square in which a place's sharpest shot is chosen
PLANES = 3                      # a second shot is shown where the ring round the place is sharp further away than this
OFF = 40                        # pixels from the animal to the ground's places
LEAD = .25                      # noises: by so much a cell is nearer or farther, by numbers
GREY = 60
TALL = 8000                     # pixels: a sheet for a telephone is no higher
SIDES = {'a': 'A', 'b': 'B', 'alike': 'alike', 'same': 'alike', '-': 'alike', 'none': 'alike'}
FALSE = ('blurred', 'planted')
WHAT = {'twin': 'one picture on both sides', 'blurred': 'one side blurred', 'planted': 'a false light on one side',
        'again': 'a place shown a second time'}


# ---- what is judged ----

class _Pair:
    """The two pictures as they are shown: `codes`, each 16 bits [y, x, 3], upright; `corner`, the address of their first pixel;
    `size`, of the whole picture; `light(n, rect)`, their light before the display, or None; `base`, the picture that the single
    shots go through."""
    base = light = matrix = None
    corner = (0, 0)

    def __init__(self, names):
        self.names, self.said, self.held = names, ['', ''], ''


def _master_of(what):
    """The path of a master, if that is what somebody gave."""
    if isinstance(what, ph.Stack):
        return what.master
    if isinstance(what, (str, pathlib.Path)):
        path = pathlib.Path(what)
        path = path / 'master.tiff' if path.is_dir() else path
        return path if path.is_file() and ph.is_master(path) else None
    return None


def _photograph(path):
    return ph.Stack(*ph._named(path))


def _numbers_of(path):
    """The black and the white that a render measured for itself."""
    with tifffile.TiffFile(path) as t:
        text = t.pages[0].tags['ImageDescription'].value
    at = text.find('DisplayBaseline:')
    try:
        told = json.JSONDecoder().raw_decode(text[at + 16:].lstrip())[0] if at >= 0 else {}
        return float(told['black']), float(told['white'])
    except (KeyError, ValueError):
        return None


def _laid(base, put, room):
    """The codes of `base`'s settings, ground key and colour limit over other light: `put(upright)` changes a copy of its master."""
    from . import pace
    from .develop import _record, _weight
    S, out, copy_ = base.S, room / f'{secrets.token_hex(4)}.tiff', room / f'{secrets.token_hex(4)}-master.tiff'
    if shutil.disk_usage(room).free < 3 * S.master.stat().st_size:
        raise OSError(f'{room} has too little room for a copy of the master and a picture of it')
    base.recipe()
    with pace.held(_weight(S)):
        try:
            shutil.copyfile(S.master, copy_)
            image = tifffile.memmap(copy_, mode='r+')
            put(np.rot90(image, S.turn))
            image.flush()
            del image
            base._run(out, master=copy_, heavy=_weight(S))
        finally:
            copy_.unlink(missing_ok=True)
            _record(copy_).unlink(missing_ok=True)
    return ph.opened(out)


def _pair(pictures, windows, settings, like, room):
    from .develop import Finished, Picture, _image, develop
    from .sheet import its_light
    names, what = list(pictures), list(pictures.values())
    pair, masters = _Pair(names), [_master_of(p) for p in what]
    lights = [getattr(p, 'light', p) if not isinstance(p, ph.Stack) else None for p in what]
    if all(masters):
        if like is not None:
            raise ValueError('like= is for finished files. Two masters are developed here, with settings=')
        S = what[0] if isinstance(what[0], ph.Stack) else _photograph(masters[0])
        other = _photograph(masters[1])
        if S.lying != other.lying:
            raise ValueError(f'the masters are {S.lying} and {other.lying} pixels: the same x, y is not the same place in them')
        pair.base = develop(S, settings)
        pair.size, second = S.size, np.rot90(ph.opened(other.master), S.turn)
        first = np.rot90(ph.opened(S.master), S.turn)

        def put(up):
            for y in range(0, len(up), 512):
                up[y:y + 512] = second[y:y + 512]
        pair.codes = [pair.base.whole(), _laid(pair.base, put, room)]
        pair.light = lambda n, x, y, w, h: np.array((first, second)[n][y:y + h, x:x + w], np.float32)
        own = [_numbers_of(p) for p in masters]
        pair.held = (f'Both are developed with the black, white, ground key and colour limit of "{names[0]}"' + (
            f': white {own[0][1]:.4g}, black {own[0][0]:.2g}. "{names[1]}" measured {own[1][1]:.4g} and {own[1][0]:.2g} for itself' if all(own) else ''))
        pair.said = [str(its_light(p)) for p in masters]
        pair.of = [ph.fingerprint(p) for p in masters]
    elif all(isinstance(a, np.ndarray) and a.dtype.kind == 'f' for a in lights):
        from . import _same_place
        if len(windows) != 1:
            raise ValueError('two merges lie over the place of one window: name that one, shots=w')
        if settings is not None or like is not None:
            raise ValueError('merges are shown before the tone, and settings= and like= change nothing there')
        w = windows[0]
        for p, a in zip(what, lights):
            _same_place(w, p)
            if a.shape != (*w.shape, 3) or not np.isfinite(a).all():
                raise ValueError(f'a merge of {a.shape} is not whole light over the place of this window, {(*w.shape, 3)}')
        mean = np.maximum(lights[0].reshape(-1, 3).mean(0), 1e-3)
        gain = np.clip(mean[1] / mean, .5, 4).astype(np.float32)
        white = max(float(np.quantile(lights[0][::2, ::2] * gain, .995)), 50.)
        pair.show = lambda a: np.round(_curve(a * gain / white) * 65535).astype(np.uint16)
        pair.codes, pair.corner = [pair.show(a) for a in lights], w.where(0, 0)
        pair.size = tuple(w._size[::-1] if w.turn % 2 else w._size)
        x0, y0 = pair.corner
        pair.light = lambda n, x, y, wide, high: np.array(lights[n][y - y0:y - y0 + high, x - x0:x - x0 + wide], np.float32)
        pair.held = f'Both are merges before the tone, under the white of "{names[0]}"'
        pair.of = [hashlib.sha256(np.ascontiguousarray(a)).hexdigest() for a in lights]
        from .sheet import _of
        pair.said = [str(_of(p, w)[2]()) for p in what]
    elif any(masters) or any(isinstance(p, np.ndarray) and p.dtype.kind == 'f' for p in what):
        raise ValueError('the two are not of one kind: give two masters, two finished pictures, or two merges of one window')
    else:
        if settings is not None:
            raise ValueError('settings= is for masters. These are finished: name the picture whose settings the single shots shall go through, like=')
        base = like if like is not None else what[0] if isinstance(what[0], Picture) else None
        if base is not None and not isinstance(base, Picture):
            raise ValueError('like= is a picture that develop gave')
        if base is not None and base.code:
            base = Picture(base.S, base.settings, full=True)
        pair.base, pair.codes, pair.of = base, [], []
        for p in what:
            if isinstance(p, (Picture, Finished)):
                a = p.whole()
                pair.of.append(p.key)
            elif isinstance(p, np.ndarray):
                if p.dtype not in (np.uint8, np.uint16) or p.ndim != 3 or p.shape[2] != 3:
                    raise ValueError(f'a finished picture is 8 or 16 bits [y, x, 3], not {p.dtype} {p.shape}')
                a = p
                pair.of.append(hashlib.sha256(np.ascontiguousarray(p)).hexdigest())
            else:
                closed.refuse(p)
                if not pathlib.Path(p).is_file():
                    raise FileNotFoundError(f'{pathlib.Path(p).name} is no master, no finished picture and no folder with a master.tiff')
                a = _image(pathlib.Path(p))
                pair.of.append(ph.fingerprint(p))
            pair.codes.append(a if a.dtype == np.uint16 else a.astype(np.uint16) * 257)
        pair.size = pair.codes[0].shape[1::-1]
        if pair.codes[1].shape != pair.codes[0].shape:
            raise ValueError(f'the pictures are {pair.size} and {pair.codes[1].shape[1::-1]} pixels: the same x, y is not the same place in them')
        if base is not None and base.S.size != pair.size:
            raise ValueError(f'the pictures are {pair.size}, and the photograph of like= is {base.S.size}: a cut or turned file is not judged')
        pair.held = 'Both were finished before: nothing here holds their black and white alike'
        pair.said = [str(its_light(p)) for p in what]
    return pair


def _window(w, size):
    """A kept window, whole with its border, that lies in a picture of this size."""
    from . import Window
    if isinstance(w, (str, pathlib.Path)):
        w = Window(w, turn=1)
        if size is not None and tuple(w._size) == tuple(size):
            w = Window(w.folder, turn=0)
    if not isinstance(w, Window):
        raise ValueError(f'shots= takes windows that are kept, or their folders, not {type(w).__name__}')
    if len(w.about['sites']) == 4:
        raise ValueError('this window is of single shots, which have one colour at a pixel: they cannot stand beside a picture. Leave shots= '
                         'out, and all places are judged by form')
    return w


# ---- where the animal is ----

def _animal(pair, animal):
    """Where the animal is and where the ground is, a number for each 8 x 8 px of the whole picture; and how that is known."""
    W, H = pair.size
    small = (W // 8, H // 8)
    if animal is not None:
        m = np.asarray(animal, np.float32)
        step = getattr(animal, 'step', None) or W / m.shape[1]
        if m.ndim != 2 or abs(m.shape[0] * step - H) > 2 * step + 8:
            raise ValueError(f'animal= is a mask over the whole picture, {W} x {H}, at any scale; this one is {m.shape[1]} x {m.shape[0]}')
        return cv2.resize(np.ascontiguousarray(m), small, interpolation=cv2.INTER_AREA) > .5, 'the mask that was given'
    if pair.base is not None:
        from .look import outline
        mask, _, why = outline(pair.base.S)
        m = np.ascontiguousarray(np.asarray(mask, np.float32))
        return cv2.resize(m, small, interpolation=cv2.INTER_AREA) > .5, "Strehl's ground, and what the animal encloses" + (f'; but {why}' if why else '')
    a, (x0, y0) = pair.codes[0], pair.corner
    h, w = (n // 8 * 8 for n in a.shape[:2])
    grey = np.concatenate([_shown(a[y:y + 256][:h - y, :w], _Codes, 2, None, None).mean(-1).reshape(-1, 8, w // 8, 8).mean((1, 3))
                           for y in range(0, h, 256)]).astype(np.float32)
    m = cv2.morphologyEx((cv2.GaussianBlur(grey, (0, 0), 1) > 24).astype(np.uint8), cv2.MORPH_CLOSE,
                         cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
    out = np.zeros(small[::-1], np.uint8)
    i, j = y0 // 8, x0 // 8
    m = m[:out.shape[0] - i, :out.shape[1] - j]
    out[i:i + m.shape[0], j:j + m.shape[1]] = m
    return out > 0, 'what is not black 2 stops brighter, with gaps of 200 px closed: animal= names it better'


class _Codes:
    flat, coded = False, True


def _in_cells(m, ny, nx, f):
    k = CELL // 8
    return f(f(m[:ny * k, :nx * k].reshape(ny, k, nx, k), 3), 1)


# ---- where the two part ----

def _parts(pair, wanted):
    """For each cell of the whole picture's grid, as shown, the larger of the two ways: how far apart the smooth light is, how far the fine
    drawing; how light the first one is, 2 stops brighter; and how much fine drawing it has. Cells that nobody wants are left at 0."""
    ny, nx = wanted.shape
    (x0, y0), (h, w) = pair.corner, pair.codes[0].shape[:2]
    out = {k: np.zeros((ny, nx), np.float32) for k in ('light', 'fine', 'level', 'drawn')}
    c, edge, rows = CELL, 16, 10
    j0, j1 = -(-x0 // c), (x0 + w) // c
    for i in range(-(-y0 // c), (y0 + h) // c, rows):
        i1 = min(i + rows, (y0 + h) // c)
        if not wanted[i:i1, j0:j1].any():
            continue
        t, b = max(i * c - y0 - edge, 0), min(i1 * c - y0 + edge, h)
        on = np.s_[i * c - y0 - t:i1 * c - y0 - t, j0 * c - x0:j1 * c - x0]
        cells = lambda v: v[on].reshape(i1 - i, c, j1 - j0, c)
        for stops in WAYS:
            a, z = (_shown(np.asarray(p[t:b]), _Codes, stops, None, None).astype(np.float32) for p in pair.codes)
            d = z - a
            here = {'light': np.max([cells(np.abs(_blur(d[..., q], 4.))).mean((1, 3)) for q in range(3)], 0),
                    'fine': np.max([np.sqrt(cells(_band(d[..., q]) ** 2).mean((1, 3))) for q in range(3)], 0),
                    'drawn': np.sqrt(cells(_band(a[..., 1]) ** 2).mean((1, 3)))}
            if stops:
                here['level'] = cells(a.mean(-1)).mean((1, 3))
            for k, v in here.items():
                to = out[k][i:i1, j0:j1]
                np.maximum(to, v, out=to)
    return out


# ---- the places ----

def _drawn_by_lot(r, parts, animal, seen, many, checks, picked, inside, spread):
    """[{'x', 'y', 'kind'}], and the places of the hidden checks. A cell is a place, and its middle the address."""
    taken = [(int(x), int(y)) for x, y in seen]
    middle = lambda cell: (int(cell[1] * CELL + CELL // 2), int(cell[0] * CELL + CELL // 2))
    free = lambda p, far: all(max(abs(p[0] - x), abs(p[1] - y)) >= far for x, y in taken)
    ny, nx = animal.shape[0] // (CELL // 8), animal.shape[1] // (CELL // 8)
    m = animal.astype(np.uint8)
    on = _in_cells(cv2.erode(m, np.ones((3, 3), np.uint8)), ny, nx, np.min) > 0                     # 8 px inside
    off = _in_cells(cv2.dilate(m, np.ones((2 * OFF // 8 + 1,) * 2, np.uint8)), ny, nx, np.max) == 0
    good, reach = inside
    out = [{'x': int(x), 'y': int(y), 'kind': 'picked', 'words': words} for words, (x, y) in picked]
    taken += [(q['x'], q['y']) for q in out]

    def take(kind, order, n, far=FAR, among=()):
        got = []
        for cell in order:
            p = middle(cell)
            if len(got) >= n:
                break
            if free(p, FAR) and all(max(abs(p[0] - x), abs(p[1] - y)) >= far for x, y in got):
                got.append(p)
                taken.append(p)
                out.append({'x': p[0], 'y': p[1], 'kind': kind})
        return got
    lot = lambda which: r.permutation(np.argwhere(which))
    # By lot first, and the largest may stand beside one of those: else each would keep the other from the places where most has changed.
    take('by lot', lot(on & good), many['by lot'])
    where = on & good & (np.maximum(parts['light'], parts['fine']) > 0)
    orders = [iter(np.argwhere(where)[np.argsort(-parts[k][where], kind='stable')]) for k in ('light', 'fine')]
    big = []
    while len(big) < many['largest'] and orders:                                # by turns
        for which in list(orders):
            for cell in which:
                p = middle(cell)
                if free(p, BESIDE) and all(max(abs(p[0] - x), abs(p[1] - y)) >= spread for x, y in big):
                    big.append(p)
                    taken.append(p)
                    out.append({'x': p[0], 'y': p[1], 'kind': 'largest'})
                    break
            else:
                orders.remove(which)
            if len(big) >= many['largest']:
                break
    level, drawn = parts['level'], parts['drawn']
    pool = on & good & (level > 4)
    if pool.any():
        dark = pool & (level <= np.quantile(level[pool], 1 / 3))
        take('flat dark', lot(dark & (drawn <= np.quantile(drawn[dark], 1 / 4))), many['flat dark'])
    take('the ground', lot(off & good), many['the ground'])
    if reach is not None:
        take('outside', lot(on & reach & ~good), many['outside'])
    mine, out = out, []
    if pool.any():
        rich = pool & (drawn >= np.quantile(drawn[pool], 3 / 4))
        calm = pool & (level <= 150) & (drawn <= np.median(drawn[pool]))
        for kind, which in (('twin', pool), ('blurred', rich), ('planted', calm)):
            take(kind, lot(which), checks)
            if sum(q['kind'] == kind for q in out) < checks:                    # a small animal: the checks may stand nearer to each other
                there = {(q['x'], q['y']) for q in out}
                for cell in lot(which if which.any() else pool):
                    if sum(q['kind'] == kind for q in out) >= checks:
                        break
                    if middle(cell) not in there:
                        out.append(dict(zip('xy', middle(cell))) | {'kind': kind})
    return mine, out


# ---- the single shots ----

def _green(w, k):
    """The green of a kept plane, upright, over all that was kept: a third of a plane's file, its hash looked at like any other."""
    from . import _packed
    _, _, wide, high = w.about['rect']
    n, out = wide * high, np.zeros((2 * high, 2 * wide), np.float32)
    with open(w.folder / 'planes.bin', 'rb') as f:
        for (dx, dy, colour), (at, listed, sha) in zip(w.about['sites'], w.frames[k]['blocks']):
            if colour != 1:
                continue
            f.seek(at)
            data = f.read(_packed(n, listed))
            w._same(data, sha, f'plane {w.numbers[k]}')
            if listed > n:
                p = np.frombuffer(data, '<f4')
            else:
                p = np.frombuffer(data, '<u2', n).astype(np.float32)
                p[np.frombuffer(data, '<u4', listed, 2 * n)] = np.frombuffer(data, '<f4', listed, 2 * n + 4 * listed)
            out[dy::2, dx::2] = p.reshape(high, wide)
    return np.ascontiguousarray(np.rot90(out, w.turn))


def _steady(w):
    """Light bent so that this window's noise is 1 everywhere. One that was kept before the noise was written down has the bench's own."""
    dark, slope = (w.about.get('noise') or [[1.8, .4]] * 3)[1]
    return lambda a: 2 / np.sqrt(slope) * np.sqrt(np.maximum(a, 0) + dark / slope)


class _Shots:
    """One pass over the planes of a window: for each place the plane that is sharp there, and for each cell the mean of the two planes
    that share most drawing."""

    def __init__(self, w, places, cells=True):
        self.w = w = w.wide
        x0, y0 = w.where(0, 0)
        h, wide = w.shape
        steady, n, c = _steady(w), len(w.numbers), CELL
        i0, j0 = -(-y0 // c), -(-x0 // c)
        ny, nx = (y0 + h) // c - i0, (x0 + wide) // c - j0
        on = np.s_[i0 * c - y0:(i0 + ny) * c - y0, j0 * c - x0:(j0 + nx) * c - x0]
        grid = lambda a: a[on].reshape(ny, c, nx, c).mean((1, 3))
        near, far = ROUND // 2, 60
        ring = np.hypot(*np.mgrid[-far:far, -far:far] + .5)
        ring = (ring >= 24) & (ring < 38)
        share, own = np.full((3, len(places), max(n - 1, 1)), -np.inf), np.zeros((3, len(places), n))

        def three(v, i, j):                                                     # its mean in the square, in the ring, and all round
            a, b = max(i - far, 0), max(j - far, 0)
            part = v[a:i + far, b:j + far]
            r = ring[a - i + far:a - i + far + part.shape[0], b - j + far:b - j + far + part.shape[1]]
            return v[max(i - near, 0):i + near, max(j - near, 0):j + near].mean(), part[r].mean(), part.mean()
        self.first = self.second = None
        last, best = None, np.full((ny, nx), -np.inf, np.float32)
        self.alike = np.zeros((ny, nx), np.float32)
        for k in range(n):
            green = steady(_green(w, k))
            now = _band(green), _blur(green, 1.2)
            strong = now[0] ** 2
            for q, (x, y) in enumerate(places):
                own[:, q, k] = three(strong, y - y0, x - x0)
            if last is not None:
                both = now[0] * last[0]
                for q, (x, y) in enumerate(places):
                    share[:, q, k - 1] = three(both, y - y0, x - x0)
                if cells:
                    if self.first is None:
                        self.first, self.second = np.zeros_like(green), np.zeros_like(green)
                    e = grid(both)
                    better = e > best
                    best[better] = e[better]
                    self.alike[better] = (e / np.sqrt(np.maximum(grid(now[0] ** 2) * grid(last[0] ** 2), 1e-9)))[better]
                    here = better.repeat(c, 0).repeat(c, 1)
                    np.copyto(self.first[on], last[1][on], where=here)
                    np.copyto(self.second[on], now[1][on], where=here)
            last = now
        floor = 9 * _white() ** 2                                               # three times what noise alone has in the band
        self.on, self.at, self.cells = on, (i0, j0), (ny, nx)
        self.real = (best > floor) & (self.alike > .5) if cells else None
        self.none = (best < floor) & (self.alike < .5) if cells else None       # no two planes share anything there
        self.planes = []

        def sharper(way, q):                                                    # of the two that share most, the one that has more of its own
            k = int(share[way, q].argmax())
            return k + int(k + 1 < n and own[way, q, k + 1] > own[way, q, k])
        for q in range(len(places)):
            one, two = sharper(0 if share[0, q].max() > floor else 2, q), sharper(1, q)
            self.planes.append((one, two if share[1, q].max() > floor and abs(one - two) > PLANES else None))


def _samples(w, pair):
    """Smooth light of a window's own merge, and of the same places in the first master, away from glints: those the finish lays anew."""
    whole = np.ascontiguousarray(w.whole)
    x, y = w.where(0, 0)
    h, wide = w.shape
    S = pair.base.S
    master = np.array(np.rot90(ph.opened(S.master), S.turn)[y:y + h, x:x + wide], np.float32)
    smooth = lambda a: cv2.GaussianBlur(a, (0, 0), 2)[8::16, 8::16].reshape(-1, 3)
    a, b = smooth(whole), smooth(master)
    ok = (a.min(-1) > 5) & (cv2.dilate(whole.max(-1), np.ones((33, 33), np.uint8))[8::16, 8::16].ravel() < 5000)
    if ok.sum() < 50:
        raise ValueError(f'the window at {x}, {y} holds too little light to be laid on the photograph')
    return a[ok], b[ok]


def _matrix(windows, pair):
    """The camera's colours to those of the masters' light: one matrix for all windows, for they are of one capture. A window that it does
    not fit is not of this photograph."""
    if pair.base is None:
        return np.eye(3, dtype=np.float32)
    each = [_samples(w, pair) for w in windows]
    a, b = (np.concatenate([e[k] for e in each]) for k in (0, 1))
    s = 1 / np.maximum(a.mean(-1, keepdims=True), 5)
    off = lambda a, b: np.abs(a @ m - b).max(-1) / np.maximum(b.mean(-1), 1e-6)
    use = np.ones(len(a), bool)
    for _ in range(6):                                                          # what the finish changed stands far off, and leaves
        m = np.linalg.lstsq((a * s)[use], (b * s)[use], rcond=None)[0].astype(np.float32)
        d = off(a, b)
        use = d <= np.quantile(d, .6)
    for w, e in zip(windows, each):
        left = float(np.median(off(*e)))
        if not left < .1:
            raise ValueError(f'the window at {", ".join(map(str, w.where(0, 0)))} is not of this photograph, or lies turned: its merge stands {left:.0%} '
                             'off the first master at the middle')
    return m


def _by_numbers(got, pair, rect):
    """Every cell of the animal that holds drawing: which of the two is nearer to its shots, in noises. And the grain where nothing is drawn."""
    w, m = got.w, got.matrix
    x0, y0 = w.where(0, 0)
    h, wide = w.shape
    X, Y, W, H = rect                                                           # what the pictures have of it
    ax, ay = max(X, x0), max(Y, y0)
    bw, bh = min(X + W, x0 + wide) - ax, min(Y + H, y0 + h) - ay
    steady, back = _steady(w), np.linalg.inv(m.astype(np.float64)).astype(np.float32)
    ny, nx = got.cells
    grid = lambda a: a[got.on].reshape(ny, CELL, nx, CELL)
    smooth, fine, plain = [], [], None
    for n in (0, 1):
        full = np.full((h, wide), np.nan, np.float32)
        green = (pair.light(n, ax, ay, bw, bh) @ back)[..., 1]
        bent = steady(green)
        part = np.s_[ay - y0:ay - y0 + bh, ax - x0:ax - x0 + bw]
        full[part] = _blur(bent, 1.2)
        smooth.append(full.copy())
        full[part] = _band(bent)
        fine.append(np.sqrt((grid(full) ** 2).mean((1, 3))))
        if n == 0:
            plain = np.full((h, wide), 0, np.float32)
            plain[part] = green
            full[part] = _blur(bent, math.hypot(1.2, 1.5))
            worse = full
    shots = (got.first + got.second) / 2
    off = [np.sqrt((grid(a - shots) ** 2).mean((1, 3))) for a in (*smooth, worse)]
    change = grid(smooth[1] - smooth[0]) ** 2
    light = grid(plain).swapaxes(1, 2).reshape(ny, nx, -1)
    level = np.median(light, -1)
    glint = (light > np.maximum(4 * level, 50)[..., None]).reshape(ny, nx, CELL, CELL).swapaxes(1, 2)
    glints = (change * glint).sum((1, 3)) > .5 * np.maximum(change.sum((1, 3)), 1e-9)
    whole = np.isfinite(off[0])
    return {'real': got.real & whole, 'first': off[1] - off[0], 'blurred': off[2] - off[0], 'glints': glints & (change.sum((1, 3)) > 0),
            'flat': got.none & whole & (level > 2) & (level < 60), 'grain': fine}


# ---- the sealed key ----

def _hidden(data, mark):
    """The same bytes under a stream that hangs on the deck's sign. It keeps a key from being read by chance or by a search. It is no
    lock: whoever reads this text can write the way in."""
    stream = np.random.default_rng(int.from_bytes(hashlib.sha256(b'a deck of judge ' + mark.encode()).digest(), 'big')).bytes(len(data))
    return (np.frombuffer(data, np.uint8) ^ np.frombuffer(stream, np.uint8)).tobytes()


def _put_key(file, mark, key, cuts):
    held = io.BytesIO()
    np.savez(held, **cuts)
    text = json.dumps(key).encode()
    data = len(text).to_bytes(8, 'big') + text + held.getvalue()
    part = file.with_name(f'{file.name}.{os.getpid()}.part')
    part.write_bytes(_hidden(hashlib.sha256(data).digest() + zlib.compress(data, 1), mark))
    closed.patiently(lambda: os.replace(part, file))


def _get_key(file, mark):
    data = _hidden(closed.patiently(file.read_bytes), mark)
    try:
        plain = zlib.decompress(data[32:])
        if hashlib.sha256(plain).digest() != data[:32]:
            raise ValueError
    except (ValueError, zlib.error):
        raise ValueError(f'{file.name} is not as it was sealed: this deck cannot be counted') from None
    n = int.from_bytes(plain[:8], 'big')
    with np.load(io.BytesIO(plain[8 + n:])) as z:
        return json.loads(plain[8:8 + n]), {k: z[k] for k in z.files}


# ---- the counting ----

def count(rows, answers):
    """({kind: [nearer, alike, farther, alike by numbers]}, {check: (how many came out right, of how many)}, whether the reader passed).
    `rows`: the key. Each has `n`, the number of its card, or None where it was not shown; `kind`; `check`, '' for a place; `a`, which of
    the two stood as A, 0 the old one and 1 the new; `false`, the side that was spoilt; `of`, the card that it repeats; `shot`, whether a
    single shot stood there. `answers`: {n: 'A', 'B' or 'alike'}. Any reader's key can be written so, and is counted by the same rule."""
    said = lambda q: answers[q['n']]
    new = lambda q: None if said(q) == 'alike' else q['a'] if said(q) == 'A' else 1 - q['a']         # which of the two is nearer
    table, by_n = {}, {q['n']: q for q in rows if q['n'] is not None}
    for q in rows:
        if q['check']:
            continue
        kind = q['kind'] + ('' if q.get('shot', True) else ', by form')
        got = table.setdefault(kind, [0, 0, 0, 0])
        got[3 if q['n'] is None else 1 if new(q) is None else 0 if new(q) == 1 else 2] += 1
    checks = {}
    for q in rows:
        if q['check']:
            right = (said(q) == 'alike' if q['check'] == 'twin' else said(q) not in ('alike', q['false']) if q['check'] in FALSE
                     else None in (new(q), new(by_n[q['of']])) or new(q) == new(by_n[q['of']]))
            one = checks.setdefault(q['check'], [0, 0])
            one[0] += right
            one[1] += 1
    wrong = {k: n - ok for k, (ok, n) in checks.items()}
    false = sum(checks[k][1] for k in FALSE if k in checks)
    few = lambda n: 1 if n >= 3 else 0                                          # slips that are allowed among so many
    passed = (wrong.get('twin', 1) <= few(checks.get('twin', (0, 0))[1]) and false > 0
              and sum(wrong.get(k, 0) for k in FALSE) <= few(false) and wrong.get('again', 0) <= few(checks.get('again', (0, 0))[1]))
    return table, {k: tuple(v) for k, v in checks.items()}, passed


ORDER = ('by lot', 'largest', 'flat dark', 'the ground', 'outside', 'picked')


class Counts:
    """What a reader found. `table`: {kind of place: {'nearer', 'alike', 'farther', 'by numbers'}}, how often the new picture was nearer to
    the single shots than the old one; None where the reader failed the hidden checks. `checks`: {check: (right, of how many)}; `passed`;
    `late`, whether the key was open before the answers; `by`, who read; `numbers`, the same question over every cell, by numbers;
    `rows`, every place with what was said of it; `chance`, how often a coin does as well over the places by lot."""

    def __init__(self, key, answers, by):
        self.names, self.by, self.late, self.numbers, self.held = key['names'], by, bool(key.get('opened')), key.get('numbers'), key.get('held', '')
        table, self.checks, self.passed = count(key['rows'], {int(n): a[0] for n, a in answers.items()})
        kinds = sorted(table, key=lambda k: (ORDER.index(k.split(',')[0]), k))
        self.table = {k: dict(zip(('nearer', 'alike', 'farther', 'by numbers'), table[k])) for k in kinds} if self.passed else None
        self.rows = []
        for q in key['rows']:
            side, why = answers[str(q['n'])] if q['n'] is not None else ('alike', 'by numbers')
            is_new = None if side == 'alike' else (q['a'] if side == 'A' else 1 - q['a']) == 1
            self.rows.append({k: q[k] for k in ('n', 'x', 'y', 'kind', 'check', 'words', 'planes', 'shot') if k in q} | {
                'said': side, 'why': why, 'new is': ('alike' if is_new is None else 'nearer' if is_new else 'farther') if not q['check'] else ''})
        lot = (self.table or {}).get('by lot', {'nearer': 0, 'farther': 0})
        n = lot['nearer'] + lot['farther']
        self.chance = _by_chance(lot['nearer'], n) if n else 1.0

    def _checked(self):
        return '; '.join(f'{WHAT[k]}: {ok} of {n} right' for k, (ok, n) in self.checks.items())

    def __repr__(self):
        old, new = self.names
        out = [f'LATE: the key of this deck was open before its answers were filed. No reader was blind, and no count here is one.'] * self.late
        if not self.passed:
            return '\n'.join([*out, f'REFUSED, no counts: {self.by} failed the hidden checks. {self._checked()}. Whoever misses these misses '
                              'the real differences too, or sees some that are not there. Let somebody else read a new deck.'])
        out.append(f'"{new}" against "{old}", read by {self.by}. Nearer to the single shots, alike, farther:')
        for kind, t in self.table.items():
            out.append(f'  {(kind.upper() if kind.startswith("picked") else kind):<20} {t["nearer"]} nearer, {t["alike"]} alike, {t["farther"]} farther'
                       + (f', and {t["by numbers"]} not shown: alike by numbers' if t['by numbers'] else ''))
        out.append(f'  By lot, a coin does as well or as badly in {"under 1%" if self.chance < .01 else f"{self.chance:.0%}"} of cases. Only this line speaks for the whole picture.')
        out.append(f'Hidden checks passed. {self._checked()}.')
        if self.numbers:
            out += ['By numbers, over every cell:'] + ['  ' + line for line in told(self.numbers, self.names)]
        out.append(self.held + '.')
        out += [f'  {q["n"]}: {q["x"]}, {q["y"]} {q["kind"]}: {q["new is"]}' + (f'. {q["why"]}' if q['why'] else '')
                for q in self.rows if q['new is'] == 'farther']
        return '\n'.join(out)


def told(t, names):
    """The figures over every cell, in sentences."""
    old, new = names
    if 'why' in t:
        return [t['why']]
    out = [f'{t["cells"]:,} cells of the animal hold drawing: "{new}" is nearer by over {LEAD} of the noise at {t["nearer"]:,}, farther at '
           f'{t["farther"]:,}, else alike.',
           f'Without the {t["glint cells"]:,} cells where most of the change is a glint, which the finish lays anew: {t["nearer without glints"]:,} nearer, '
           f'{t["farther without glints"]:,} farther.',
           f'The check: "{old}" blurred by 1.5 px more is farther at {t["blurred farther"]:.0%} of them.']
    if 'grain' not in t:
        out.append(f'Grain is not told: only {t["flat cells"]} flat dark cells hold no drawing.')
    else:
        out.append(f'Grain in {t["flat cells"]:,} flat dark cells: "{new}" has {t["grain"]:.2f} times that of "{old}" at the middle, {t["worst grain"]:.2f} '
                   'times in the worst tenth. With more grain than before, some of what is nearer may be grain.')
    return out


# ---- the deck ----

class Deck:
    """A blind deck in a folder of its own. `cards`: how many there are; `files`, a picture for each; `page`, the same as one page for a
    telephone; `names`, the old picture and the new one; `filed`, whether its answers are in. `read(answers, by=...)` files the answers and
    gives the counts; `counts` gives them again; `key` tells what stood where, afterwards; `give_up()` opens the key before, and the deck
    says so for good; `sheet(out, ...)` writes the picture for your person."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder).resolve()
        note = self.folder / 'deck.json'
        note = ph.read(note, {}) if note.is_file() else {}
        if note.get('kind') != 'deck':
            raise FileNotFoundError(f'{self.folder.name} holds no deck of judge')
        self._note, self.cards, self._mark = note, note['cards'], note['mark']
        self.files = [str(self.folder / f'card-{n:02}.png') for n in range(1, self.cards + 1)]
        self.page = self.folder / 'page.html'
        self._key = self.folder / 'key.sealed'

    @property
    def filed(self):
        return (self.folder / 'answers.json').is_file()

    def _open(self):
        return _get_key(self._key, self._mark)

    def __repr__(self):
        if self.filed:
            return repr(self.counts)
        return (f'A deck of {self.cards} cards, not read yet: {self.files[0]} and on; for a telephone {self.page}.\n'
                'On each card: a single shot, then A, then B, and a second shot where the place is deep; above as it is, below 2 stops brighter.\n'
                'Say which side is NEARER TO THE SHOT in form, light and colour: "A", "B" or "alike". Grain that the shot has and a merge averages '
                'away counts for neither side; a thing that no shot has counts against its side. Without a shot, say which side is drawn '
                'better.\nSome cards are checks: a reader who fails them gets no counts. Look at every card before you answer, then\n'
                "  d.read({1: 'A', 2: ('alike', 'why'), 3: 'B', ...}, by='who read it')\n"
                'Once only: the key opens with it. Do not look for the key before: the deck would say so for good.')

    def _parsed(self, answers):
        if isinstance(answers, str):
            from .questions import _parsed
            answers = _parsed(answers, self._mark, self.cards)
        out, strange = {}, []
        for n, what in answers.items():
            side, why = (what if not isinstance(what, str) and len(what) == 2 else (what, ''))
            first, _, rest = str(side).strip().partition(' ')
            got = SIDES.get(first.strip('.,:;').lower())
            if got is None or not str(n).isdigit() or not 1 <= int(n) <= self.cards:
                strange.append(n)
            else:
                out[int(n)] = [got, ' '.join(f'{rest} {why or ""}'.split())]
        missing = [n for n in range(1, self.cards + 1) if n not in out and n not in strange]
        if strange or missing:
            raise ValueError(f"every card from 1 to {self.cards} needs 'A', 'B' or 'alike', and words after it if you like. "
                             + (f'Not understood: {", ".join(map(str, strange[:9]))}. ' if strange else '')
                             + (f'No answer yet: {", ".join(map(str, missing[:20]))}{" and more" if len(missing) > 20 else ""}. ' if missing else '')
                             + 'Nothing was filed')
        return {str(n): out[n] for n in sorted(out)}

    def read(self, answers, by='a reader who gave no name'):
        """File the answers and count them: {card: 'A', 'B' or 'alike'}, or (that, 'why'), or the text that the page gave. The hash of the
        answers is written first, then the answers, then the key is opened. Once: what was filed is not changed any more."""
        leaf.check_words(None, by=str(by))
        with closed.alone(self._key):
            if self.filed:
                raise ValueError('this deck was read, and its answers are filed: .counts gives what they say. Nothing is changed after the key was '
                                 'open. A slip is told in your own words, or a new deck is read')
            text = json.dumps({'by': str(by), 'answers': self._parsed(answers)}, indent=1, ensure_ascii=False).encode()
            sha, note = hashlib.sha256(text).hexdigest(), self.folder / 'answers-hash.txt'
            if note.is_file():                                                  # a program was ended between the two
                if note.read_text().strip() != sha:
                    raise ValueError('the hash of other answers was written for this deck before. It cannot be filed any more')
            else:
                with closed.new(note) as part:
                    part.write_text(sha + '\n')
            with closed.new(self.folder / 'answers.json') as part:
                part.write_bytes(text)
            key, cuts = self._open()
            key['filed'] = sha
            _put_key(self._key, self._mark, key, cuts)
        got = self.counts
        with closed.new(self.folder / 'record.json') as part:
            part.write_text(json.dumps(self._record(key), indent=1, ensure_ascii=False), 'utf-8')
        return got

    def _record(self, key):
        return {'kind': 'record of a deck', 'answers': json.loads((self.folder / 'answers.json').read_text('utf-8')), 'sha256': key['filed'], 'key': key}

    @property
    def counts(self):
        """What the filed answers say: see `Counts`."""
        if not self.filed:
            raise ValueError('nobody has read this deck: d.read(answers, by=...) files the answers, and then there is something to count')
        key, _ = self._open()
        return _counted(key, (self.folder / 'answers.json').read_bytes())

    @property
    def key(self):
        """What stood where, a line for each card. Not before the answers are filed."""
        if not self.filed:
            raise ValueError('the key opens when the answers are filed: d.read(answers, by=...). d.give_up() opens it now, and the deck says so for good')
        return self._open()[0]['rows']

    def give_up(self):
        """Open the key of a deck that nobody has read. Whatever is answered afterwards is LATE, and the deck says so for good."""
        with closed.alone(self._key):
            key, cuts = self._open()
            if not self.filed:
                key['opened'] = 'before the answers'
                _put_key(self._key, self._mark, key, cuts)
        return key['rows']

    def sheet(self, out, title='', prices=(), *, rows=12, size=100):
        """Write one tall picture for your person: a head that says who read and what came out, then the places in three columns, the old, the
        new and one single shot. PICKED places come first and are called so, then the first ones by lot, the largest, and what the new one
        does worse. `title`: the first line; `prices`: sentences of yours about what it costs; `rows`: the most places."""
        from .sheet import Cuts, sheet as write
        c = self.counts
        if not c.passed:
            raise ValueError(repr(c))
        key, cuts = self._open()
        old, new = c.names
        mine = [q for q in c.rows if not q['check'] and q['n'] is not None and q['shot']]
        kind = lambda k: [q for q in mine if q['kind'] == k]
        worse = [q for q in mine if q['new is'] == 'farther' and q['kind'] != 'picked']
        first = []                                                              # the ones that go on, the most needed first
        for q in [*kind('picked')[:6], *kind('by lot')[:4], *worse[:3], *kind('largest')[:3], *kind('by lot')[4:], *kind('largest')[3:]]:
            if q not in first:
                first.append(q)
        if not first:
            raise ValueError('no place of this deck has a single shot, so there is nothing to lay beside the two')
        came = {'nearer': 'the new one is nearer to the shot', 'alike': 'alike', 'farther': 'the new one is FARTHER from the shot'}
        name = {'picked': 'PICKED', 'by lot': 'BY LOT', 'largest': 'AMONG THE LARGEST CHANGES'}
        place = lambda q: (q in worse, ORDER.index(q['kind']) if q['kind'] != 'picked' else -1)
        title_of = lambda q: (('A PRICE. ' if q in worse else '') + f'{name.get(q["kind"], q["kind"].upper())}: ' + (
            f'{q["words"]}: ' if q.get('words') else '') + f'{came[q["new is"]]} ({q["x"]}, {q["y"]})', (q['x'], q['y']))
        lines = [title or f'{new} against {old}']
        if c.late:
            lines.append('LATE: the key was open before the answers. This was no blind read.')
        for k, words in (('by lot', 'At {} places drawn by lot'), ('largest', 'At the {} places that change most'), ('picked', 'At {} PICKED places')):
            if t := c.table.get(k):
                lines.append(f'{words.format(sum(t.values())) if sum(t.values()) > 1 else words.format(1).replace("places", "place")} the new one is nearer to the single shots at {t["nearer"] or "none"}, alike at '
                             f'{t["alike"] + t["by numbers"] or "none"}, farther at {t["farther"] or "none"}.')
        lines.append(f'Read by {c.by}, with the sides hidden. {sum(n for _, n in c.checks.values())} hidden checks were among the cards, and the '
                     'reader passed.')
        lines.append(('Rows marked PICKED were chosen by hand and are no average places. ' if kind('picked') else '')
                     + 'Rows BY LOT are the first that were drawn.')
        lines += [f'The price: {p}' for p in ([prices] if isinstance(prices, str) else prices)]
        many = sum(q['new is'] == 'farther' for q in c.rows)
        if many or not prices:
            lines.append(f'Worse than before at {many} of the places that were read.' if many else 'At no place that was read is it worse than before.')
        said = [w or 'nothing is noted of its light' for w in key['said']] + ['one placed plane of the capture, in the same light']
        for n in range(min(rows, len(first)), 0, -1):                           # a picture over 8,000 px is made smaller on its way: fewer rows
            order = sorted(first[:n], key=place)
            cut = lambda which: Cuts({(q['x'], q['y']): cuts[f'{q["n"]}-{which}'] for q in order}, tuple(key['size']), said[which], 'as it is')
            columns = {old: cut(0), new: cut(1), 'one single shot': cut(2)}
            with tempfile.TemporaryDirectory(prefix='.part-', dir=pathlib.Path(out).resolve().parent) as room:
                trial = write(pathlib.Path(room) / 'sheet.png', columns, [title_of(q) for q in order], size=size, head=lines, foot=key['held'] + '.')
            if trial.codes.shape[0] < TALL:
                break
        return write(out, columns, [title_of(q) for q in order], size=size, head=lines, foot=key['held'] + '.')


def _counted(key, text):
    if hashlib.sha256(text).hexdigest() != key.get('filed'):
        raise ValueError('the answers were changed after they were filed, or never were: they do not have the hash that the key holds. No counts')
    said = json.loads(text)
    return Counts(key, said['answers'], said['by'])


def _from_record(file):
    """The counts of a deck once more, out of its record alone."""
    note = json.loads(pathlib.Path(file).read_text('utf-8'))
    if note.get('kind') != 'record of a deck':
        raise ValueError(f'{pathlib.Path(file).name} is no record of a deck')
    text = json.dumps(note['answers'], indent=1, ensure_ascii=False).encode()
    return _counted(note['key'] | {'filed': note['sha256']}, text)


# ---- the cards ----

def _card(n, tiles):
    """One picture of a card: for each way a line of squares, 3 times as large, under their names."""
    rows = []
    for stops in WAYS:
        line = [_shown(c, _Codes, stops, None, None).repeat(3, 0).repeat(3, 1) for _, c in tiles]
        rows.append(np.hstack([np.pad(t, ((0, 6), (0, 8), (0, 0)), constant_values=GREY) for t in line]))
    head = np.full((30, rows[0].shape[1], 3), GREY, np.uint8)
    wide = rows[0].shape[1] // len(tiles)
    for q, (name, _) in enumerate(tiles):
        cv2.putText(head, f'{n}   {name}' if q == 0 else name, (6 + q * wide, 21), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 235, 130), 1, cv2.LINE_AA)
    return np.vstack([head, *rows])


def _middle(a, size):
    i, j = (a.shape[0] - size) // 2, (a.shape[1] - size) // 2
    return a[i:i + size, j:j + size]


def _spoilt(codes, check):
    a = codes.astype(np.float32)
    if check == 'blurred':
        a = cv2.GaussianBlur(a, (0, 0), 2, borderType=cv2.BORDER_REFLECT)
    else:
        n = len(a)                                                              # on the darkest spot near the middle, or a glint would hide it
        calm = cv2.GaussianBlur(a.max(-1), (0, 0), 6)[n // 2 - 25:n // 2 + 25, n // 2 - 25:n // 2 + 25]
        y, x = (v + n // 2 - 25 for v in np.unravel_index(int(calm.argmin()), calm.shape))
        i, j = np.mgrid[:n, :n]
        a += (40 * 257 * np.exp(-((i - y) ** 2 + (j - x) ** 2) / 72))[..., None]
    return np.round(np.clip(a, 0, 65535)).astype(np.uint16)


@call
def judge(out, pictures=None, *, shots=(), picked=(), seen=(), animal=None, settings=None, like=None, many=None, checks=4, size=90, lot=None, mb=24):
    """Has two renders read blind beside the single shots, at places drawn by lot, and counts.

    When: A cure is rendered. Is it nearer to what the camera saw, over the whole animal, for somebody who does not know which side it is?
    Changes: nothing of the photograph. It writes a new folder with the deck: cards, page and sealed key, and later the answers and a
        record. Delete the folder, and all of it is gone. An old one is never written over. Copies of a master go into BENCH_STORE
        while it runs and are deleted. It never asks.
    Group: Beside the calls
    Asked as: judge two renders, blind read, blind look, blind deck, is the cure better, nearer to the shot, nearer farther alike, review a
        render, verdict, count places, whole render against another, hidden checks, answer key, places by lot, compare two masters, compare
        two merges, compare two folds of a window
    Arguments:
        out (a new folder): where the deck goes. Without pictures it is an old one, or the record.json of one, and is opened again.
        pictures (two by name, the old one first): {'today': a, 'the cure': b}. Two masters: a .tiff, a folder with a master.tiff in it, or
            what stack gave. Or two finished pictures of full size: what develop gave, or files. Or two merges that lie over the
            place of one window: what fold gave, or light [i, j, 3].
        shots (kept windows, or their folders): where the single shots come from. They are only read, and none is filled. Without them
            every place is judged by form. For merges it is the one window that they are of.
        picked (places): (x, y), or ('why', (x, y)): shown and counted apart, as PICKED, also on the sheet for your person.
        seen (places): (x, y) that the reader knows already. No other place is drawn within 120 px.
        animal (a mask of the whole picture): where the animal is. Without it, it is told from Strehl's ground.
        settings (as in develop): what two masters are developed with, and the shots with them.
        like (a picture that develop gave): for finished files, whose master and settings the shots go through.
        many ({kind: how many}): in place of 10 'by lot', 10 'largest', 4 'flat dark', 3 'the ground', 4 'outside' the windows.
        checks (a count, 2 or more): how many of each hidden check. With fewer than 3 not one slip is forgiven.
        size (pixels): the side of a square on a card, 40 to 100. It is drawn 3 times as large.
        lot (a number): draws the same deck again. Whoever knows it can know the key; without it nobody does.
        mb (million bytes): the most that the page for a telephone may weigh.
    Example:
        import tempfile
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=700, store=m.store)
        d = judge(tempfile.mkdtemp() + '/deck', {'today': fold(w), 'no last clamp': fold(w, without='clamp')}, shots=w,
                  picked=[('a pit beside a mirror', m.places['pit'])], many={'by lot': 4, 'largest': 4})
        d                                                # look at every card, then answer them all at once:
        r = d.read({n: 'alike' for n in range(1, d.cards + 1)}, by='somebody who looked at nothing')
        r                                                # refused, for the hidden checks were not seen
        r.passed
    Gives: a deck: .files, a picture for each card; .page, one page for a telephone, whose text d.read takes; .cards, how many. A card shows
        the shot that is sharpest there, A, B, and a second shot where the place is deep, as it is and 2 stops brighter.
        d.read(answers, by=...) writes the hash of the answers, then the answers, then opens the key, once. It gives the counts: .table, {kind:
        nearer, alike, farther, by numbers}, for the second picture; .checks; .passed; .rows, every place with the reader's words;
        .numbers, the same over every cell; .chance. After it, d.counts and d.key tell the same again, and record.json in the folder
        lets anybody count once more: judge('deck/record.json').
        d.sheet('new.png', title='...', prices=['...']) writes the picture for your person, under 8,000 px high: a head with the counts and
        who read, then the PICKED places, the first ones by lot, and what became worse.
        How it draws: cells of 40 px. 'by lot' any cell of the animal, each with the same chance: only this speaks for the whole. 'largest':
        where the two differ most as shown, by turns in smooth light and in fine drawing: the best and the worst that it does. 'flat dark' and 'the
        ground' show veils and grain. 'outside': the animal beyond the windows, by form. A place where the two differ by no more than 3 of 255 is
        not shown, and is counted as alike by numbers.
        Hidden checks: one picture on both sides; one side blurred by 2 px; one side with a false light; some places twice with the sides
        changed. One slip is forgiven among the first, one among the second and third together, and one place that turns round. Else
        there are no counts at all.
        ONE display: two masters are developed with the first one's black, white, ground key and colour limit, and so are the shots, for another
        white lightens a whole picture and is no matter of a place. The counts say what the second one measured for itself.
        .numbers can be fooled. Towards nearer: grain that stands as in the two shots reads as drawing, and a picture that leans on few shots has
        more of it, so the grain of flat dark cells stands beside it; and where the drawing is faint a smoother picture stands nearer to noisy
        shots than a true one. Towards farther: grain of its own that no shot has. Both ways: a cell that is mostly a glint, which the finish lays
        anew; those are told apart. If the first picture blurred by 1.5 px is not farther at most cells, no figure is told.
    Costs: masters of 60 million pixels: three or four whole develops, each with its turn on the card as `develop` takes it, and one pass over the
        planes of each window. Merges need no program. The deck takes some 30 MB, and with masters 2 GB in BENCH_STORE while it runs.
    Cannot: make a reader blind who has seen the cure: name those places in seen=, or let somebody else read. Hide the key from whoever reads
        this program's text: it is sealed against chance and searching, not locked, and what looks into it by d.give_up() is marked LATE
        for good. Show shots of a stack of single shots, or of a picture that was cut or turned. Hold the light of two finished files alike:
        it develops only masters. Know that a window has the placement of the render: fill it with the same map.
        Say how much a person will see on the whole screen: these are squares of 90 px.
    Near: blind, sheet, drawing, price, renders
    """
    file = pathlib.Path(out)
    if pictures is None:
        return _from_record(file) if file.suffix == '.json' else Deck(file)
    if not isinstance(pictures, dict) or len(pictures) != 2:
        raise ValueError("two pictures by name, the old one first: {'today': a, 'the cure': b}")
    names = [str(n) for n in pictures]
    many = MANY | (many or {})
    strange = set(many) - set(MANY)
    if strange or any(not isinstance(v, int) or v < 0 for v in many.values()):
        raise ValueError(f'many= says how many of {", ".join(MANY)}, whole numbers' + (f'; not {", ".join(map(str, strange))}' if strange else ''))
    if not isinstance(checks, int) or checks < 2:
        raise ValueError('checks= is 2 or more: without hidden checks a reader who looks at nothing would be counted')
    if not 40 <= size <= 100:
        raise ValueError(f'size={size}: a square on a card is 40 to 100 pixels')
    picked = [(p[0], p[1]) if isinstance(p[0], str) else ('', p) for p in picked]
    leaf.check_words(None, names=' '.join(names), picked=' '.join(words for words, _ in picked))
    if file.exists():
        raise FileExistsError(f'{file} is there already: take a new name')
    closed.refuse(file)
    if not file.parent.is_dir():
        raise FileNotFoundError(f'{file.parent}: no such folder')
    given = [shots] if isinstance(shots, (str, pathlib.Path)) or hasattr(shots, 'folder') else list(shots)
    secret = secrets.randbits(96) if lot is None else lot
    (ph.home() / 'tmp').mkdir(parents=True, exist_ok=True)
    room = pathlib.Path(tempfile.mkdtemp(prefix='judge-', dir=ph.home() / 'tmp'))
    try:
        merges = all(isinstance(getattr(p, 'light', p), np.ndarray) and not isinstance(p, ph.Stack) and
                     getattr(p, 'light', p).dtype.kind == 'f' for p in pictures.values())
        windows = [_window(w, None) for w in given] if merges else given
        pair = _pair(pictures, windows, settings, like, room)
        windows = [_window(w, pair.size) for w in windows]
        for w in windows:
            size_ = tuple(w._size[::-1] if w.turn % 2 else w._size)
            if size_ != tuple(pair.size):
                raise ValueError(f'a window of a picture of {size_} is not of one of {tuple(pair.size)}, or lies turned: open it with turn=')
        if windows and not merges and pair.base is None:
            raise ValueError('single shots go through the settings of the finished picture, and of a bare file nobody knows them: name the picture '
                             'that develop gave, like=develop(S, settings). Without shots= the places are judged by form')
        parts = _deck(pair, windows, picked, seen, animal, many, checks, size, np.random.default_rng(secret), room, merges)
        del pair.codes
        return _write(file, parts, secret, mb)
    finally:
        shutil.rmtree(room, ignore_errors=True)


def _deck(pair, windows, picked, seen, animal, many, checks, size, r, room, merges):
    W, H = pair.size
    mask, how = _animal(pair, animal)
    ny, nx = H // CELL, W // CELL
    ys, xs = np.arange(ny) * CELL + CELL // 2, np.arange(nx) * CELL + CELL // 2
    half = CROP // 2
    within = lambda x, y, w, h: ((ys - half >= y) & (ys + half <= y + h))[:, None] & ((xs - half >= x) & (xs + half <= x + w))[None]
    rect = (*pair.corner, pair.codes[0].shape[1], pair.codes[0].shape[0])
    whole = within(*rect)
    reach = [(*w.wide.where(0, 0), *w.wide.shape[::-1]) for w in windows]
    good = np.any([within(*q) for q in reach], 0) & whole if windows else whole
    if not good.any():
        raise ValueError('no place of these pictures lies in the windows, or the place is smaller than 120 px')
    for words, (x, y) in picked:
        if not (rect[0] + half <= x <= rect[0] + rect[2] - half and rect[1] + half <= y <= rect[1] + rect[3] - half):
            raise ValueError(f'the picked place {x}, {y} is outside the picture, or nearer than {half} px to its edge')
    parts = _parts(pair, good)
    places, tests = _drawn_by_lot(r, parts, mask, seen, many, checks, picked, (good, whole if windows else None),
                                  SPREAD if min(rect[2:]) > 3000 else FAR)
    if sum(q['kind'] != 'picked' for q in places) == 0 or len(tests) < 3 * checks:
        raise ValueError(f'only {len(places)} places and {len(tests)} hidden checks were found on the animal, which is {how}: name it with animal=, or '
                         'open a larger place')
    covers = lambda q, w: w[0] + half <= q['x'] <= w[0] + w[2] - half and w[1] + half <= q['y'] <= w[1] + w[3] - half
    for q in places + tests:
        q['window'] = next((k for k, w in enumerate(reach) if covers(q, w)), None)
        q['shot'] = q['window'] is not None
        i, j = q['y'] - pair.corner[1] - half, q['x'] - pair.corner[0] - half
        q['cuts'] = [np.array(p[i:i + CROP, j:j + CROP]) for p in pair.codes]
    figures, patches = [], []
    matrix = _matrix([w.wide for w in windows], pair) if windows else None
    for k, w in enumerate(windows):
        here = [q for q in places + tests if q['window'] == k]
        got = _Shots(w, [(q['x'], q['y']) for q in here], cells=pair.light is not None)
        got.matrix = matrix
        if pair.light is not None:
            f = _by_numbers(got, pair, rect)
            i0, j0 = got.at
            a, b = got.cells
            for n in ('real', 'flat'):                                          # each cell once, and on the animal
                f[n] &= _on(mask, ny, nx)[i0:i0 + a, j0:j0 + b] & ~_others(reach[:k], ys, xs)[i0:i0 + a, j0:j0 + b]
            figures.append(f)
        x0, y0 = got.w.where(0, 0)
        read = {}
        for q, (one, two) in zip(here, got.planes):
            q['planes'] = [got.w.numbers[p] for p in (one, two) if p is not None]
            for slot, p in enumerate((one, two)):
                if p is not None:
                    read.setdefault(p, []).append((q, slot))
        for p, wants in sorted(read.items()):
            light = got.w.planes[p]
            for q, slot in wants:
                i, j = q['y'] - y0 - half, q['x'] - x0 - half
                patches.append((q, slot, np.ascontiguousarray(light[i:i + CROP, j:j + CROP]) @ got.matrix))
        del got
    _through(pair, patches, room, merges)
    return pair, places, tests, _summed(figures, pair), how, mask, size, r, bool(windows), good


def _on(mask, ny, nx):
    return _in_cells(cv2.erode(mask.astype(np.uint8), np.ones((3, 3), np.uint8)), ny, nx, np.min) > 0


def _others(rects, ys, xs):
    out = np.zeros((len(ys), len(xs)), bool)
    for x, y, w, h in rects:
        out |= ((ys >= y + 20) & (ys < y + h - 20))[:, None] & ((xs >= x + 20) & (xs < x + w - 20))[None]
    return out


def _through(pair, patches, room, merges):
    """The single shots as the first picture's settings show them. Squares that would touch go into another copy of the master."""
    if merges:
        for q, slot, light in patches:
            q['cuts'].append(pair.show(light))
        return
    left = patches
    for q, slot, _ in patches:
        q['shots'] = [None, None]
    while left:
        now, later = [], []
        for p in left:
            (now if all(max(abs(p[0]['x'] - o[0]['x']), abs(p[0]['y'] - o[0]['y'])) >= CROP for o in now) else later).append(p)
        half = CROP // 2

        def put(up):
            for q, _, light in now:
                up[q['y'] - half:q['y'] + half, q['x'] - half:q['x'] + half] = light
        codes = _laid(pair.base, put, room)
        for q, slot, _ in now:
            q['shots'][slot] = np.array(codes[q['y'] - half:q['y'] + half, q['x'] - half:q['x'] + half])
        path = codes.filename
        del codes
        closed.patiently(lambda: os.unlink(path))
        left = later
    for q in {id(p[0]): p[0] for p in patches}.values():
        q['cuts'] += [c for c in q.pop('shots') if c is not None]


def _summed(figures, pair):
    if not figures:
        return None
    all_ = lambda n: np.concatenate([f[n][f['real']] for f in figures])
    d, worse, glints = all_('first'), all_('blurred'), all_('glints')
    if len(d) < 20:
        return {'why': f'Only {len(d)} cells of the animal hold drawing in the windows: too few for a figure.'}
    share = float((worse > LEAD).mean())
    if share < .5:
        return {'why': f'No figure is told: "{pair.names[0]}" blurred by 1.5 px more is farther at only {share:.0%} of the cells, so this measure is blind here.'}
    out = {'cells': len(d), 'nearer': int((d < -LEAD).sum()), 'farther': int((d > LEAD).sum()), 'glint cells': int(glints.sum()),
           'nearer without glints': int((d < -LEAD)[~glints].sum()), 'farther without glints': int((d > LEAD)[~glints].sum()), 'blurred farther': share,
           'flat cells': int(sum(f['flat'].sum() for f in figures))}
    if out['flat cells'] >= 20:
        a, b = (np.concatenate([f['grain'][n][f['flat']] for f in figures]) for n in (0, 1))
        ratio = b / np.maximum(a, 1e-6)
        out |= {'grain': float(np.median(ratio)), 'worst grain': float(np.quantile(ratio, .9))}
    return out


def _write(file, parts, secret, mb):
    from .questions import questions
    pair, places, tests, figures, how, mask, size, r, windows, good = parts
    show = lambda q: max(int(np.abs(_shown(a, _Codes, s, None, None).astype(int) - _shown(b, _Codes, s, None, None)).max())
                         for s in WAYS for a, b in [[_middle(c, size) for c in q['cuts'][:2]]])
    rows, cuts = [], {}
    for q in places:
        q |= {'check': '', 'a': int(r.integers(2))}
        q['shown'] = show(q)
    seen_ones = [q for q in places if q['shown'] > ALIKE]
    turns = {k: [int(v) for v in r.permutation(np.arange(len(tests) // 3 + 1) % 2)] for k in FALSE}
    for q in tests:
        which, bad = int(r.integers(2)), turns[q['kind']].pop() if q['kind'] in turns else 0
        side = q['cuts'][which]
        q |= {'check': q['kind'], 'a': which, 'false': '' if q['kind'] == 'twin' else 'AB'[bad]}
        q['sides'] = [side, side]
        if q['kind'] != 'twin':
            q['sides'][bad] = _spoilt(side, q['kind'])
    again = []
    for k in r.permutation(len(seen_ones))[:len(tests) // 3]:
        q = seen_ones[k]
        again.append(q | {'check': 'again', 'a': 1 - q['a'], 'twice': q})
    cards = [*seen_ones, *tests, *again]
    cards = [cards[k] for k in r.permutation(len(cards))]
    for n, q in enumerate(cards, 1):
        q['n'] = n
    mark = secrets.token_hex(4)
    mark = mark[:3] + secrets.choice('abcdef') + mark[4:]
    with tempfile.TemporaryDirectory(prefix='.part-', dir=file.parent) as made:
        made = pathlib.Path(made) / file.name
        made.mkdir()
        asks = []
        for q in cards:
            sides = q.get('sides') or [q['cuts'][q['a']], q['cuts'][1 - q['a']]]
            shots = q['cuts'][2:]
            tiles = [*zip(['one single shot'], shots), ('A', sides[0]), ('B', sides[1]), *zip(['a second shot'], shots[1:])]
            codes = _card(q['n'], [(name, _middle(c, size)) for name, c in tiles])
            from .detail import save_png
            save_png(codes, made / f'card-{q["n"]:02}.png')
            asks.append(('Which side is nearer to the single shot?' if shots else 'No shot here. Which side is drawn better?', ['A', 'B', 'alike'], codes))
            if not q['check']:
                cuts |= {f'{q["n"]}-{k}': c for k, c in enumerate(q['cuts'][:3])}
        with _quiet():
            asked = questions(made / 'page.html', asks, mb=mb, foot='Two versions of one picture, A and B, beside a single shot of the camera. Above as it is, '
                              'below brighter. Tap the side that is more like the shot in form, light and colour, or "alike". Grain that only the shot has '
                              'counts for neither. A thing that no shot has counts against its side. Please answer every card: some are checks.')
        text = (made / 'page.html').read_text('utf-8').replace(asked._mark, mark)
        (made / 'page.html').write_text(text, 'utf-8', newline='\n')
        (made / 'page.json').unlink()
        for q in [*places, *tests, *again]:
            row = {k: q[k] for k in ('x', 'y', 'kind', 'check', 'a', 'words', 'false', 'planes', 'window', 'shot', 'shown') if k in q}
            rows.append({'n': q.get('n')} | row | ({'of': q['twice']['n']} if 'twice' in q else {}))
        key = {'names': pair.names, 'lot': str(secret), 'size': list(pair.size), 'rows': rows, 'numbers': figures, 'held': pair.held, 'said': pair.said,
               'of': pair.of, 'animal': how, 'covered': round(float((_on(mask, *good.shape) & good).sum() / max(_on(mask, *good.shape).sum(), 1)), 3)}
        _put_key(made / 'key.sealed', mark, key, cuts)
        (made / 'deck.json').write_text(json.dumps({'kind': 'deck', 'form': 1, 'cards': len(cards), 'mark': mark}), 'utf-8')
        os.rename(made, file)
    by = {k: sum(q['kind'] == k for q in places) for k in ORDER}
    print(f'{file}: {len(cards)} cards. {", ".join(f"{n} {k}" for k, n in by.items() if n)}; {len(places) - len(seen_ones)} of them alike by numbers and '
          f'not shown; {len(tests) + len(again)} hidden checks. The animal: {how}.' + (f' The windows hold {key["covered"]:.0%} of it.' if windows else ' No single shots.'))
    print(pair.held + '.')
    return Deck(file)


def _quiet():
    import contextlib
    return contextlib.redirect_stdout(io.StringIO())

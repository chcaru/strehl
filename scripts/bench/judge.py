"""judge: two renders of one photograph, read blind beside the single shots, with checks that a careless reader fails.

Every review wrote its own blind read, so no two results could be laid side by side. The parts come from those: the places, the shots
and the checks of `qf-second`, the filed hash of `reviews/qf-pitcard/scarab3` (experiments/quality-fixes-2026-12-18)."""
import gc
import hashlib
import io
import json
import math
import os
import pathlib
import re
import secrets
import shutil
import tempfile
import time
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
FAINT = 1                       # of 255, at the mean: a place that parts by less is shown brighter on the sheet
ALIKE = 3                       # of 255: two sides that part by no more in either row are not shown
CROP = 120                      # pixels that are kept of each place; a card shows fewer
ROUND = 48                      # pixels: the square in which a place's sharpest shot is chosen
PLANES = 3                      # a second shot is shown where the ring round the place is sharp further away than this
OFF = 40                        # pixels from the animal to the ground's places
SAME = .9                       # by numbers only cells count whose two shots are alike to this
LEAD = .25                      # noises: by so much a cell is nearer or farther, by numbers
SLIGHT = .7                     # pixels of blur: the size of a harm that the figure by numbers must call one, on this deck, or it is not told
MOVED, RIGHT = .2, 4            # of the cells so many must read farther under it, and so many times as many as nearer
STRONGER = .03                  # two pictures whose strength of drawing, against the shots, parts by this are not equally strong
FLAT = 20                       # flat dark cells, or nothing is said of grain
GRAIN = (.8, .6, .75), .35      # a kept plane's own grain in red, green and blue, of the noise of one pixel, and its softness in pixels: measured
FORM = .6                       # so far the smooth light of a window follows the photograph's, or it is not of it
GREY = 60
NAMED = 'the mask that was given'
TALL = 8000                     # pixels: a sheet for a telephone is no higher
SIDES = {'a': 'A', 'b': 'B', 'alike': 'alike', 'same': 'alike', '-': 'alike', 'none': 'alike'}
FALSE = ('blurred', 'planted')
BLURS, SEEN = (2, 3, 5), 4      # pixels of blur, the first that shows; and so many of 255 the spoilt side must part from the other, by its middle square
WHAT = {'twin': 'one picture on both sides', 'blurred': 'one side blurred', 'planted': 'a false light on one side',
        'again': 'a place shown a second time', 'grain': 'grain of a single shot added to one side'}


# ---- what is judged ----

class _Pair:
    """The two pictures as they are shown: `codes`, each 16 bits [y, x, 3], upright; `corner`, the address of their first pixel;
    `size`, of the whole picture; `where`, what a place is drawn from, where that is not all of it; `knows`, whether the whole animal is known; `light(n, rect)`, their light before the display, or None; `base`, the picture that the single
    shots go through; `masters`, the photographs whose light a window is laid on."""
    base = light = matrix = None
    rim = 0                                             # pixels round a shot's square that go through the finish with it
    one_light = knows = True
    corner, where, masters = (0, 0), '', ()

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
    from .through import RIM, Through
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
        pair.base, pair.masters = develop(S, settings), (S, other)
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
        pair.where = 'this place'
        pair.held = f'Both are merges before the tone, under the white of "{names[0]}"'
        pair.of = [hashlib.sha256(np.ascontiguousarray(a)).hexdigest() for a in lights]
        from .sheet import _of
        pair.said = [str(_of(p, w)[2]()) for p in what]
    elif any(masters) or any(isinstance(p, np.ndarray) and p.dtype.kind == 'f' for p in what):
        raise ValueError('the two are not of one kind: give two masters, two finished pictures, or two merges of one window')
    else:
        if settings is not None:
            raise ValueError('settings= is for masters. These are finished: name the picture whose settings the single shots shall go through, like=')
        base = like if like is not None else what[0] if isinstance(what[0], (Picture, Through)) else None
        if base is not None and not isinstance(base, (Picture, Through)):
            raise ValueError('like= is a picture that develop gave, or what through gave')
        if isinstance(base, Through):
            base = base.bare
        elif base is not None and base.code:
            base = Picture(base.S, base.settings, full=True)
        pair.base, pair.codes, pair.of = base, [], []
        for p in what:
            if isinstance(p, Through):
                if p.bare.key != base.key:
                    raise ValueError('the pictures went through two finishes, or are of two merges: the same thing has another place and another look in them')
                a, pair.corner = p.codes, p.corner
                pair.of.append(p.key)
            elif isinstance(p, (Picture, Finished)):
                a = p.whole()
                pair.of.append(p.key)
            elif isinstance(p, np.ndarray):
                if p.dtype not in (np.uint8, np.uint16) or p.ndim != 3 or p.shape[2] != 3:
                    raise ValueError(f'a finished picture is 8 or 16 bits [y, x, 3], not {p.dtype} {p.shape}')
                a = p
                pair.of.append(hashlib.sha256(np.ascontiguousarray(p)).hexdigest())
            else:
                if not pathlib.Path(p).is_file():
                    raise FileNotFoundError(f'{pathlib.Path(p).name} is no master, no finished picture and no folder with a master.tiff')
                a = _image(pathlib.Path(p))
                pair.of.append(ph.fingerprint(p))
            pair.codes.append(a if a.dtype == np.uint16 else a.astype(np.uint16) * 257)
        pair.size = pair.codes[0].shape[1::-1]
        if isinstance(base, Through):
            if not all(isinstance(p, Through) for p in what):
                raise ValueError('what through gave has a frame of its own: give two of those, t and t.lay(...)')
            pair.size, pair.rim = tuple(base.S.size), RIM
        elif pair.codes[1].shape != pair.codes[0].shape:
            raise ValueError(f'the pictures are {pair.size} and {pair.codes[1].shape[1::-1]} pixels: the same x, y is not the same place in them')
        if base is not None and base.S.size != pair.size:
            raise ValueError(f'the pictures are {pair.size}, and the photograph of like= is {base.S.size}: a cut or turned file is not judged')
        pair.held = 'Both were finished before: nothing here holds their black and white alike'
        pair.one_light = False
        pair.said = [repr(p) if isinstance(p, Through) else str(its_light(p)) for p in what]
    return pair


def _window(w, size):
    """A kept window, whole with its border, that lies in a picture of this size."""
    from . import Window
    if isinstance(w, (str, pathlib.Path)):
        if size is None:
            raise ValueError('for two merges give the window itself, shots=w: its folder does not say which way up it was opened')
        w = Window(w, turn=1)
        if tuple(w._size) == tuple(size):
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
        return cv2.resize(np.ascontiguousarray(m), small, interpolation=cv2.INTER_AREA) > .5, NAMED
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
    """[{'x', 'y', 'kind'}], and places for the hidden checks, up to three for each: not every place shows a blur. A cell is a place, and its
    middle the address."""
    known = [(int(x), int(y)) for x, y in seen]
    taken = list(known)
    middle = lambda cell: (int(cell[1] * CELL + CELL // 2), int(cell[0] * CELL + CELL // 2))
    clear = lambda p, of, far: all(max(abs(p[0] - x), abs(p[1] - y)) >= far for x, y in of)
    free = lambda p, far: clear(p, taken, far) and clear(p, known, FAR)
    ny, nx = animal.shape[0] // (CELL // 8), animal.shape[1] // (CELL // 8)
    m = animal.astype(np.uint8)
    on = _in_cells(cv2.erode(m, np.ones((3, 3), np.uint8)), ny, nx, np.min) > 0                     # 8 px inside
    off = _in_cells(cv2.dilate(m, np.ones((2 * OFF // 8 + 1,) * 2, np.uint8)), ny, nx, np.max) == 0
    good, reach = inside
    out = [{'x': int(x), 'y': int(y), 'kind': 'picked', 'words': words} for words, (x, y) in picked]
    taken += [(q['x'], q['y']) for q in out]

    def take(kind, order, n):
        got = []
        for cell in order:
            p = middle(cell)
            if len(got) >= n:
                break
            if free(p, FAR):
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
                if free(p, BESIDE) and clear(p, big, spread):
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
        for kind, which in (('twin', pool), ('blurred', rich), ('planted', calm), *([('grain', pool)] if reach is not None else [])):
            take(kind, lot(which), checks)
            there = {(q['x'], q['y']) for q in out}                             # the spare ones, and all of a small animal: these may touch others
            for cell in lot(which if which.any() else pool):
                if sum(q['kind'] == kind for q in out) >= 3 * checks:
                    break
                if middle(cell) not in there and clear(middle(cell), known, FAR):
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
        self.real = (best > floor) & (self.alike > SAME) if cells else None      # planes that part are no measure: their mean is soft
        self.none = (best < floor) & (self.alike < .5) if cells else None       # no two planes share anything there
        self.planes = []

        def sharper(way, q):                                                    # of the two that share most, the one that has more of its own
            k = int(share[way, q].argmax())
            return k + int(k + 1 < n and own[way, q, k + 1] > own[way, q, k])
        for q in range(len(places)):
            one, two = sharper(0 if share[0, q].max() > floor else 2, q), sharper(1, q)
            self.planes.append((one, two if share[1, q].max() > floor and abs(one - two) > PLANES else None))


def _samples(w, masters):
    """Smooth light of a window's own merge, and of the same places in each master, with all glints left out: those the finish lays
    anew. So smooth that a softer merge has the same: else its softness would go into the colours."""
    whole = np.ascontiguousarray(w.whole)
    x, y = w.where(0, 0)
    h, wide = w.shape
    top = whole.max(-1)
    lit = top[::8, ::8][top[::8, ::8] > 20]
    limit = max(2000., 4 * float(np.median(lit))) if lit.size else 2000.
    calm = (cv2.dilate(top, np.ones((33, 33), np.uint8)) < limit).astype(np.float32)
    smooth = lambda a: cv2.GaussianBlur(a, (0, 0), 12)[8::16, 8::16]
    share = smooth(calm)
    even = lambda v: np.stack([smooth(v[..., c] * calm) for c in range(3)], -1) / np.maximum(share, 1e-6)[..., None]
    a = even(whole)
    ok = (share > .5) & (a.min(-1) > 5)
    if ok.sum() < 50:
        raise ValueError(f'the window at {x}, {y} holds too little light to be laid on the photograph')
    return a[ok], [even(np.array(np.rot90(ph.opened(S.master), S.turn)[y:y + h, x:x + wide], np.float32))[ok] for S in masters]


def _matrix(windows, pair):
    """The camera's colours to those of the masters' light: one matrix for all windows, for they are of one capture, and the same whichever
    master comes first: the one that the windows fit better gives it. A window that follows neither is not of this photograph."""
    if pair.base is None:
        return np.eye(3, dtype=np.float32)
    each = [_samples(w, pair.masters or (pair.base.S,)) for w in windows]
    off = lambda a, b, m: np.abs(a @ m - b).max(-1) / np.maximum(b.mean(-1), 1e-6)
    a, tries = np.concatenate([e[0] for e in each]), []
    s = 1 / np.maximum(a.mean(-1, keepdims=True), 5)
    for n in range(len(each[0][1])):
        b, use = np.concatenate([e[1][n] for e in each]), np.ones(len(a), bool)
        for _ in range(6):                                                      # what the finish changed stands far off, and leaves
            m = np.linalg.lstsq((a * s)[use], (b * s)[use], rcond=None)[0].astype(np.float32)
            d = off(a, b, m)
            use = d <= np.quantile(d, .6)
        tries.append((float(np.median(d)), n, m))
    _, best, m = min(tries, key=lambda t: t[0])

    def alike(a, b):                                                            # the smooth light of all three colours, not one that may be near 0
        a, b = (np.log(np.maximum(v.mean(-1), .05 * np.median(v.mean(-1)))) for v in (a, b))
        return float(np.nan_to_num(np.corrcoef(a, b)[0, 1]))
    for w, (a, bs) in zip(windows, each):
        at, form, left = ', '.join(map(str, w.where(0, 0))), max(alike(a, b) for b in bs), float(np.median(off(a, bs[best], m)))
        if form < FORM:
            raise ValueError(f'the window at {at} is not of this photograph, or lies turned: light and dark lie elsewhere in it '
                             f'(alike to {form:.2f} of 1, and {FORM} is asked)')
        if not left < .1:
            raise ValueError(f'the window at {at} shows the same thing, but its light stands {left:.0%} off {"both masters" if len(bs) > 1 else "the master"} at the '
                             'middle: a finish or a cure has changed the light of the picture, and a single shot cannot be shown in it. Without '
                             'shots= the places are judged by form')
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
    smooth, fine, slight, plain = [], [], [], None
    for n in (0, 1):
        full = np.full((h, wide), np.nan, np.float32)
        green = (pair.light(n, ax, ay, bw, bh) @ back)[..., 1]
        bent = steady(green)
        part = np.s_[ay - y0:ay - y0 + bh, ax - x0:ax - x0 + bw]
        full[part] = _blur(bent, 1.2)
        smooth.append(full.copy())
        full[part] = _blur(steady(_blur(green, SLIGHT)), 1.2)                   # a harm befalls the light, not what the eye of this measure makes of it
        slight.append(full.copy())
        full[part] = _band(bent)
        fine.append(np.sqrt((grid(full) ** 2).mean((1, 3))))
        if n == 0:
            plain = np.full((h, wide), 0, np.float32)
            plain[part] = green
            full[part] = _blur(bent, math.hypot(1.2, 1.5))
            worse = full
    shots = (got.first + got.second) / 2
    off = [np.sqrt((grid(a - shots) ** 2).mean((1, 3))) for a in (*smooth, worse, *slight)]
    clear = lambda a: a - _blur(a, 6.)
    theirs, strong = clear(shots), []                                           # how strongly each is drawn, in the shots' own drawing
    for a in smooth:
        mine = clear(np.nan_to_num(a))
        strong.append((grid(mine ** 2).mean((1, 3)) / np.maximum(grid(mine * theirs).mean((1, 3)), 1e-6)))
    change = grid(smooth[1] - smooth[0]) ** 2
    light = grid(plain).swapaxes(1, 2).reshape(ny, nx, -1)
    level = np.median(light, -1)
    glint = (light > np.maximum(4 * level, 50)[..., None]).reshape(ny, nx, CELL, CELL).swapaxes(1, 2)
    glints = (change * glint).sum((1, 3)) > .5 * np.maximum(change.sum((1, 3)), 1e-9)
    whole = np.isfinite(off[0])
    return {'real': got.real & whole, 'first': off[1] - off[0], 'blurred': off[2] - off[0], 'slight': [off[3] - off[0], off[4] - off[1]], 'strong': strong, 'glints': glints & (change.sum((1, 3)) > 0),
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
                     else said(q) != q['false'] if q['check'] == 'grain'            # it voids nothing: it says how to read "nearer"
                     else None in (new(q), new(by_n[q['of']])) or new(q) == new(by_n[q['of']]))
            one = checks.setdefault(q['check'], [0, 0])
            one[0] += right
            one[1] += 1
    wrong = {k: n - ok for k, (ok, n) in checks.items()}
    false = [checks[k][1] for k in FALSE if k in checks]
    few = lambda n: 1 if n >= 3 else 0                                          # slips that are allowed among so many
    passed = (wrong.get('twin', 1) <= few(checks.get('twin', (0, 0))[1]) and sum(false) > 0
              and sum(wrong.get(k, 0) for k in FALSE) <= few(min(false)) and wrong.get('again', 0) <= few(checks.get('again', (0, 0))[1]))
    return table, {k: tuple(v) for k, v in checks.items()}, passed


ORDER = ('by lot', 'largest', 'flat dark', 'the ground', 'outside', 'picked')


class Counts:
    """What a reader found. `table`: {kind of place: {'nearer', 'alike', 'farther', 'by numbers'}}, how often the new picture was nearer to
    the single shots than the old one, or drawn better where the kind says "by form"; None where the reader failed the hidden checks.
    `checks`: {check: (right, of how many)}; `passed`, which does not hang on 'grain'; `before`, how many decks of this pair the reader had
    read, None where nobody said; `late`, whether the key was open before the answers; `by`, who read; `rows`, every
    place and check with what was said of it; `numbers`, the same question by numbers, over the cells of the windows that two shots show alike, None where the reader failed;
    `chance`, how often a coin does as well over the places by lot, None where they say nothing; `covered`, the share of the animal, or of the part named, that
    the places by lot were drawn from, None where only a place of it was seen."""

    def __init__(self, key, answers, by, before=None):
        self.before = before
        self.origin = key.get('origin', [])
        self.names, self.by, self.late, self.held = key['names'], by, bool(key.get('opened')), key.get('held', '')
        self.covered, self.where = key.get('covered', 1.), key.get('where', '')
        self.whom = 'part named' if key.get('animal') == NAMED else 'animal'    # a mask may name a part, and nobody knows whether it does
        table, self.checks, self.passed = count(key['rows'], {int(n): a[0] for n, a in answers.items()})
        kinds = sorted(table, key=lambda k: (ORDER.index(k.split(',')[0]), k))
        self.table = {k: dict(zip(('nearer', 'alike', 'farther', 'by numbers'), table[k])) for k in kinds} if self.passed else None
        self.numbers = key.get('numbers') if self.passed else None
        self.rows = []
        for q in key['rows']:
            side, why = answers[str(q['n'])] if q['n'] is not None else ('alike', 'by numbers')
            is_new = None if side == 'alike' else (q['a'] if side == 'A' else 1 - q['a']) == 1
            self.rows.append({k: q[k] for k in ('n', 'x', 'y', 'kind', 'check', 'words', 'planes', 'shot') if k in q} | {'said': side, 'why': why} | (
                {'new is': 'alike' if is_new is None else 'nearer' if is_new else 'farther'} if self.passed and not q['check'] else {}))
        lot = [t for k, t in (self.table or {}).items() if k.startswith('by lot')]
        won, n = sum(t['nearer'] for t in lot), sum(t['nearer'] + t['farther'] for t in lot)
        self.chance = _by_chance(won, n) if n else None

    def _checked(self):
        return '; '.join(f'{WHAT[k]}: {ok} of {n} right' for k, (ok, n) in self.checks.items() if k != 'grain')

    def _grain(self):
        """What this reader did with grain that was added on purpose."""
        if 'grain' not in self.checks:
            return 'Whether this reader takes added grain for drawing was not tried.'
        ok, n = self.checks['grain']
        return (f'This reader took added grain for drawing at {n - ok} of {n}: read "nearer" with that.' if ok < n else
                f'This reader took added grain for drawing at none of {n}, which is too few to clear anybody.')

    def _before(self):
        return ('How many decks of these two the reader had read before, nobody said.' if self.before is None else
                'It was the first deck of these two that the reader read, by the reader\'s own word.' if not self.before else
                f'The reader had read {self.before} deck{"s" * (self.before > 1)} of these two before, and may know places and sides: this is no first look.')

    def _coin(self):
        return f'a coin does as well or as badly in {"under 1%" if self.chance < .01 else f"{self.chance:.0%}"} of cases'

    def _speaks(self):
        """What the places by lot stand for."""
        if self.covered is None:
            return 'this place; how much of the animal it holds is not known'
        return (f'the whole {self.whom}' if not self.where or self.covered > .995 else f'the {self.covered:.0%} of the {self.whom} that {self.where} hold'
                + 's' * (not self.where.endswith('windows')))

    def __repr__(self):
        old, new = self.names
        out = ['LATE: the key of this deck was open before its answers were filed. No reader was blind, and no count here is one.'] * self.late
        out += [f'What is called a single shot here is none: {m}.' for m in self.origin]
        if not self.passed:
            return '\n'.join([*out, f'REFUSED, no counts: {self.by} failed the hidden checks. {self._checked()}. Whoever misses these misses '
                              'the real differences too, or sees some that are not there. Let somebody else read a new deck.'])
        form = [k for k in self.table if 'by form' in k]
        out.append(f'"{new}" against "{old}", read by {self.by}. ' + ('Nearer to the single shots, alike, farther:' if len(form) < len(self.table) else
                                                                      'There was no single shot: drawn better, alike, worse:'))
        for kind, t in self.table.items():
            good, bad = ('better', 'worse') if kind in form else ('nearer', 'farther')
            out.append(f'  {(kind.upper() if kind.startswith("picked") else kind):<20} {t["nearer"]} {good}, {t["alike"]} alike, {t["farther"]} {bad}'
                       + (f', and {t["by numbers"]} not shown: alike by numbers' if t['by numbers'] else ''))
        if any(k.startswith('by lot') for k in self.table):
            out.append('  ' + (f'By lot, {self._coin()}. ' if self.chance is not None else '')
                       + f'Only the line by lot speaks for more than its own places: for {self._speaks()}.')
        out.append(f'Hidden checks passed: whoever answered compared the sides with {"each other" if len(form) == len(self.table) else "the shot"}. That it was an eye, or a fine one, they do not say. {self._checked()}.')
        out += [' '.join(filter(None, of_strength(self.numbers, self.names))), self._before(), self._grain(), of_grain(self.numbers, self.names, len(form) == len(self.table))]
        if self.numbers:
            out += ['By numbers, over all cells of the windows:'] + ['  ' + line for line in told(self.numbers, self.names)]
        out.append(self.held + '.')
        out += [f'  {q["n"]}: {q["x"]}, {q["y"]} {q["kind"]}: {"farther" if q["shot"] else "drawn worse"}' + (f'. {q["why"]}' if q['why'] else '')
                for q in self.rows if q.get('new is') == 'farther']
        return '\n'.join(out)


def told(t, names):
    """The figures over every cell, in sentences. Those of a deck from before the slight blur was tried say so."""
    old, new = names
    if 'why' in t:
        return [t['why']]
    out = [f'{t["cells"]:,} cells of the animal hold drawing that two shots show alike: "{new}" is nearer by over {LEAD} of the noise at {t["nearer"]:,}, farther at '
           f'{t["farther"]:,}, else alike.',
           f'Without the {t["glint cells"]:,} cells where most of the change is a glint, which the finish lays anew: {t["nearer without glints"]:,} nearer, '
           f'{t["farther without glints"]:,} farther.',
           f'The checks: "{old}" blurred by 1.5 px more is farther at {t["blurred farther"]:.0%} of them. ' + (
               f'Blurred by only {SLIGHT} px more, ' + ' and '.join(f'"{n}" is farther at {far:,} and nearer at {near:,}' for n, (near, far) in zip(names, t['slight blur'])) + '.'
               if 'slight blur' in t else f'Whether a slight blur reads as farther was not tried: this deck is older than that check, and on some '
               'photographs it reads as nearer.')]
    return out


def of_strength(t, names):
    """(How strongly each of the two is drawn against the single shots, in a sentence; and a warning where they are not equally strong, or '')."""
    if not t or 'drawn' not in t:
        return ('How strongly the two are drawn against the single shots is not told: ' + (
            'that takes kept windows, and masters or merges.' if not t else f'only {t["cells"]} cells show it, and it needs 20.' if t['cells'] < 20 else
            'this deck is older than that figure.')), ''
    a, b = t['drawn']
    return (f'Drawn against the single shots: "{names[0]}" {a:.2f} times as strongly, "{names[1]}" {b:.2f} times.',
            'These two are not equally strong: the verdict speaks about strength too.' if abs(a - b) >= STRONGER else '')


def of_grain(t, names, form=False):
    """What is known of the grain of the two, and what it does to the word "nearer", in one sentence or two."""
    old, new = names
    if t and 'grain' in t:
        return (f'Grain, in {t["flat cells"]:,} flat dark cells: "{new}" has {t["grain"]:.2f} times that of "{old}" at the middle, {t["worst grain"]:.2f} times in the '
                'worst tenth.' + (' It has more, and grain can read as nearer: some of what is nearer may be grain.' if t['grain'] > 1.05 or t['worst grain'] > 1.3 else ''))
    return ('Grain: not told: ' + (f'too few flat cells, {t.get("flat cells", 0)} of the {FLAT} that it needs' if t else 'that takes kept windows, and masters or merges')
            + f'. If "{new}" has more grain than "{old}", it can read as {"better drawn" if form else "nearer, by eye and by numbers"}, and nothing here would show it.')


# ---- the deck ----

class Deck:
    """A blind deck in a folder of its own. `cards`: how many there are; `files`, a picture for each; `page`, the same as one page for a
    telephone; `filed`, whether its answers are in. `read(answers, by=...)` files the answers and
    gives the counts; `counts` gives them again; `key` tells what stood where, afterwards; `give_up()` opens the key before, and the deck
    says so for good; `sheet(out, ...)` writes the picture for your person."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder).resolve()
        note = self.folder / 'deck.json'
        note = ph.read(note, {}) if note.is_file() else {}
        if note.get('kind') != 'deck':
            raise FileNotFoundError(f'{self.folder.name} holds no deck of judge')
        self._note, self.cards, self._mark = note, note['cards'], note['mark']
        self._last = self.cards + bool(note.get('asks before'))                 # the page's last question is how many decks were read before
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
                'better.\nBoth wrong alike is "alike". Rings and hard edges that the shot has not count against their side, crisp as it looks.\nA difference that you see, however slight, is a side; "alike" is where you see none, or cannot say which is nearer.\nSome cards are checks: a reader who fails them gets no counts. Look at every card before you answer, then\n'
                f"  d = judge({self.folder.as_posix()!r}); d.read({{1: 'A', 2: 'alike', 3: 'B: the hair is whole', ...}}, by='who read it', before=0)\n"
                'before= is how many decks of these two pictures you have read already, a copy of this one too: say it truly, for no file can know.\n'
                'Once only: the key opens with it. Do not look for the key before: the deck would say so for good.')

    def _split(self, answers, before=None):
        """({card: answer}, how many decks were read before) of what was given, the page's text or a table."""
        if isinstance(answers, str):
            from .questions import _parsed
            answers = _parsed(answers, self._mark, self._last)
            words = answers.pop(str(self.cards + 1), None)
            if words is not None and before is None:
                number = re.match(r'\s*(none|\d+)\b', words.lower())
                if not number:
                    raise ValueError(f'the last answer says how many decks of these two were read before: none, 1, 2; not {words[:40]!r}. Nothing was filed')
                before = 0 if number[1] == 'none' else int(number[1])
        if before is not None and (not isinstance(before, int) or isinstance(before, bool) or before < 0):
            raise ValueError(f'before={before!r}: how many decks of these two the reader has read already, 0 or more. Nothing was filed')
        return answers, before

    def _parsed(self, answers):
        answers, _ = self._split(answers)
        out, strange = {}, []
        for n, what in answers.items():
            side, why = (what if not isinstance(what, str) and len(what) == 2 else (what, ''))
            told = re.fullmatch(r'\s*(\w+|-)\s*(?:[.,:;](.*))?', str(side), re.S)         # "a tie" is no answer A
            got, rest = (SIDES.get(told[1].lower()), told[2] or '') if told else (None, '')
            if got is None or not str(n).isdigit() or not 1 <= int(n) <= self.cards:
                strange.append(n)
            else:
                out[int(n)] = [got, ' '.join(f'{rest} {why or ""}'.split())]
        missing = [n for n in range(1, self.cards + 1) if n not in out and n not in strange]
        if strange or missing:
            raise ValueError(f"every card from 1 to {self.cards} needs 'A', 'B' or 'alike' alone, or with words behind a sign: 'A: the hair is whole'. "
                             + (f'Not understood: {", ".join(map(str, strange[:9]))}. ' if strange else '')
                             + (f'No answer yet: {", ".join(map(str, missing[:20]))}{" and more" if len(missing) > 20 else ""}. ' if missing else '')
                             + 'Nothing was filed')
        leaf.check_words(None, **{f'the_answer_to_card_{n}': why for n, (_, why) in out.items()})        # the record and the sheet may leave the house
        return {str(n): out[n] for n in sorted(out)}

    def read(self, answers, by='a reader who gave no name', before=None):
        """File the answers and count them: {card: 'A', 'B' or 'alike'}, or (that, 'why'), or the text that the page gave. The hash of the
        answers is written first, then the answers, then the key is opened. Once: what was filed is not changed any more. `before`: how many
        decks of these two pictures the reader has read already; the page asks it, and without either the counts say that nobody said."""
        leaf.check_words(None, by=str(by))
        with closed.alone(self._key):
            if self.filed:
                raise ValueError('this deck was read, and its answers are filed: .counts gives what they say. Nothing is changed after the key was '
                                 'open. A slip is told in your own words, or a new deck is read')
            answers, before = self._split(answers, before)
            text = json.dumps({'by': str(by), 'before': before, 'answers': self._parsed(answers)}, indent=1, ensure_ascii=False).encode()
            sha, note = hashlib.sha256(text).hexdigest(), self.folder / 'answers-hash.txt'
            if note.is_file():                                                  # a program was ended between the two
                if note.read_text().strip() != sha:
                    raise ValueError('the hash of other answers was written for this deck before. It cannot be filed any more')
            else:
                with closed.new(note) as part:
                    part.write_text(sha + '\n')
            with closed.new(self.folder / 'answers.json') as part:
                part.write_bytes(text)
            self._file(sha)
        return self.counts

    def _file(self, sha):
        """The hash of the answers goes into the key, and the record is written."""
        key, cuts = self._open()
        if key.get('filed', sha) != sha:                                        # it was read before, and its answers were taken away
            key['opened'] = 'before these answers'
            (self.folder / 'record.json').unlink(missing_ok=True)               # it is of the first ones
        key['filed'] = sha
        _put_key(self._key, self._mark, key, cuts)
        self._record(key)

    def _record(self, key):
        if not (self.folder / 'record.json').is_file():
            with closed.new(self.folder / 'record.json') as part:
                part.write_text(json.dumps({'kind': 'record of a deck', 'answers': json.loads((self.folder / 'answers.json').read_text('utf-8')),
                                            'sha256': key['filed'], 'key': key}, indent=1, ensure_ascii=False), 'utf-8')

    def _read(self):
        """The key of a deck whose answers are filed. Where a program was ended while it filed them, the rest is done here."""
        text, note = (self.folder / 'answers.json').read_bytes(), self.folder / 'answers-hash.txt'
        sha = hashlib.sha256(text).hexdigest()
        if not (self.folder / 'record.json').is_file() and note.is_file() and note.read_text().strip() == sha:
            with closed.alone(self._key):
                if not (self.folder / 'record.json').is_file():
                    self._file(sha)
        return self._open()

    @property
    def counts(self):
        """What the filed answers say: see `Counts`."""
        if not self.filed:
            raise ValueError('nobody has read this deck: d.read(answers, by=...) files the answers, and then there is something to count')
        key, _ = self._read()
        return _counted(key, (self.folder / 'answers.json').read_bytes())

    @property
    def key(self):
        """What stood where: a line for each place and check, `n` the number of its card, None where it was not shown. Not before the answers
        are filed."""
        if not self.filed:
            raise ValueError('the key opens when the answers are filed: d.read(answers, by=...). d.give_up() opens it now, and the deck says so for good')
        return self._read()[0]['rows']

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
        does worse. A place whose difference is faint is shown 2 stops brighter. `title`: the first line; `prices`: sentences
        of yours about what it costs; `rows`: the most places, fewer where the picture would be higher than 8,000 px."""
        from .sheet import Cuts, sheet as write
        if not isinstance(rows, int) or rows < 1:
            raise ValueError(f'rows={rows}: a sheet shows 1 place or more')
        c = self.counts
        if not c.passed:
            raise ValueError(repr(c))
        key, cuts = self._open()
        old, new = c.names
        mine = [q for q in c.rows if not q['check'] and q['n'] is not None and q['shot']]
        kind = lambda k: [q for q in mine if q['kind'] == k]
        worse = [q for q in mine if q['new is'] == 'farther' and q['kind'] != 'picked']
        first = []                                                              # the ones that go on, the most needed first
        for q in [*worse[:1], *kind('picked')[:6], *kind('by lot')[:4], *worse[:3], *kind('largest')[:4], *kind('by lot')[4:], *kind('largest')[4:],
                  *kind('picked')[6:], *mine]:
            if q not in first:
                first.append(q)
        if not first:
            raise ValueError('no place of this deck has a single shot, so there is nothing to lay beside the two')
        came = {'nearer': f'"{new}" is nearer to the shot', 'alike': 'alike', 'farther': f'"{new}" is FARTHER from the shot'}
        stood = {q['n']: q['a'] for q in key['rows']}
        name = {'picked': 'PICKED', 'by lot': 'BY LOT', 'largest': 'AMONG THE LARGEST CHANGES'}
        place = lambda q: (q in worse, ORDER.index(q['kind']) if q['kind'] != 'picked' else -1, q['new is'] == 'alike')

        def titled(q):
            why = q['why'] if len(q['why']) <= 90 else q['why'][:90].rsplit(' ', 1)[0] + ' ...'
            why = why and f'. "{why}"' + (f' ({"; ".join(f"{side} was {c.names[(stood[q["n"]] + k) % 2]}" for k, side in enumerate("AB"))})' if re.search(r'\b[AB]\b', why) else '')
            deep = '. A deep place: this shot is sharp in a part of it' if len(q.get('planes') or ()) > 1 else ''
            a, b = (_middle(cuts[f'{q["n"]}-{k}'], size) for k in (0, 1))
            far = float(np.abs(_shown(a, _Codes, 0, None, None).astype(np.float32) - _shown(b, _Codes, 0, None, None)).mean())
            return (('A PRICE. ' if q in worse else '') + f'{name.get(q["kind"], q["kind"].upper())}: ' + (f'{q["words"]}: ' if q.get('words') else '')
                    + f'{came[q["new is"]]} (card {q["n"]}, at {q["x"]}, {q["y"]}){why}{deep}', (q['x'], q['y']),
                    *([f'{WAYS[1]} stops brighter'] if far < FAINT else []))
        lines = [title or f'{new} against {old}', 'Judged here: which is truer to the single shots, not which is more beautiful. It is no verdict on sharpness, contrast or finish.']
        if c.late:
            lines.append('LATE: the key was open before the answers. This was no blind read, and its counts are no evidence.')
        for k, words in (('by lot', 'At {} places drawn by lot'), ('largest', 'At the {} places that change most'), ('picked', 'At {} PICKED places')):
            if t := c.table.get(k):
                n = sum(t.values())
                lines.append((words.format(n) if n > 1 else words.format(1).replace('places', 'place').replace('change', 'changes'))
                             + f' "{new}" is nearer to the single shots at {t["nearer"] or "none"}, alike at '
                             f'{t["alike"] + t["by numbers"] or "none"}, farther at {t["farther"] or "none"}.')
        rest = [f'{k}: {" and ".join(f"{t[w]} {to}" for w, to in (("nearer", "drawn better" if "by form" in k else "nearer"), ("alike", "alike"), ("farther", "WORSE"), ("by numbers", "alike by numbers")) if t[w])}'
                for k, t in c.table.items() if k not in ('by lot', 'largest', 'picked')]
        if rest:
            lines.append(f'Elsewhere, {"; ".join(rest)}.')
        if 'by lot' in c.table:
            lines.append(f'Only the places by lot speak for more than themselves: for {c._speaks()}.' + (
                f' Chance alone: {c._coin()}.' if c.chance is not None else ''))
        lines += [of for of in [' '.join(of_strength(c.numbers, c.names))] if of_strength(c.numbers, c.names)[1]]
        lines.append(of_grain(c.numbers, c.names))
        if 'grain' in c.checks:
            lines.append(c._grain())
        n = sum(n for k, (_, n) in c.checks.items() if k != 'grain')
        lines.append(f'Read by {c.by}, ' + (f'who could know the sides. {n} hidden checks were among the cards.' if c.late else
                                            f'with the sides hidden. {n} hidden checks were among the cards, and the reader passed.') + (f' {c._before()}' if c.before else ''))
        prices = [prices] if isinstance(prices, str) else list(prices)
        if prices:
            lines.append('What it costs: ' + ' '.join(p if p.rstrip().endswith(('.', '!', '?')) else p.rstrip() + '.' for p in prices))
        many = sum(q.get('new is') == 'farther' for q in c.rows)
        if many or not prices:
            lines.append(f'Worse than before at {many} of the places that were read.' if many else 'At no place that was read is it worse than before.')
        said = [w if w and not w.startswith('nobody says') else 'no record of how it was made lies beside its file' for w in key['said']] + ['one placed plane of the capture, in the same light']
        note = None if key.get('one light', True) else ('All columns of a row show the same x, y. The two pictures were finished before they came here: '
                                                        'that their exposures are alike was not checked.')
        for n in range(min(rows, len(first)), 0, -1):                           # a picture over 8,000 px is made smaller on its way: fewer rows
            order = sorted(first[:n], key=place)
            every = [q for q in c.rows if not q['check']]
            groups = [(words, [q for q in every if q['kind'] == k]) for k, words in (
                ('picked', 'PICKED ones, which were chosen by hand and are no average places'), ('by lot', 'BY LOT'), ('largest', 'that change most'),
                ('flat dark', 'flat dark ones'), ('the ground', 'places of the ground'))]
            groups.append(('that became WORSE', [q for q in every if q['new is'] == 'farther']))
            shown = [f'{sum(q in order for q in some)} of the {len(some)} {words}' for words, some in groups
                     if any(q in order for q in some) or some and ('PICKED' in words or 'WORSE' in words)]
            head = [*lines, f'Shown here: {"; ".join(shown)}.']
            cut = lambda which: Cuts({(q['x'], q['y']): cuts[f'{q["n"]}-{which}'] for q in order}, tuple(key['size']), said[which], 'as it is', note)
            columns = {old: cut(0), new: cut(1), 'one single shot': cut(2)}
            with tempfile.TemporaryDirectory(prefix='.part-', dir=pathlib.Path(out).resolve().parent) as room:
                trial = write(pathlib.Path(room) / 'sheet.png', columns, [titled(q) for q in order], size=size, head=head, foot=key['held'] + '.')
            if trial.codes.shape[0] < TALL:
                break
        return write(out, columns, [titled(q) for q in order], size=size, head=head, foot=key['held'] + '.')


def _counted(key, text):
    if hashlib.sha256(text).hexdigest() != key.get('filed'):
        raise ValueError('the answers were changed after they were filed, or never were: they do not have the hash that the key holds. No counts')
    said = json.loads(text)
    return Counts(key, said['answers'], said['by'], said.get('before'))


def _from_record(file):
    """The counts of a deck once more, out of its record alone."""
    note = json.loads(pathlib.Path(file).read_text('utf-8'))
    if note.get('kind') != 'record of a deck':
        raise ValueError(f'{pathlib.Path(file).name} is no record of a deck')
    text = json.dumps(note['answers'], indent=1, ensure_ascii=False).encode()
    return _counted(note['key'] | {'filed': note['sha256']}, text)


# ---- the cards ----

def _card(n, tiles):
    """One picture of a card: for each way a line of squares, 3 times as large, under their names. They stand a multiple of 8 px apart: so
    two equal squares are equal in the page's JPEG too."""
    rows, side = [], 3 * len(tiles[0][1])
    gap = -(side + 4) % 8 + 4
    for stops in WAYS:
        line = [_shown(c, _Codes, stops, None, None).repeat(3, 0).repeat(3, 1) for _, c in tiles]
        rows.append(np.hstack([np.pad(t, ((0, 6), (0, gap), (0, 0)), constant_values=GREY) for t in line]))
    head = np.full((30, rows[0].shape[1], 3), GREY, np.uint8)
    wide = rows[0].shape[1] // len(tiles)
    for q, (name, _) in enumerate(tiles):
        cv2.putText(head, f'{n}   {name}' if q == 0 else name, (6 + q * wide, 21), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 235, 130), 1, cv2.LINE_AA)
    return np.vstack([head, *rows])


def _middle(a, size):
    i, j = (a.shape[0] - size) // 2, (a.shape[1] - size) // 2
    return a[i:i + size, j:j + size]


def _spoilt(codes, check, by=2):
    a = codes.astype(np.float32)
    if check == 'blurred':
        a = cv2.GaussianBlur(a, (0, 0), by, borderType=cv2.BORDER_REFLECT)
    else:
        n = len(a)                                                              # on the darkest spot near the middle, or a glint would hide it
        calm = cv2.GaussianBlur(a.max(-1), (0, 0), 6)[n // 2 - 25:n // 2 + 25, n // 2 - 25:n // 2 + 25]
        y, x = (v + n // 2 - 25 for v in np.unravel_index(int(calm.argmin()), calm.shape))
        i, j = np.mgrid[:n, :n]
        a += (40 * 257 * np.exp(-((i - y) ** 2 + (j - x) ** 2) / 72))[..., None]
    return np.round(np.clip(a, 0, 65535)).astype(np.uint16)


def _tested(spare, checks, size, r):
    """The hidden checks: of the places that were drawn for them the first ones whose spoilt side can be seen to differ, blurred by more where
    2 px show nowhere. As many sides A as B are spoilt, over both kinds."""
    out, start = [], int(r.integers(2))
    for k, kind in enumerate(('twin', *FALSE)):
        got, turns = [], [int(v) for v in r.permutation((np.arange(checks) + start + k) % 2)]
        for by in BLURS if kind == 'blurred' else (0,):
            for q in [q for q in spare if q['kind'] == kind and 'sides' not in q]:
                if len(got) == checks:
                    break
                which = int(r.integers(2))
                side = q['cuts'][which]
                sides, bad = [side, side], turns[len(got)]
                if kind in FALSE:
                    sides[bad] = _spoilt(side, kind, by)
                    if _apart(*sides, size) < (SEEN if kind == 'blurred' else SEEN / 2):
                        continue
                q |= {'check': kind, 'a': which, 'false': '' if kind == 'twin' else 'AB'[bad], 'sides': sides} | ({'by': by} if by else {})
                got.append(q)
        out += got
    return out


def _grained(spare, checks, r, others, merges):
    """Places where one side may get the grain of a single shot: twice as many as are asked for, since it does not show everywhere. Of
    masters only such as touch no other place, or the shots would need more copies of the master."""
    out = []
    for q in spare:
        if q['kind'] == 'grain' and len(out) < 2 * checks and (merges or all(max(abs(q['x'] - o['x']), abs(q['y'] - o['y'])) >= CROP for o in [*others, *out])):
            out.append(q | {'check': 'grain', 'a': int(r.integers(2))})
    return out


def _with_grain(q, w, matrix, pair, r):
    """What goes through the picture's settings for such a place: the light of its picture with grain. Of a finished picture nobody has the
    light: there it is the window's own merge with grain and without, and what parts them is added to the picture."""
    (dark, slope), half = np.float32(w.about.get('noise') or [[1.8, .4]] * 3).T, CROP // 2
    x0, y0 = w.where(0, 0)
    i, j = q['y'] - y0 - half, q['x'] - x0 - half
    own = np.ascontiguousarray(w.whole[i:i + CROP, j:j + CROP])
    lot = _blur(r.standard_normal((CROP, CROP, 3)).astype(np.float32), GRAIN[1])
    grain = (lot / lot.std() * np.float32(GRAIN[0]) * np.sqrt(np.maximum(own, 0) * slope + dark)) @ matrix
    if pair.light is None:
        return own @ matrix + grain, own @ matrix
    return pair.light(q['a'], q['x'] - half, q['y'] - half, CROP, CROP) + grain, None


def _finished_grain(tests, checks, size, r):
    """The sides of the grain cards, once their light went through the settings: the first ones whose grain can be seen, as many A as B."""
    out, turns = [q for q in tests if q['check'] != 'grain'], [int(v) for v in r.permutation((np.arange(checks) + int(r.integers(2))) % 2)]
    for q in tests:
        if q['check'] == 'grain' and turns:
            side, (grainy, clean) = q['cuts'][q['a']], q.pop('laid')
            if clean is not None:
                grainy = np.clip(side.astype(np.int32) + grainy - clean, 0, 65535).astype(np.uint16)
            if _apart(side, grainy, size) >= FAINT:
                bad = turns.pop()
                q |= {'false': 'AB'[bad], 'sides': [grainy, side] if bad == 0 else [side, grainy]}
                out.append(q)
    return out


def _apart(a, b, size):
    """How far two squares part as a card shows them, of 255, in the row where they part more."""
    a, b = (_middle(c, size) for c in (a, b))
    return max(float(np.sqrt(((_shown(a, _Codes, s, None, None).astype(np.float32) - _shown(b, _Codes, s, None, None)) ** 2).mean())) for s in WAYS)


def _at(place, n, what):
    """A place is two numbers."""
    try:
        x, y = place
        return int(x), int(y)
    except (TypeError, ValueError):
        raise ValueError(f'{what} {n} is {place!r}, and a place is (x, y)') from None


def _swept(room):
    """Take a folder of this call away with what lies in it. On Windows a picture that is still open from disk stays: so the last hold on it goes
    first. What a program left that was ended goes with it."""
    from .develop import _alive
    for old in [room, *(p for p in room.parent.glob('judge-*') if p != room and not _alive(p))]:
        for _ in range(20):
            shutil.rmtree(old, ignore_errors=True)
            if not old.exists() or old != room:
                break
            gc.collect()
            time.sleep(.05)


@call
def judge(out, pictures=None, *, shots=(), picked=(), seen=(), animal=None, settings=None, like=None, many=None, checks=4, size=90, lot=None, mb=24):
    """Has two renders read blind beside the single shots, at places drawn by lot, and counts.

    When: A merge or a cure is rendered. Is it truer to what the camera saw, for somebody who does not know which side it is? A deck judges truth to
        the single shots, not beauty. So never choose a sharpening, a restoration, a contrast or a finish by it: a picture that is drawn more strongly than
        its shots reads as farther, by eye too, and a softer one does not read as nearer. Both sides must be drawn equally strongly; the counts say whether they are.
    Changes: nothing of the photograph. It writes a new folder with the deck: cards, page and sealed key, and later the answers and a
        record. Delete the folder, and the deck is gone. An old one is never written over. Copies of a master go into BENCH_STORE
        while it runs and are deleted; the first master's picture stays there, as develop keeps every one. It never asks.
    Group: Beside the calls
    Asked as: judge two renders, blind read, blind look, blind deck, is the cure better, nearer to the shot, nearer farther alike, review a
        render, verdict, count places, whole render against another, hidden checks, answer key, places by lot, compare two masters, compare
        two merges, compare two folds of a window, shot beside the finished picture, decide between two arms, which of two arms is nearer to the shots, two arms read blind
    Arguments:
        out (a new folder): where the deck goes. Without pictures it is an old one, or the record.json of one, and is opened again.
        pictures (two by name, the old one first): {'today': a, 'the cure': b}. Two masters: a .tiff, a folder with a master.tiff in it, or
            what stack gave. Or two finished pictures of full size: what develop gave, or files. Or two merges that lie over the
            place of one window: what fold gave, or light [i, j, 3].
        shots (kept windows, or their folders): where the single shots come from. They are only read, and none is filled. Without them
            every place is judged by form. For merges it is the one window that they are of, and not its folder.
        picked (places): (x, y), or ('why', (x, y)): shown and counted apart, as PICKED, also on the sheet for your person.
        seen (places): (x, y) that the reader knows already. Nothing is drawn within 120 px of them, no check either.
        animal (a mask of the whole picture): where the animal is. Without it masters are asked for Strehl's ground; merges and files have
            what is not black 2 stops brighter, which takes a grey ground for the animal.
        settings (as in develop): what two masters are developed with, and the shots with them. Without it, what the first photograph has saved.
        like (a picture that develop gave): for finished files, whose master and settings the shots go through. A picture that a finish of its own made comes
            from through(...): two of those, t and t.lay(...), need no like=, and the shots go through that finish, freed: where it had
            filled or covered something, the shot shows what the camera saw.
        many ({kind: how many}): in place of 10 'by lot', 10 'largest', 4 'flat dark', 3 'the ground', 4 'outside' the windows.
        checks (a count, 2 or more): how many of each hidden check, and of the cards with grain. With 2 not one slip is forgiven.
        size (pixels): the side of a square on a card, 40 to 100. It is drawn 3 times as large.
        lot (a number): draws the same deck again. Whoever knows it can know the key; without it nobody does.
        mb (million bytes): the most that the page for a telephone may weigh. One of 40 cards weighs some 8; a heavier one is refused.
    Example:
        import tempfile, cv2
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=700, store=m.store)
        d = judge(tempfile.mkdtemp() + '/deck', {'today': fold(w), 'no last clamp': fold(w, without='clamp')}, shots=w,
                  picked=[('a pit beside a mirror', m.places['pit'])], many={'by lot': 4, 'largest': 4})
        d                                                # look at every card, then answer them all at once:
        r = d.read({n: 'alike' for n in range(1, d.cards + 1)}, by='somebody who looked at nothing', before=0)
        r                                                # refused, for the hidden checks were not seen
        judge(d.folder).counts.passed                    # the same deck in a later script: judge(folder) opens it, .read and .sheet go on
        cv2.imread(d.files[0])[..., ::-1]                # a card
    Gives: a deck: .files, a picture for each card; .page, one page for a telephone, whose text d.read takes; .cards, how many. A card shows
        the shot that is sharpest there, A, B, and a second shot where the place is deep, as it is and 2 stops brighter.
        To read one: which side is nearer to the shot in form, light and colour? Grain that only the shot has counts for neither; a thing that
        no shot has counts against its side, and so do rings and hard edges that the shot has not, crisp as they look; both wrong alike is 'alike'; without a shot,
        which side is drawn better. A difference that you see, however slight, is a
        side; 'alike' is where you see none, or cannot say.
        r = d.read(answers, by=..., before=0) takes {card: answer} for every card, and how many decks of these two pictures the reader has read before,
        a copy of this one too: the page asks it last, and nobody but the reader knows. An answer is 'A', 'B' or 'alike' alone, or with words: 'A: the hair is
        whole', or ('A', 'the hair is whole'). It writes the hash of the answers, then the answers, then opens the key, once. It gives the
        counts, r, and d.counts gives them again: .table, {kind: nearer, alike, farther, by numbers}, for the second picture; .checks; .passed; .rows, every place with the
        reader's words; .numbers, the same over all cells that two shots show alike; .chance, how often a coin does as well by lot; .covered, the share of the animal, or of the part that animal= names,
        that the places by lot were drawn from, None for merges without animal=. After it d.key tells what stood where, and record.json in the folder lets
        anybody count once more: judge('deck/record.json').
        d.sheet('new.png', title='...', prices=['...']), with what the cure costs, from whoever made it and not from the reader, writes the picture for your person, under 8,000 px high unless one place and your
        words fill more: a head with the counts, who read, and how many of each kind are shown; then the PICKED places, the first ones
        by lot, some of the largest, and last what became worse. A place where the two differ by less than 1 of 255 at the mean is shown 2 stops
        brighter.
        How it draws: cells of 40 px. 'by lot' any cell of the animal inside the windows, each with the same chance but for those within 60 px of
        a window's edge or 120 px of a place that has its card: only this speaks for more than itself, and no further than .covered. 'largest':
        where the two differ most as shown, by turns in smooth light and in fine drawing: the best and the worst that it does. 'flat dark' and 'the
        ground' show veils and grain. 'outside': the animal beyond the windows, by form. A place where the two differ by no more than 3 of 255 is
        not shown, and is counted as alike by numbers.
        Hidden checks: one picture on both sides; one side blurred by 2 px, or by 3 or 5 where that would not show; one side with a false
        light; some places twice with the sides changed. One slip is forgiven among the first, one among the second and third together, and
        one place that turns round. Else there are no counts at all. They prove that something compared the sides with the shot, on every card.
        They do not prove an eye: a program that picks the side nearer to the shot passes them all. Nor a fine eye: the faults are coarse. And a place
        that comes twice may be known again.
        Grain: on up to 4 more cards, where windows are given, one side has the grain of a single shot added. It voids nothing. The counts, and the sheet, say at how many this reader
        called that side nearer: read 'nearer' with that; and none of 4 is too few to clear a reader. They say too how much more grain the second picture has than the first in flat dark cells, or that it is not told:
        it needs 20 such cells, and a real beetle may have one. Then nothing here shows whether a gain is grain.
        When grain is the question, take checks=12 and an animal= that names dark plain places: four cards cannot
        carry it.
        ONE display: two masters are developed with the first one's black, white, ground key and colour limit, and so are the shots, for another
        white lightens a whole picture and is no matter of a place. The counts say what the second one measured for itself.
        .numbers, and how this number can be fooled. It asks which picture is nearer to the mean of two single shots, and those are soft. A finish that draws
        a picture more strongly than its shots makes a slight blur read as NEARER: so it did on two real animals of three, whose pictures were drawn 1.05 to
        1.07 times as strongly. So each deck tries it: either picture blurred by 0.7 px more must read farther at a fifth of the cells or more, and at
        four times as many as nearer, and the first one blurred by 1.5 px at most cells. Else .numbers holds 'why', and no figure is told.
        Where it is told, it is still fooled. Towards nearer: grain that stands as in the two shots reads as drawing, and a picture that leans on few
        shots has more of it; and a little more light, where the finish took some. Towards farther: every sharpening, also a true one. Not seen at all: grain
        of its own up to half of a shot's. Both ways: a cell that is mostly a glint, which the finish lays anew; those are told apart. Only cells
        count whose two shots are alike to 0.9: nearly all in a stack of fine steps, few in one of coarse steps.
    Costs: masters of 60 million pixels: four whole develops or more, two without shots, each with its turn on the card as `develop` takes it, and one pass over the
        planes of each window. Merges need no program. The deck takes some 30 MB, and with masters 2 GB in BENCH_STORE while it runs.
    Cannot: make a reader blind who has seen the cure: name those places in seen=, or let somebody else read. Hide the key from whoever reads
        this program's text: it is sealed against chance and searching, not locked. d.give_up() marks the deck LATE for good, but not who works on a copy: read a copy
        first, or put the old key file back, and this deck shows no mark. A record proves only what its writer kept: so say how many
        decks were read, and tell them all. Clear a cure that invents drawing, by the places by form alone: without a shot an invented hair looks well drawn. Show shots of a stack of single shots, or of a picture that was cut or turned. Hold the light of two finished files alike:
        it develops only masters. Know that a window has the placement of the render: fill it with the same map.
        Say how much a person will see on the whole screen: these are squares of 90 px.
    Near: blind, sheet, drawing, price, renders, through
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
    if not isinstance(size, int) or not 40 <= size <= 100:
        raise ValueError(f'size={size}: a square on a card is 40 to 100 pixels')
    if lot is not None and (not isinstance(lot, int) or lot < 0):
        raise ValueError(f'lot={lot!r}: a whole number, 0 or more, that draws the same deck again; or None')
    one = lambda places: [places] if isinstance(places, tuple) and len(places) == 2 and not isinstance(places[1], (tuple, list)) or (
        isinstance(places, tuple) and len(places) == 2 and isinstance(places[0], str)) else list(places)
    picked = [(p[0], _at(p[1], n, 'picked place')) if isinstance(p, (tuple, list)) and len(p) == 2 and isinstance(p[0], str) else ('', _at(p, n, 'picked place'))
              for n, p in enumerate(one(picked), 1)]
    seen = [_at(p, n, 'seen place') for n, p in enumerate(one(seen), 1)]
    leaf.check_words(None, names=' '.join(names), picked=' '.join(words for words, _ in picked))
    if file.exists():
        raise FileExistsError(f'{file} is there already: take a new name')
    closed.refuse(file)
    if not file.parent.is_dir():
        raise FileNotFoundError(f'{file.parent}: no such folder')
    given = [shots] if isinstance(shots, (str, pathlib.Path)) or hasattr(shots, 'folder') else list(shots)
    secret = secrets.randbits(96) if lot is None else lot
    (ph.home() / 'tmp').mkdir(parents=True, exist_ok=True)
    room = pathlib.Path(tempfile.mkdtemp(prefix=f'judge-{os.getpid()}-', dir=ph.home() / 'tmp'))
    pair = None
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
        pair.origin = sorted({m for w in windows for m in w.about.get('not_a_cameras', {}).get('marks', [])[:1]})
        parts = _deck(pair, windows, picked, seen, animal, many, checks, size, np.random.default_rng(secret), room, merges)
        return _write(file, parts, secret, mb)
    finally:
        if pair is not None:
            pair.codes = []
        _swept(room)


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
    places, spare = _drawn_by_lot(r, parts, mask, seen, many, checks, picked, (good, whole if windows else None),
                                  SPREAD if min(rect[2:]) > 3000 else FAR)
    for q in places + spare:
        i, j = q['y'] - pair.corner[1] - half, q['x'] - pair.corner[0] - half
        q['cuts'] = [np.array(p[i:i + CROP, j:j + CROP]) for p in pair.codes]
    tests = _tested(spare, checks, size, r)
    if sum(q['kind'] != 'picked' for q in places) == 0 or len(tests) < 3 * checks:
        raise ValueError(f'only {len(places)} places and {len(tests)} of {3 * checks} hidden checks that can be seen were found on the animal, which is '
                         f'{how}: name it with animal=, or open a larger place')
    covers = lambda q, w: w[0] + half <= q['x'] <= w[0] + w[2] - half and w[1] + half <= q['y'] <= w[1] + w[3] - half
    for q in places + tests:
        q['window'] = next((k for k, w in enumerate(reach) if covers(q, w)), None)
        q['shot'] = q['window'] is not None
    if windows and not merges:
        pair.where = 'the windows'
    pair.knows = not merges or animal is not None                               # else only what the place shows of it was seen
    figures, patches = [], []
    tests += _grained(spare, checks, r, places + tests, merges) if windows else []
    for q in tests[3 * checks:]:
        q['window'], q['shot'] = next(k for k, w in enumerate(reach) if covers(q, w)), True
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
        for q in here:
            if q.get('check') == 'grain':
                patches += [(q, slot, light, (q['y'] - half, q['x'] - half)) for slot, light in enumerate(_with_grain(q, got.w, matrix, pair, r), 2) if light is not None]
        for q, (one, two) in zip(here, got.planes):
            q['planes'] = [got.w.numbers[p] for p in (one, two) if p is not None]
            for slot, p in enumerate((one, two if q.get('check') != 'grain' else None)):
                if p is not None:
                    read.setdefault(p, []).append((q, slot))
        for p, wants in sorted(read.items()):
            light = got.w.planes[p]
            for q, slot in wants:
                i, j = (max(v - half - pair.rim, 0) for v in (q['y'] - y0, q['x'] - x0))
                patches.append((q, slot, np.ascontiguousarray(light[i:q['y'] - y0 + half + pair.rim, j:q['x'] - x0 + half + pair.rim]) @ got.matrix, (y0 + i, x0 + j)))
        del got
    _through(pair, patches, room, merges)
    tests = _finished_grain(tests, checks, size, r)
    return pair, places, tests, _summed(figures, pair), how, mask, size, r, bool(windows), good


def _on(mask, ny, nx):
    return _in_cells(cv2.erode(mask.astype(np.uint8), np.ones((3, 3), np.uint8)), ny, nx, np.min) > 0


def _others(rects, ys, xs):
    out = np.zeros((len(ys), len(xs)), bool)
    for x, y, w, h in rects:
        out |= ((ys >= y + 20) & (ys <= y + h - 20))[:, None] & ((xs >= x + 20) & (xs <= x + w - 20))[None]
    return out


def _through(pair, patches, room, merges):
    """The single shots as the first picture's settings show them. Squares that would touch go into another copy of the master."""
    left = [] if merges else patches
    for q, slot, *_ in patches:
        q['shots'] = [None] * 4                                                 # two single shots, and what a grain card asks for
    for q, slot, light, _ in patches if merges else ():
        q['shots'][slot] = pair.show(light)
    while left:
        now, later = [], []
        for p in left:
            (now if all(max(abs(p[0]['x'] - o[0]['x']), abs(p[0]['y'] - o[0]['y'])) >= CROP + 2 * pair.rim for o in now) else later).append(p)
        half = CROP // 2

        def put(up):
            for *_, light, (i, j) in now:
                up[i:i + light.shape[0], j:j + light.shape[1]] = light
        if pair.rim:                                                            # a finish of its own
            codes, _ = pair.base.run([(*at, light, np.ones(light.shape[:2], np.float32)) for *_, light, at in now], freed=True)
        else:
            codes = _laid(pair.base, put, room)
        x0, y0 = pair.corner
        for q, slot, *_ in now:
            q['shots'][slot] = np.array(codes[q['y'] - y0 - half:q['y'] - y0 + half, q['x'] - x0 - half:q['x'] - x0 + half])
        path = None if pair.rim else codes.filename
        del codes
        if path:
            closed.patiently(lambda: os.unlink(path))
        left = later
    for q in {id(p[0]): p[0] for p in patches}.values():
        laid = q.pop('shots')
        q['cuts'] += [c for c in laid[:2] if c is not None]
        if q.get('check') == 'grain':
            q['laid'] = laid[2:]


def _summed(figures, pair):
    """The figure by numbers, or `why` there is none; and what is known of grain, in either case."""
    if not figures:
        return None
    all_ = lambda v: np.concatenate([v(f)[f['real']] for f in figures])
    d, worse, glints = (all_(lambda f: f[n]) for n in ('first', 'blurred', 'glints'))
    out = {'cells': len(d), 'flat cells': int(sum(f['flat'].sum() for f in figures))}
    if out['flat cells'] >= FLAT:
        a, b = (np.concatenate([f['grain'][n][f['flat']] for f in figures]) for n in (0, 1))
        ratio = b / np.maximum(a, 1e-6)
        out |= {'grain': float(np.median(ratio)), 'worst grain': float(np.quantile(ratio, .9))}
    no = 'No figure by numbers on this deck: '
    if len(d) >= 20:
        out['drawn'] = strong = [float(np.median(all_(lambda f: f['strong'][n]))) for n in (0, 1)]
    else:
        return out | {'why': f'{no}only {len(d)} cells of the animal hold drawing that two shots show alike.'}
    out['blurred farther'] = share = float((worse > LEAD).mean())
    slight = [all_(lambda f: f['slight'][n]) for n in (0, 1)]
    out['slight blur'] = moved = [[int((s < -LEAD).sum()), int((s > LEAD).sum())] for s in slight]
    cause = lambda s: f'It is drawn {s:.2f} times as strongly as the single shots are, so a little blur brings it back to them. ' if s > 1.02 else ''
    if share < .5:
        return out | {'why': f'{no}"{pair.names[0]}" blurred by 1.5 px more is farther at only {share:.0%} of the cells, so this measure is blind here. ' + cause(strong[0])}
    for name, (near, far), s in sorted(zip(pair.names, moved, strong), key=lambda t: t[1][1] - RIGHT * t[1][0]):
        if far < MOVED * len(d) or far < RIGHT * near:
            return out | {'why': f'{no}"{name}" blurred by {SLIGHT} px more, which is a harm, would read as nearer at {near:,} cells and farther at {far:,}, of {len(d):,}. ' + cause(s) +
                'What such a figure calls a gain may be a loss.'}
    return out | {'nearer': int((d < -LEAD).sum()), 'farther': int((d > LEAD).sum()), 'glint cells': int(glints.sum()),
                  'nearer without glints': int((d < -LEAD)[~glints].sum()), 'farther without glints': int((d > LEAD)[~glints].sum())}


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
    again = []
    for k in r.permutation(len(seen_ones))[:sum(q['check'] == 'twin' for q in tests)]:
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
        asks.append(('How many decks of these two pictures have you read before this one? A copy of this one counts.', ['none', '1', '2 or more']))
        with _quiet():
            asked = questions(made / 'page.html', asks, mb=mb, foot='Two versions of one picture, A and B, beside a single shot of the camera. Above as it is, '
                              'below brighter. Tap the side that is more like the shot in form, light and colour, or "alike". Grain that only the shot has '
                              'counts for neither. A thing that no shot has counts against its side, and so do rings and hard edges that the shot has not. Both wrong alike is "alike". Please answer every card: some are checks.')
        text = (made / 'page.html').read_text('utf-8').replace(asked._mark, mark)
        (made / 'page.html').write_text(text, 'utf-8', newline='\n')
        (made / 'page.json').unlink()
        for q in [*places, *tests, *again]:
            row = {k: q[k] for k in ('x', 'y', 'kind', 'check', 'a', 'words', 'false', 'by', 'planes', 'window', 'shot', 'shown') if k in q}
            rows.append({'n': q.get('n')} | row | ({'of': q['twice']['n']} if 'twice' in q else {}))
        key = {'names': pair.names, 'lot': str(secret), 'size': list(pair.size), 'rows': rows, 'numbers': figures, 'held': pair.held, 'where': pair.where, 'one light': pair.one_light, 'said': pair.said,
               'of': pair.of, 'animal': how, 'covered': round(float((_on(mask, *good.shape) & good).sum() / max(_on(mask, *good.shape).sum(), 1)), 3) if pair.knows else None}
        key |= {'origin': pair.origin} if pair.origin else {}                     # its "single shots" are no camera's
        _put_key(made / 'key.sealed', mark, key, cuts)
        (made / 'deck.json').write_text(json.dumps({'kind': 'deck', 'form': 2, 'cards': len(cards), 'mark': mark, 'asks before': True}), 'utf-8')
        os.rename(made, file)
    by = {k: sum(q['kind'] == k for q in places) for k in ORDER}
    print(f'{file}: {len(cards)} cards. {", ".join(f"{n} {k}" for k, n in by.items() if n)}; {len(places) - len(seen_ones)} of them alike by numbers and '
          f'not shown; {len(tests) + len(again)} hidden checks. The animal: {how}.' + (
              f' The places are drawn from {key["covered"]:.0%} of {"the part named" if how == NAMED else "it"}.' if key['covered'] is not None else ' How much of the animal this place holds is not known.')
          + ('' if windows else ' No single shots.'))
    print(pair.held + '.')
    return Deck(file)


def _quiet():
    import contextlib
    return contextlib.redirect_stdout(io.StringIO())

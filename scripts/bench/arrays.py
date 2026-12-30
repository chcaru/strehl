"""stack_from: a stack made of arrays that a program wrote, or of planes that something else than Strehl decoded.

It is a kept window that holds the whole picture, written plane by plane in the engine's own form 3, so the engine folds it as it stands and
every call that takes a window takes it. That it is no camera's stands in its list, under MARK, and the fingerprint of the list covers it.
The record is experiments/agent-toolbox-build/arrays/README.md."""
import contextlib
import functools
import hashlib
import json
import math
import os
import pathlib
import shutil
import tempfile

import numpy as np

from . import closed, pace
from .help import call, needs

F = np.float32
MARK = 'not_a_cameras'                          # its name in window.json
SAYS = "planes from arrays, not a camera's"     # and in words: in every print, record and foot
FILE = 'not-a-cameras.tiff'                     # its master: the name says it too, should the record beside it be lost
ONE = 'The one channel stands for all three colours'
STEPS = 14848                                   # white over black, for light that comes in another measure than steps
OWN = 4096, 65535                               # white over black in steps of the caller's own that are kept as they are
BANDS, LEAST = 7, 8                             # the engine's sizes of detail, and the smallest side of one: `level_sizes` in pyramid.rs
SMALLEST = 128                                  # pixels: less has too few sizes of detail for the gate
FINISHED = 7                                    # planes: the engine's finish measures depth, and refuses fewer
SMOOTH = 13.37469                               # degrees of freedom of the engine's smoothing kernel: NU_SMOOTH in pyramid.rs
PROBED = 4                                      # sizes at which the gate is measured on made noise; the engine measures as many
MERGE = {'bands': BANDS, 'base': 'WeightedFromCoarsest', 'exponent': 4.0, 'gate': 2.0, 'select': 'SoftPower', 'sharpen': 1.399999976158142}
SITES = [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2]]                    # of a mosaic: red, green, green, blue
CARRIED = [[0, 0, 1], [0, 0, 2], [1, 0, 0], [1, 0, 2], [0, 1, 0], [0, 1, 2], [1, 1, 0], [1, 1, 1]]
# From light in the colours of a screen to those of a camera that sees as a screen shows: with it the engine's colour step changes nothing.
SCREEN = np.linalg.inv([[.4124564, .3575761, .1804375], [.2126729, .7151522, .072175], [.0193339, .119192, .9503041]]).tolist()


# ---- what is known of a stack that lies on the disk ----

def sound(about, folder):
    """What a window's list says of its arrays, or None for a camera's. Refuses one whose mark somebody took out, for three other places still tell:
    the name that the list gives its stack, the way it was filled, and the numbers of its finish. And one that was cut off in the making."""
    from . import Damaged
    mark, stack_ = about.get(MARK), about.get('stack')
    beside = pathlib.Path(folder) / 'finish.json'
    signs = [isinstance(stack_, list) and stack_[:1] == ['arrays'], about.get('cover') == SAYS, about.get('domain') == SAYS]
    if mark is None and (any(signs) or beside.is_file() and SAYS in beside.read_text('utf-8', 'replace')) or mark is not None and not (
            all(signs) and isinstance(mark, dict) and mark.get('says') == SAYS and mark.get('marks', [])[:1] == [SAYS]):
        raise Damaged(f'the stack in {folder} was made of arrays, and its list does not say so any more: somebody changed it. It is not opened, for it could '
                      "be taken for a camera's. stack_from(...) makes it again")
    if mark:
        about.setdefault('place', [2 * v for v in about['rect']])          # left out, so that a bench from before stacks from arrays opens none
    if mark and mark.get('half'):
        raise Damaged(f'the stack in {folder} was cut off while it was made. The same call of stack_from(...) makes it whole')
    return mark


def marks(w):
    """The words that a merge, a finish and a file made of this window carry; empty for a camera's. What it is, its list says: `stack_from` writes the mark, and
    the engine the files of each plane. How a file is named tells nothing: a plain shot by its size and time, one in an archive by its SHA-256. A list with no
    file in it is no camera's either, whatever else it says. One without that field, which no program writes, is not doubted."""
    if w.about.get(MARK):
        return list(w.about[MARK]['marks'])
    shots = w.about.get('stack')
    if 'stack' not in w.about or isinstance(shots, list) and shots and shots[0] != 'arrays' and all(shots):
        return []
    return ["a stack that names no shots: nobody knows of a camera"]


def told(w):
    """The lines that a print of the stack has in place of what a camera's fill refused."""
    m = w.about.get(MARK)
    if not m:
        return [f'{w.marks[0][0].upper()}{w.marks[0][1:]}.']
    return [f'THIS IS NO CAMERA\'S STACK: {SAYS}. {"Its maker says: " + m["what"].rstrip(".") if m["what"] else "Nobody said where they came from"}.', f'{m["noise"]}. {m["gate"]}. {m["placed"]}.', f'{m["colours"]}.',
            *([f'{m["step_um"]:g} micrometres from plane to plane, as its maker says.'] if m.get('step_um') else []), *(f'{t}.' for t in w.refused or ())]


def smoothed(about):
    """[a sentence] where a finish of this stack blurs its red and blue: where it has three colours. A mosaic goes without that step, and one channel is not changed by it."""
    its = about.get(MARK)
    return ['Its red and blue are smoothed: each is green and its difference from green, blurred at 1 px, and lay up to .028 of white off the merge in a drawn scene. '
            'Measure them on w.whole of the window'] if its and about['planes'] > 4 and ONE not in its['colours'] else []


def smoothed_in(master):
    """The same for a master, by the list beside it; one that lies alone may have three colours, so it says it."""
    try:
        about = json.loads((pathlib.Path(master).parent / 'window.json').read_bytes())
    except (OSError, ValueError):
        about = {}
    return smoothed(about if about.get(MARK) else {MARK: {'colours': ''}, 'planes': 12})


def _mark_in(folder):
    """The mark of the stack in a folder, by its list alone; None where it has none or cannot be read."""
    try:
        return json.loads((pathlib.Path(folder) / 'window.json').read_bytes()).get(MARK)
    except (OSError, ValueError, AttributeError):
        return None


def turn_of(folder, turn):
    """How a window that is opened by its folder stands: as asked; else as its arrays do, or as a camera on its side."""
    return turn if turn is not None else 0 if _mark_in(folder) else 1


def stands(path):
    """What `stack` knows of a master by its place: that of a stack from arrays stands as they do."""
    path = pathlib.Path(path)
    its = _mark_in(path) if path.is_dir() else None
    if its and not (path / FILE).is_file():
        raise LookupError(_few(len(its['planes'])))
    return {'turn': 0} if path.name == FILE or _mark_in(path if path.is_dir() else path.parent) else {}


def of_master(file, description):
    """[SAYS] for a master that was made of arrays: by its name, by what the picture itself says, or by the record beside it. Any of the three is enough."""
    note = pathlib.Path(f'{file}.made.toml')
    return [SAYS] if pathlib.Path(file).name == FILE or SAYS in description.lower() or note.is_file() and SAYS.upper() in note.read_text('utf-8', 'replace') else []


def of_files(files):
    """[SAYS] when one of these files is such a master; what is no TIFF says nothing."""
    import tifffile
    for file in map(pathlib.Path, files):
        if file.suffix.lower() in ('.tif', '.tiff') and file.is_file():
            try:
                with tifffile.TiffFile(file) as t:
                    said = t.pages[0].description
            except tifffile.TiffFileError:
                said = ''
            if of_master(file, said):
                return [SAYS]
    return []


# ---- the arrays ----

def _array(given, k):
    """One plane, as an array, from an array or from a file of one."""
    if isinstance(given, (str, os.PathLike)):
        path = pathlib.Path(given)
        if not path.is_file():
            raise ValueError(f'{k}: {path} is no file')
        if path.suffix.lower() == '.npy':
            return np.load(path, mmap_mode='r', allow_pickle=False)
        if path.suffix.lower() in ('.tif', '.tiff'):
            import tifffile
            return tifffile.imread(path)
        raise ValueError(f'{k}: {path.name} is neither .npy nor .tif. Open it yourself, and give its array')
    try:
        return np.asarray(given)
    except ValueError as why:
        raise ValueError(f'{k} is no array: {why}') from None


def _checked(a, k, size, mosaic, linear):
    """A plane whose shape and kind can be a stack's; `size` is that of the first."""
    if a.dtype.kind not in 'uif' or a.dtype.kind == 'f' and a.dtype.itemsize not in (4, 8):
        raise TypeError(f'{k} holds {a.dtype}, and light is whole numbers of 16 bits or more, float32 or float64: plane.astype("float32")')
    if a.dtype.itemsize == 1 and not linear:
        raise TypeError(f'{k} holds {a.dtype}. A picture of 8 bits nearly always went through a screen\'s curve, and the merge needs light in '
                        'proportion. Take the curve off, or say linear=True if there is none')
    if a.ndim == 3 and a.shape[2] == 1:
        a = a[..., 0]
    if a.ndim != 2 and (a.ndim != 3 or a.shape[2] != 3):
        raise ValueError(f'{k} has the shape {a.shape}. A plane is [rows, columns] or [rows, columns, 3]' + (
            ', and the fourth channel is no light: plane[..., :3]' if a.ndim == 3 and a.shape[2] == 4 else
            ', and this one has its colours first: numpy.moveaxis(plane, 0, -1)' if a.ndim == 3 and a.shape[0] == 3 else ''))
    if a.ndim == 3 and a.shape[0] == 3:
        raise ValueError(f'{k} has the shape {a.shape}, which can be read in two ways. The colours come last: numpy.moveaxis(plane, 0, -1) puts them there, if they are first')
    if mosaic and a.ndim == 3:
        raise ValueError(f'{k} has three colours a pixel, and mosaic=True says one: leave mosaic= out')
    if size and a.shape != size:
        raise ValueError(f'{k} is {a.shape}, and the first plane {size}: all planes of a stack have one shape')
    h, w = a.shape[:2]
    if h % 2 or w % 2:
        raise ValueError(f'{k} is {w} x {h}, and the merge works on squares of 2 x 2 pixels: give plane[:{h - h % 2}, :{w - w % 2}]')
    if min(h, w) < SMALLEST:
        raise ValueError(f'{k} is {w} x {h}, and a stack has {SMALLEST} pixels a side or more: there are too few sizes of detail in less')
    return a


def _light(a, k, black, scale):
    """The light of a plane in steps over black, float32."""
    bad = None if a.dtype.kind != 'f' else ~np.isfinite(a)
    if bad is not None and bad.any():
        i, j = (int(v) for v in np.argwhere(bad)[0][:2])
        raise ValueError(f'{k} holds {int(bad.sum())} values that are no numbers (NaN or infinity), the first at x {j}, y {i}: fill them, or cut them off')
    if a.dtype == F and not black and scale == 1:
        return np.ascontiguousarray(a)
    return ((a.astype(np.float64) - black) * scale).astype(F)


def _believed(light, k, span, white, black):
    """Refuse light that shows that black or white is wrong."""
    some = light[::7, ::7]
    middle, low = float(np.median(some)), float(np.percentile(some, 1))
    if middle > span:
        raise ValueError(f'half of plane {k} is lighter than white={white:g}: white is the value at which the maker of the planes is full. Say the right one')
    if low < -.1 * span:
        raise ValueError(f'plane {k} goes far under black={black:g}: black is the value of no light at all. Say the right one')


# ---- its noise ----

class _Noise:
    """The variance that the merge reckons with, for each plane, [rows / 2, columns / 2], steps squared: of the mean of the two greens of 2 x 2
    pixels. `line`: by colour, [variance at no light, more of it a step of light], where it is known so."""

    def __init__(self, noise, variance, scale, twice, guess):
        self.scale, self.line, self.share, self.guess = scale, None, None, bool(guess)
        if sum(v is not None for v in (noise, variance, twice)) != 1:
            raise ValueError('say the noise once, by one of noise=, variance= and twice=. The merge averages what lies within the noise and keeps what stands over it, so nobody guesses '
                             'it for you. Where you know its spread: stack_from(planes, white=..., noise=0.01), or noise=(gain, read). Where you can make one plane two times: '
                             'stack_from(planes, white=..., twice=(a, b)) measures it. With neither: help("stack_from"), under Cannot')
        if guess and twice is not None:
            raise ValueError('guess=True says that nobody measured the noise, and twice= measures it: leave one of them out')
        self.each = variance
        if noise is not None:
            pair = np.asarray(noise, np.float64) if not callable(noise) else np.zeros(0)
            if pair.shape == ():
                self._sound(float(pair), 'noise=')
                self.line, self.says = [[float(pair) ** 2 * scale ** 2, 0.]] * 3, f'given, a spread of {float(pair):g} at every pixel'
            elif pair.shape == (2,) and (pair >= 0).all() and np.isfinite(pair).all() and pair.any():
                gain, read = map(float, pair)
                self.line, self.says = [[(read * scale) ** 2, gain * scale]] * 3, f'given, a gain of {gain:g} and a read noise of {read:g}'
            else:
                raise ValueError(f'noise={noise!r} is neither a spread over nought nor (gain, read), of which none is under nought and one is over it. '
                                 'For planes of made light without noise, give the smallest difference that you want seen. An array for each plane is variance=')
        elif variance is not None:
            self.says = 'given, a variance for each pixel of each plane'
        else:
            self._measured(*twice)

    @staticmethod
    def _sound(v, name):
        if not (np.isfinite(v) and v > 0):
            raise ValueError(f'{name}{v:g} is no spread of noise: it is over nought. For planes of made light without noise, give the smallest difference that '
                             'you want seen')

    def _measured(self, first, second):
        """From one plane made two times: `measured` below."""
        self.line, self.share, self.field, self.pixels = measured(first, second)
        gain, read = self.line[1][1] / self.scale, math.sqrt(self.line[1][0]) / self.scale
        self.says = f'measured from one plane made two times, in green a gain of {gain:.4g} and a read noise of {read:.4g}'

    def of(self, k, light, cells, laid):
        """Of plane k, whose light is `light` in steps; `cells`: its shape in squares of 2 x 2."""
        if self.line:
            a, b = self.line[1]
            green = light[..., 1] if light.ndim == 3 else light
            return (.25 * (2 * a + b * (np.maximum(green[::2, 1::2], 0) + np.maximum(green[1::2, ::2], 0)))).astype(F)
        try:
            v = self.each(k) if callable(self.each) else self.each if isinstance(self.each, np.ndarray) and self.each.ndim == 2 else self.each[k]
        except (IndexError, KeyError):
            raise ValueError(f'variance= has none for plane {k}: one for each plane, or one array for all') from None
        v = np.asarray(v)
        if v.dtype.kind not in 'uif':
            raise TypeError(f'variance= of plane {k} holds {v.dtype}, and a variance is a number')
        v = v[..., 1] if v.ndim == 3 and v.shape[2] == 3 else v
        whole = tuple(2 * n for n in cells)
        if v.shape not in (whole, cells):
            raise ValueError(f'variance= of plane {k} is {v.shape}. It is {whole}, one for each pixel, or {cells}, one for each square of 2 x 2: that of the mean '
                             'of its two greens, as a window has it')
        if not np.isfinite(v).all() or (v < 0).any() or not v.any():
            raise ValueError(f'variance= of plane {k} is nought everywhere, or under nought somewhere, or holds what is no number: a variance is over nought')
        if laid.rows is not None:
            v = np.maximum(laid.of(k, v.astype(F), 1. if v.shape == whole else .5), 0)
        if v.shape == whole:
            v = .25 * (v[::2, 1::2].astype(np.float64) + v[1::2, ::2])
        return v.astype(F) if self.scale == 1 else (v * self.scale ** 2).astype(F)


def measured(first, second):
    """The noise of one plane that was made two times, `first` and `second` in steps over black: by colour [variance at no light, more of it a step
    of light]; the share of it that each size of detail holds, against the variance of a cell; and the field of noise itself, in cells and in pixels, for the gate.

    The two hold the same light, so half the square of their difference is the variance. It is taken in 64 groups of cells of like light, and a
    line is laid through the groups, each weighted by its number and by one over the square of its own variance."""
    from .replay import differences, gaussian, noise_gain
    if first.shape != second.shape:
        raise ValueError(f'twice= holds two planes of different shapes, {first.shape} and {second.shape}')
    if np.array_equal(first, second):
        raise ValueError('twice= holds the same plane twice, value for value: that shows no noise. Make it a second time, with noise of its own')
    green = [v[..., 1] if v.ndim == 3 else v for v in (first, second)]
    _lie_on(*green)
    lines = []
    for c in range(first.shape[2] if first.ndim == 3 else 1):
        a, b = ((v[..., c] if v.ndim == 3 else v).astype(np.float64).ravel() for v in (first, second))
        mean = .5 * (a + b)
        if abs(float(np.sum((a - b) * mean)) / max(float(np.sum(mean * mean)), 1e-30)) > .01:
            raise ValueError('twice= holds two planes whose light differs by more than 1 part in 100, so their difference is not noise alone: make both under the same light')
        order = np.argsort(mean, kind='stable')
        groups = [g for g in np.array_split(order, 64) if len(g)]
        x = np.array([mean[g].mean() for g in groups])
        y = np.array([.5 * np.mean((a[g] - b[g]) ** 2) for g in groups])
        lines.append(_line(np.maximum(x, 0), y, np.array([len(g) for g in groups])))
    lines = lines * 3 if len(lines) == 1 else lines
    a, b = green
    pixels = ((a - b) / np.sqrt(2 * (lines[1][0] + lines[1][1] * np.maximum(.5 * (a + b), 0)))).astype(F)
    a, b = map(_cells, green)
    var = .5 * lines[1][0] + .5 * lines[1][1] * np.maximum(.5 * (a + b), 0)
    field = ((a - b) / np.sqrt(2 * var)).astype(F)
    n = levels(*field.shape)
    white, share = noise_gain(n), []
    for k, lv in enumerate(differences(gaussian(field, n))[:n]):
        inner = lv[4:-4, 4:-4]
        # A size with too few samples to measure holds what white noise holds there, against the size before it.
        share.append(float(np.mean(inner.astype(np.float64) ** 2)) if inner.size >= 4096 else share[-1] * float(white[k] / white[k - 1]))
    return lines, share, field, pixels


def _lie_on(a, b):
    """Refuse a pair of which one lies beside the other: then their difference holds the slopes of the picture, and is no noise."""
    mean = .5 * (a.astype(np.float64) + b)
    for axis, way in ((1, 'to the side'), (0, 'up or down')):
        slope, off = np.gradient(mean, axis=axis), b.astype(np.float64) - a
        power = float(np.sum(slope * slope))
        by = float(np.sum(slope * off)) / max(power, 1e-30)
        if abs(by) > .05 and abs(by) > 6 * math.sqrt(float(np.mean(off * off)) / max(power, 1e-30)):
            raise ValueError(f'twice= holds two planes of which one lies {abs(by):.2f} px {way} of the other, so their difference is not noise alone: lay them on each other, or make both '
                             'without moving anything')


def _line(x, y, n):
    """(variance at nought, slope), neither under nought, through y over x."""
    w = n / np.maximum(y, 1e-12) ** 2
    for _ in range(3):
        mx, my = np.average(x, weights=w), np.average(y, weights=w)
        spread = np.average((x - mx) ** 2, weights=w)
        slope = max(float(np.average((x - mx) * (y - my), weights=w) / spread), 0.) if spread > 1e-9 * max(mx * mx, 1) else 0.
        rest = my - slope * mx
        if rest < 0:
            slope, rest = float(np.average(x * y, weights=w) / np.average(x * x, weights=w)), 0.
        w = n / np.maximum(rest + slope * x, 1e-12) ** 2
    return [float(rest), slope]


# ---- planes that do not lie on each other ----

class _Laid:
    """Where each plane lies: (grow, dx, dy), which lays what stands at p of the plane on middle + grow * (p - middle) + (dx, dy) of the stack. It
    is sampled once, by the cubic of Catmull and Rom; where a plane does not reach, its outermost pixel goes on."""

    def __init__(self, placement, mosaic):
        self.rows = self.left = None
        if placement is None:
            return
        if mosaic:
            raise ValueError('placement= moves planes by parts of a pixel, and in a mosaic the neighbour has another colour: give planes of three colours')
        try:
            rows = np.asarray(placement, np.float64)
        except (TypeError, ValueError):
            rows = np.zeros(0)
        if rows.ndim != 2 or rows.shape[1] != 3 or not np.isfinite(rows).all() or (abs(rows[:, 0] - 1) > .25).any():
            raise ValueError('placement= has a row for each plane, (grow, dx, dy): how much larger it is laid, 1 for not at all and between .75 and 1.25, and by how many pixels it '
                             'moves to the right and down')
        self.rows = None if (rows == (1, 0, 0)).all() else rows

    @staticmethod
    def _taps(n, grow, d):
        at = (np.arange(n) - (n - 1) / 2 - d) / grow + (n - 1) / 2
        i = np.floor(at)
        t, i = at - i, i.astype(np.int64)
        by = (((2 - t) * t - 1) * t / 2, ((3 * t - 5) * t * t + 2) / 2, ((4 - 3 * t) * t + 1) * t / 2, (t - 1) * t * t / 2)
        return at, [(np.clip(i + k - 1, 0, n - 1), w.astype(F)) for k, w in enumerate(by)]

    def _moved(self, a, row, part=1.):
        grow, dx, dy = row
        for axis, d in ((1, dx), (0, dy)):
            _, taps = self._taps(a.shape[axis], grow, d * part)
            a = sum(np.take(a, i, axis) * w.reshape((-1, *[1] * (a.ndim - 1 - axis))) for i, w in taps)
        return a.astype(F)

    def of(self, k, a, part=1.):
        if self.rows is None or (self.rows[self._row(k)] == (1, 0, 0)).all():
            return a
        return self._moved(a, self.rows[k], part)

    def _row(self, k):
        if k >= len(self.rows):
            raise ValueError(f'placement= has {len(self.rows)} rows, and there are more planes: one row for each')
        return k

    def shares(self, betas, planes, n, white):
        """What the sampling leaves of the noise at each size, plane by plane: measured on made noise that is moved as the plane is."""
        from .replay import differences, gaussian
        if self.rows is None:
            return betas
        if len(self.rows) != planes:
            raise ValueError(f'placement= has {len(self.rows)} rows, and there are {planes} planes: one row for each')
        n, field, out = min(n, PROBED), np.random.default_rng(4).standard_normal((1280, 1280)).astype(F), []
        power = lambda f: np.array([np.mean(v[8:-8, 8:-8].astype(np.float64) ** 2) for v in differences(gaussian(_cells(f), n))[:n]])
        still, self.left = power(field), []
        for row, beta in zip(self.rows, betas):
            lies = (row == (1, 0, 0)).all()
            self.left.append(np.ones(n) if lies else power(self._moved(field, row)) / still)
            out.append(beta if lies else [float(F(v)) for v in self.left[-1] * (beta + white[len(beta):])[:n]])
        return out

    def noise(self, make):
        """A maker of the noise of plane k in cells, moved as that plane is: `make` gives it in pixels. A sampled plane has places with much noise left and places with little,
        and the gate meets both: one share for a whole plane does not say that."""
        return lambda lot, k: _cells(self._moved(make(lot), self.rows[k]) if (self.rows[k] != (1, 0, 0)).any() else make(lot))

    def says(self, high, wide):
        if self.rows is None:
            return 'Its planes are taken as they lie on each other: nothing was fitted'
        cut = []
        for n, d in ((wide, self.rows[:, 1]), (high, self.rows[:, 2])):
            reach = [np.flatnonzero((at >= 0) & (at <= n - 1)) for at, _ in (self._taps(n, g, v) for g, v in zip(self.rows[:, 0], d))]
            cut.append((max(int(r[0]) for r in reach), min(int(r[-1]) for r in reach)))
        (x0, x1), (y0, y1) = cut
        return (f'Its planes were laid by the placement that was given: nothing was fitted. All of them reach [{y0}:{y1 + 1}, {x0}:{x1 + 1}], rows and columns; outside of it the picture is not from '
                'all of them, and the outermost pixel of some goes on')


# ---- its gate: what noise alone reaches ----

def _cells(green):
    """The mean of the two greens of each 2 x 2 pixels."""
    return .5 * (green[::2, 1::2] + green[1::2, ::2])


def levels(high, wide):
    """How many sizes of detail the merge has in planes of so many cells: `level_sizes` of pyramid.rs."""
    n = 0
    while n < BANDS and min((high + 1) // 2, (wide + 1) // 2) >= LEAST:
        high, wide, n = (high + 1) // 2, (wide + 1) // 2, n + 1
    return n


@functools.lru_cache(32)
def _reckoned(planes):
    """The gate's three limits where nobody measured them, as the engine reckons them: from the spread of a mean of so many squares."""
    lot = np.random.default_rng(1)
    draw = lambda nu, *shape: lot.gamma(nu / 2, 2 / nu, shape)
    z = np.concatenate([np.stack([p.max(1), p.sum(1)]) for p in (draw(SMOOTH, 5000, planes) for _ in range(20))], 1)
    pair = lambda v: [float(q) for q in np.quantile(v, (.99, .999))]
    return {'measured': False, 'dominance': pair(z[0] / ((z[1] - z[0]) / (planes - 1))), 'coherence': pair(draw(SMOOTH, 400_000)), 'wide': pair(draw(225, 400_000))}


def _like(field, side):
    """A maker of new noise with the same pattern as `field`: white noise through the filter whose power is the field's."""
    b = 64
    power = np.zeros((b, b))
    for i in range(0, field.shape[0] - b + 1, b):
        for j in range(0, field.shape[1] - b + 1, b):
            power += np.abs(np.fft.fft2(field[i:i + b, j:j + b])) ** 2
    kernel = np.fft.fftshift(np.fft.ifft2(np.sqrt(power / power.mean())).real) * np.outer(*[np.hanning(b + 1)[:b]] * 2)
    full = np.zeros((side, side))
    full[:b, :b] = kernel
    passes = np.fft.rfft2(full)
    return lambda lot: np.fft.irfft2(np.fft.rfft2(lot.standard_normal((side, side))) * passes, (side, side)).astype(F)


def _shaped(share, side):
    """A maker of noise whose sizes of detail hold these shares: white noise, each size of it made stronger or weaker."""
    from .replay import collapse, differences, gaussian, noise_gain
    n = min(len(share), PROBED)
    if np.allclose(share[:n], noise_gain(BANDS)[:n], rtol=.02):
        return lambda lot: lot.standard_normal((side, side)).astype(F)
    split = lambda f: differences(gaussian(f, n))
    by, trial = np.ones(n), split(np.random.default_rng(2).standard_normal((side, side)).astype(F))
    build = lambda parts: collapse([F(g) * p for g, p in zip(by, parts)] + [parts[n]])
    for _ in range(12):
        now = np.array([np.mean(p[4:-4, 4:-4] ** 2) for p in split(build(trial))[:n]])
        by *= np.sqrt(np.asarray(share[:n]) / now)
    return lambda lot: build(split(lot.standard_normal((side, side)).astype(F)))


def limits(planes, n, share, make, rounds=2):
    """The gate's limits for `planes` planes, of each of `n` sizes: what the three tests of the engine reach in 1 and in .1 of 100 places where
    there is noise alone. Measured on made noise for the first sizes, as the engine measures its own, and reckoned for the others.
    `make(lot, k)` gives the noise of plane k in cells, and `share[k]` what each size holds of it."""
    from .replay import _box, _smooth, WIDE, differences, gaussian
    lot, deep = np.random.default_rng(3), max(min(PROBED, n - 1), 1)            # so many as the engine measures of its own
    found = [{'dominance': [], 'coherence': [], 'wide': []} for _ in range(deep)]
    for _ in range(rounds):
        sums = [None] * deep
        for plane in range(planes):
            for k, lv in enumerate(differences(gaussian(make(lot, plane), deep))[:deep]):
                e = _smooth(lv * lv)
                z = e / F(share[plane][k])
                sums[k] = [z, z.copy(), lv.copy(), e.copy()] if sums[k] is None else [np.maximum(sums[k][0], z), *(a + b for a, b in zip(sums[k][1:], (z, lv, e)))]
        for k, (most, all_, light, energy) in enumerate(sums):
            inner, power = np.s_[8:-8, 8:-8], light * light
            for name, v in (('dominance', most / ((all_ - most) / (planes - 1))), ('coherence', _smooth(power) / energy), ('wide', _box(power, WIDE) / _box(energy, WIDE))):
                found[k][name].append(v[inner].ravel())
    out = [{'measured': True} | {name: [float(q) for q in np.quantile(np.concatenate(v), (.99, .999))] for name, v in f.items()} for f in found]
    return out + [_reckoned(planes)] * (n - deep)


# ---- writing ----

def _block(data, at, out):
    """One block of planes.bin as the engine packs it: whole steps as u16, with a list of those that are none; as floats where they are many."""
    n, data = data.size, np.ascontiguousarray(data, '<f4')
    flat = data.reshape(-1)
    whole = (flat >= 0) & (flat <= 65535) & (flat == np.rint(flat)) & ~np.signbit(flat)
    odd = np.flatnonzero(~whole)
    if len(odd) > n // 4:
        text, listed = flat.tobytes(), n + 1
    else:
        text = np.where(whole, flat, 0).astype('<u2').tobytes() + odd.astype('<u4').tobytes() + flat[odd].tobytes()
        listed = len(odd)
    out.write(text)
    return [at, listed, hashlib.sha256(text).hexdigest()], at + len(text)


def _head(about, folder):
    text = json.dumps(about).encode()
    (folder / 'window.json').write_bytes(text)
    (folder / 'window.sha256').write_text(hashlib.sha256(text).hexdigest())


def _limits_given(gate, n):
    try:
        out = [{'measured': bool(g['measured'])} | {name: [float(v) for v in g[name]] for name in ('dominance', 'coherence', 'wide')} for g in gate]
        good = all(len(g[name]) == 2 and 0 < g[name][0] < g[name][1] < math.inf for g in out for name in ('dominance', 'coherence', 'wide'))
    except (TypeError, KeyError, ValueError):
        good, out = False, []
    if not good or len(out) != n:
        raise ValueError(f'gate= is a list of {n}, one for each size of detail in planes of this size, each with dominance, coherence and wide, two numbers that rise: '
                         "as w.about['thresholds'] of a window has them. Without it the call measures them on made noise")
    return out


def _shares(share, planes, n):
    """beta of each plane: a list of up to n numbers."""
    a = np.asarray(share, np.float64)
    a = np.tile(a, (planes, 1)) if a.ndim == 1 else a
    if a.ndim != 2 or len(a) != planes or not 1 <= a.shape[1] <= n:
        raise ValueError(f'share= has the shape {np.shape(share)}. It is what is left of the noise\'s variance at each size of detail: up to {n} numbers for planes of this '
                         f'size, or [{planes}, {n}], a row for each plane, as w.noise of a window has it')
    out = []
    for row in a:
        known = np.isfinite(row)
        many = int(known.sum())
        if not many or not known[:many].all() or (row[:many] <= 0).any() or (row[:many] > 4).any():
            raise ValueError('share= holds a number that is no share: each is over nought, and NaN stands only at the end, where it is as for white noise')
        out.append([float(F(v)) for v in row[:many]])
    return out


def _need(cells):
    """GB of memory that a merge of so many cells asks for."""
    return max(2., 1. + 1.5 * cells / 1e6)


@call
def stack_from(planes, *, white, black=0, noise=None, variance=None, twice=None, guess=False, share=None, gate=None, pieces=None, mosaic=False, linear=False,
               placement=None, step=None, what='', store=None, program=None):
    """Makes a stack of planes that are no shots: your own arrays, or another program's TIFFs.

    When: I drew this scene in numpy, so the truth is known. What does Strehl's merge make of it?
    Changes: nothing of yours. It keeps a folder in the store, arrays- and 24 signs, and never writes over one; delete that when nobody needs it. The arrays are only read.
        A store among shots, or one that holds a folder of them, is refused. It never asks.
    Group: Beside the calls
    Asked as: numpy arrays, planes that my program wrote, a simulated stack, a rendered stack, a drawn scene, aligned frames of my own, planes that are not RAW,
        without a capture, TIFF planes from another program, a microscope's planes, test the merge on a known truth, depth of field passes that Blender rendered
    Arguments:
        planes (a list of arrays): the planes in their order, front to back or back to front, each [rows, columns, 3] in red, green, blue, or [rows, columns] for one
            channel. Or an array on the disk, [plane, rows, columns, 3]; a generator; or the names of .npy and .tif files. One is read at a time. Sides are even, and
            128 pixels or more. Light is in proportion: twice the light, twice the number. The same plane twice is refused: its one noise would count as two.
        white (a number): the value at which the maker of the planes is full, in their own measure: 1.0, or 65535.
        black (a number): the value of no light at all. 0 without it.
        noise (a number, or a pair): the spread of one pixel's noise in that measure; or (gain, read), for a variance of gain * light + read ** 2.
        variance (an array for each plane, one for all, or a function of the plane's number): the noise's variance where it is another at each pixel: as large as the plane; or half as
            many rows and columns, for the mean of the two greens in each square of 2 x 2, as a window has it.
        twice (two arrays): one plane made two times under the same light, each with noise of its own. The noise is measured from them.
        guess (True or False): the noise is your guess. The stack and all that is made of it then say: noise not measured.
        share (numbers): what is left of the noise's variance at each size of detail, where neighbours share noise; one row, or a row for each plane. It does not say where in a
            plane much is left and where little. For planes that somebody sampled the gate's limits then come out too low, at the finest size by a fifth for a camera's planes: give gate= too.
        gate (a list): the merge's three limits at each size of detail, as w.about['thresholds'] of a window has them.
        pieces (a number of planes): how many planes the merge takes in one piece, for a window that you hand on: w.about['per_chunk'].
        mosaic (True or False): one colour a pixel: red at row 0, column 0, green beside and under it, blue at row 1, column 1.
        linear (True or False): says that whole numbers of 8 bits are in proportion to light. They are refused without it.
        placement (a row for each plane): (grow, dx, dy), for planes that do not lie on each other: the plane is laid grow times as large round the picture's middle, then dx
            pixels to the right and dy down.
        step (micrometres): from one plane to the next. It is written down and changes nothing.
        what (a sentence): where the arrays came from. Every print of the stack says it.
        store (a folder): where it is kept. Without one, BENCH_STORE.
        program (a built strehl): the engine. Without one, BENCH_PROGRAM.
    Example:
        import cv2, numpy                                # a drawn scene: three patches of fine texture, each sharp in a plane of its own
        lot = numpy.random.default_rng(1)
        soft = lambda a, s: cv2.GaussianBlur(a, (0, 0), s) if s else a
        drawn = soft(lot.standard_normal((160, 160)), 1) * .1
        def plane(k):                                    # one texture is in red alone, one in green alone, one in blue alone
            light = numpy.full((200, 600, 3), .1)
            for c, sharp in enumerate((3, 6, 9)):
                light[20:180, 20 + 200 * c:180 + 200 * c, c] += soft(drawn, 1.2 * abs(k - sharp))
            return light + lot.normal(0, .002, light.shape)
        w = stack_from([plane(k) for k in range(12)], white=1, noise=.002, what='three textures that a program drew')
        print(w)                                         # it says what it is, and warns: the merge looks for detail in green alone
        a = fold(w)                                      # window, lost, why, along, by_size, replay, finish and arms take it as well
        numpy.vstack([w.planes[3], w.planes[6], w.planes[9], a.light])
    Gives: a window of the whole picture, opened: help(w). w.folder opens it again, window(w.folder, at=(x, y), size=400) a place of it, and stack(w.folder) the whole picture
        as a photograph, for look, develop and measure. It stands as the arrays do: row 0 on top.
        Two planes make a stack. Seven make a photograph. With two to six, window, fold, lost, why, along, by_size and replay work, and w.whole is the merge as linear light in
        steps over black. There is no master, so finish, stack, and with them develop, look on a photograph and measure, do not take it. Do not give a plane twice, or an empty one,
        to reach seven: the merge counts each as a new look with noise of its own.
        The same arrays with the same words give the same stack again. The same values in another kind of number are another stack with the same light.
        THAT IT IS NO CAMERA'S goes with it into its own prints, its merges and finishes, the record beside every file that develop writes, the name and the description of its
        master, a .psd page of it or of its steps, and what panes and offer print. A picture without its record whose description another program took away says it no more.
        Somebody who writes false names of shots into the list is not stopped.
        IT DOES NOT YET GO into the record of a shelf's tool that is run from its card, the .psd of a camera's page that holds its finished file, the print of a page of steps,
        version.json, or the page over all studies. And retouch drops it: neither the picture that it writes nor the record beside that says it. Say it yourself there.
        The noise of drawn stacks, over that of the average of all planes: 1.03 to 1.14 on flat ground, up to 1.23 near a texture, up to 1.27 where neighbours share their noise.
        That is so with .999 of the sharp plane's detail kept in green: the plain average is quieter and keeps none. Where all planes hold one broad shape the engine's merge
        is far less quiet: 2.0 with waves of 250 pixels, half as strong as the light, and 5.2, one plane's own noise, with waves of 60 pixels, a tenth as strong.
        A window of a camera's stack, handed out and in again, gives the same merge to the byte:
        w = window(folder, turn=0).wide; a = w.about; stack_from(w.planes, white=a['white'] - a['black'], variance=[v[::2, ::2] for v in w.variance], share=w.noise,
        gate=a['thresholds'], pieces=a['per_chunk'], mosaic=len(a['sites']) == 4).
    Costs: up to 13 bytes a pixel of each plane on the disk, 5 for one colour a pixel, and one merge on the graphics card: some GB of memory for large planes. For a list, or a
        thing with .shape, it says both before the first plane, and refuses where there is too little. A generator tells neither size nor number: it says at the first plane how many
        there is room for, looks again before each, and stops in words where the room ends. It waits its turn as render.held does. Another program makes another copy, and it says which one
        may go. For 131 planes of 9500 x 6300 it says 105 GB of disk and 23 GB of memory, before the first plane. UNTRIED: a merge of that size. The largest that was made had 24
        planes of 3000 x 2000.
    Cannot: guess the noise. The merge averages what lies within the noise and keeps what stands over it: told ten times too little it keeps grain, told ten times too much it loses detail.
        With one shot a plane and no figures there is nothing fair to say. Make one plane twice, twice=(a, b). Or measure the spread on a part that is even in truth, away from any
        texture, and give it as noise= with guess=True: the merge then cannot promise that faint detail is kept nor that grain is gone, and all that is made of it says so.
        See detail that lies in red or blue alone: it comes out as the plain average of all planes, for the engine chooses its planes by green. In a drawn scene .19 of such detail was
        kept, and .999 of the same in green. It warns where such detail stands in the planes. Give that colour as one channel, a stack of its own, or bring the detail into green.
        Lay planes on each other: Strehl's fit reads RAW files alone. Give placement=, or planes that lie. A plane that was sampled has lost some of its finest detail, so this is no
        measure of what a merge of the shots themselves would hold. Beyond the edge of a plane its outermost pixel goes on, drawn out in lines: the print gives the rectangle that all
        planes reach as rows and columns, and master[y0:y1, x0:x1] cuts to it.
        Fit a lens, or its colours: those steps, the glint layer and the restoration are off. One step of every master stays: red and blue are made of green and of their difference from
        it, smoothed at 1 px. So measure red and blue on w.whole or on what fold gives, not on the master.
        Be a default, a control or a reference for a camera's merge, or have a recipe kept: keep_recipe takes a camera's shots alone. Keep the script and the arrays yourself.
        Tell a curve: 16 bits of a finished picture went through one as well, and the merge is wrong then without a word.
    Near: window, fold, made_stack, why, finish, stack
    """
    from . import Window, _aloud, _where
    program, store = needs(program, store)
    store = pathlib.Path(store)
    _where(store)
    _knows_windows(program, store)
    span =_span(white, black)
    scale = 1. if OWN[0] <= span <= OWN[1] else STEPS / span
    names = 'the first of twice=', 'the second of twice='
    pair = [_light(_checked(_array(v, n), n, None, mosaic, linear), n, black, scale) for n, v in zip(names, _two(twice))] if twice is not None else None
    if pair and mosaic:
        raise ValueError('twice= measures planes of one channel or of three colours. For a mosaic give noise=(gain, read)')
    of_noise = _Noise(noise, variance, scale, pair, guess)
    if share is not None and pair:
        raise ValueError('share= and twice= both say what is left of the noise at each size: twice= measures it. Leave share= out')
    if step is not None and not (_number(step) and step > 0):
        raise ValueError(f'step={step!r}: micrometres from one plane to the next, over nought, or leave it out')
    if pieces is not None and not (isinstance(pieces, (int, np.integer)) and pieces > 0):
        raise ValueError(f'pieces={pieces!r} is a number of planes, 1 or more, or leave it out')
    laid = _Laid(placement, mosaic)
    each, many, shape = _in_order(planes)
    room = _Room(store, many, mosaic, _aloud)
    if shape:                                                       # known before the first plane is asked for
        room.of(_checked(np.broadcast_to(np.zeros((), 'u2'), shape), 'plane 0', None, mosaic, linear).shape)
    part = pathlib.Path(tempfile.mkdtemp(prefix='arrays-', suffix=f'.part-{os.getpid()}', dir=store))
    try:
        frames, seen, size, bright, colours = [], [], None, 0., _Colours()
        with open(part / 'planes.bin', 'wb') as out:
            at = 0
            for k, given in enumerate(each):
                a = _checked(_array(given, f'plane {k}'), f'plane {k}', size, mosaic, linear)
                if size is None:
                    size, cells, sites = a.shape, tuple(n // 2 for n in a.shape[:2]), SITES if mosaic else SITES + CARRIED
                    room.of(size)
                room.before(k)
                light = _light(a, f'plane {k}', black, scale)
                _believed(light, k, span * scale, white, black)
                seen.append(_seen(a))
                if (same := [p['sha256'] for p in seen].index(seen[-1]['sha256'])) < k:
                    raise ValueError(f'plane {k} is plane {same}, value for value: the noise of the two is one, and the merge would count it as two. Leave one of them out')
                bright, light = max(bright, float(light.max())), laid.of(k, light)
                blocks = []
                for data in (*(light[dy::2, dx::2, c] if light.ndim == 3 else light[dy::2, dx::2] for dx, dy, c in sites), of_noise.of(k, light, cells, laid)):
                    block, at = _block(data, at, out)
                    blocks.append(block)
                colours.see(light)
                frames.append({'plane': k, 'chunk': k // int(pieces) if pieces else 0, 'beta': [], 'blocks': blocks})
        n = len(frames)
        if n < 2:
            raise ValueError(f'planes= holds {"one plane" if n else "no plane"}, and a stack is two or more' + ('' if n else '. A generator gives its planes once: make a new one for each call'))
        if bright < 1:
            raise ValueError(f'the lightest value of all planes lies {bright / scale:.3g} over black, and white {span:g}: that is under one step of light. Say the white that the planes are full at')
        if many is None and n < FINISHED:
            _aloud(_few(n))
        about = _about(frames, seen, cells, sites, of_noise, laid, colours, share, gate, pieces, span * scale, size) | {'build': closed.sha(program)}
        about[MARK] |= {'what': ' '.join(str(what).split()), 'step_um': None if step is None else float(step), 'steps_a_unit': scale, 'asked': {
            'white': float(white), 'black': float(black), 'mosaic': bool(mosaic), 'linear': bool(linear), 'noise': None if noise is None else np.asarray(noise, np.float64).tolist(),
            'twice': [_seen(np.asarray(_array(v, n))) for n, v in zip(names, twice)] if pair else None, 'variance': variance is not None, 'share': share is not None, 'gate': gate is not None,
            'placement': None if laid.rows is None else laid.rows.tolist(), 'pieces': None if pieces is None else int(pieces)}}
        about['stack'] = _named(seen, about[MARK]['asked'])
        about['key'] = hashlib.sha256(json.dumps(about, sort_keys=True).encode()).hexdigest()
        folder = store / f'arrays-{about["key"][:24]}'
        if not folder.is_dir():
            _merged(part, about, program, store)
            closed.folder(folder)                                   # hours may have gone, and shots may have come
            with contextlib.suppress(FileExistsError):              # somebody else made the same one meanwhile
                closed.patiently(lambda: closed.named(part, folder))
            for line in _others(store, folder, about):
                _aloud(line)
        w = Window(folder, program, store, 0)
        if about[MARK]['warned']:
            _aloud(about[MARK]['colours'])
        return w
    finally:
        if part.exists():
            closed.discard(part)


# ---- the parts of that ----

def _number(v):
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool) and math.isfinite(v)


_KNOW = set()                                   # programs that were asked already, each with the time it was written


def _knows_windows(program, store):
    """Refuse a program that cannot fold a kept window, before a plane is written. It is asked as every job of the engine is started: by
    `_run`, with settings of its own and not the person's."""
    from . import _environment, _run
    this = str(program), program.stat().st_mtime_ns
    if this in _KNOW:
        return
    out = pathlib.Path(tempfile.mkdtemp(prefix='fold-', dir=store))
    try:
        _run([program, 'window', '--help'], _environment(store, {}), out / 'log.txt')
    except RuntimeError as why:
        raise RuntimeError(pace.too_old(program, str(why)).strip() or str(why)) from None
    finally:
        closed.discard(out)
    _KNOW.add(this)


def _in_order(planes):
    """(what gives the planes, how many, the shape of one), the last two None where nobody knows them before the first."""
    if isinstance(planes, (str, os.PathLike)):
        raise TypeError(f'planes= is a list, and {str(planes)!r} is one path. For the files of a folder: sorted(pathlib.Path(folder).glob("*.tif"))')
    shape = getattr(planes, 'shape', None)
    if isinstance(shape, tuple):
        if len(shape) < 3 or len(shape) == 3 and shape[2] in (1, 3):
            raise ValueError(f'planes= is one array {shape}, and that is a single plane. A stack is two or more: [plane, plane, ...]')
        if shape[0] < 2:
            raise ValueError(f'planes= holds {"one plane" if shape[0] else "no plane"}, and a stack is two or more')
        return (planes[k] for k in range(shape[0])), shape[0], shape[1:]
    try:
        each = iter(planes)
    except TypeError:
        raise TypeError(f'planes= is a list of arrays, and this is {type(planes).__name__}') from None
    return each, len(planes) if hasattr(planes, '__len__') else None, None


def _few(n):
    return (f'{n} planes make a stack and no photograph, which takes {FINISHED}: Strehl finishes no fewer. fold, lost, why, along, by_size and replay take this one; it will have no '
            'master, so finish and stack do not')


class _Room:
    """The disk and the memory that a stack takes: said before the first plane where the number is known, and looked at before each where it is not."""

    def __init__(self, store, many, mosaic, say):
        self.store, self.many, self.a_pixel, self.say, self.size = store, many, 5 if mosaic else 13, say, None

    def free(self):
        return shutil.disk_usage(self.store).free

    def of(self, shape):
        if self.size:
            return
        self.size, pixels = shape, shape[0] * shape[1]
        # Beside the planes, for the length of the merge: its light three times, and the master.
        self.each, self.beside, self.need = pixels * self.a_pixel, 48 * pixels + 1e8, _need(pixels / 4)
        plane, memory = f'{shape[1]} x {shape[0]} px', f'about {self.need:.0f} GB of memory'
        pace.never('the merge of a stack from arrays', self.need, 'BENCH_NEED_GB')
        if self.many is None:
            fit = max(int((self.free() - self.beside) // self.each), 0)
            self.say(f'nobody knows how many planes will come. Each of {plane} takes up to {self.each / 1e9:.2f} GB, there is room for {fit}, and the merge takes {memory}')
            return
        disk = self.each * self.many + self.beside
        if disk > self.free():
            raise OSError(f'{self.many} planes of {plane} take up to {disk / 1e9:.1f} GB in {self.store}, where {self.free() / 1e9:.1f} are free, and {memory}. Nothing was written: '
                          'name another store, or give fewer planes')
        if disk > 1e9:
            self.say(f'{self.many} planes of {plane}: up to {disk / 1e9:.1f} GB in {self.store}, and {memory}')
        if self.many < FINISHED:
            self.say(_few(self.many))

    def before(self, k):
        if self.free() < self.each + self.beside:
            raise OSError(f'{self.store} has no more room after {k} planes: {self.free() / 1e9:.2f} GB are free, and one more takes up to {self.each / 1e9:.2f}, the merge '
                          f'{self.beside / 1e9:.2f} beside it. The stack was not made, and nothing of it was left')


def _seen(a):
    return {'sha256': hashlib.sha256(np.ascontiguousarray(a)).hexdigest(), 'shape': list(a.shape), 'kind': str(a.dtype)}


class _Colours:
    """Where detail stands in red or blue and not in green. The engine chooses planes by green, so the merge averages such detail away.

    In squares of 16 pixels: the power of the finest detail in each plane, over that of the other planes. Noise alone does not reach twice the others; what is
    sharp in one plane does."""

    def __init__(self):
        self.most = self.all = None
        self.n = 0

    def see(self, light):
        self.n += 1
        if light.ndim < 3:
            return
        import cv2
        h, w = (n // 16 * 16 for n in light.shape[:2])
        power = []
        for c in range(3):
            v = np.ascontiguousarray(light[:h, :w, c])
            v = v - cv2.GaussianBlur(v, (0, 0), 1.5)
            power.append((v * v).reshape(h // 16, 16, w // 16, 16).mean((1, 3)))
        power = np.stack(power)
        self.most, self.all = (power, power.copy()) if self.most is None else (np.maximum(self.most, power), self.all + power)

    def says(self, mosaic):
        """(a sentence, whether it is a warning)."""
        plain = 'Which planes are sharp is looked for in green alone'
        if self.most is None:
            return plain if mosaic else ONE, False
        over = self.most / np.maximum((self.all - self.most) / max(self.n - 1, 1), 1e-12)
        other, green = np.maximum(over[0], over[2]) > 2, over[1] > 1.5
        some, lost = int((other | (over[1] > 2)).sum()), int((other & ~green).sum())
        if not lost or lost < .01 * some:
            return plain, False
        return (f'{plain}, and here detail stands in red or blue and not in green: in {lost} of the {some} squares of 16 px that are sharp in some plane, {lost / some:.0%}. THERE THE MERGE '
                'AVERAGES IT AWAY', True)


def _about(frames, seen, cells, sites, of_noise, laid, colours, share, gate, pieces, white, size):
    """The list of the stack as the engine reads it, but for the program, the key and the merge."""
    n, sizes, (h, w) = len(frames), levels(*cells), cells
    from .replay import noise_gain
    plain = [float(v) for v in noise_gain(sizes)[:sizes]]
    betas = _shares(share, n, sizes) if share is not None else [[float(F(v)) for v in of_noise.share]] * n if of_noise.share else [[]] * n
    betas = laid.shares(betas, n, sizes, plain)
    for frame, beta in zip(frames, betas):
        frame['beta'] = beta
    white_alone = share is None and not of_noise.share
    words = [SAYS, *(['noise not measured'] if of_noise.guess else []), *(['noise counted as white'] if white_alone else [])]
    if gate is not None:
        thresholds, of_gate = _limits_given(gate, sizes), "The gate's limits were given"
    else:
        thresholds = limits(n, sizes, *_made(of_noise, laid, betas, plain, n, sizes))
        many = sum(t['measured'] for t in thresholds)
        words.append("the gate's limits: at the finest sizes measured on made noise of the noise that was given, at the coarser ones reckoned; none measured on this stack")
        of_gate = (f"The gate's limits: at the {many} finest sizes measured on made noise of the noise that was given, at the {sizes - many} coarser ones reckoned; none measured on this stack")
    says = f'Its noise was {of_noise.says}' + (', which is a guess: noise not measured' if of_noise.guess else '') + (
        '; noise counted as white' if white_alone else '; its share at each size of detail was ' + ('measured with it' if of_noise.share else 'given')) + (
        ', less what the placement takes' if laid.rows is not None else '')
    sentence, warned = colours.says(len(sites) == 4)
    mark = {'says': SAYS, 'marks': words, 'noise': says, 'gate': of_gate, 'placed': laid.says(*size[:2]), 'colours': sentence, 'warned': warned, 'planes': seen}
    return {'form': 3, 'cover': SAYS, 'domain': SAYS, 'map_sha256': None,
            'rect': [0, 0, w, h], 'grid': [w, h], 'planes': len(sites), 'sites': sites, 'black': 0., 'white': float(white), 'per_chunk': min(int(pieces or n), n),
            'halves': int(pieces or n) >= n,            # as the engine: two half-stacks only where all planes are one piece
           
            'merge': MERGE, 'switches': {}, 'recipe': {}, 'frames': frames, 'thresholds': thresholds, MARK: mark} | ({'noise': of_noise.line} if of_noise.line else {})


def _named(seen, asked):
    """The stack's name in its list: its planes, and what puts their light into another measure or to another place. Light of the same name can be laid in."""
    its = {k: asked[k] for k in ('white', 'black', 'placement', 'mosaic')}
    return ['arrays', hashlib.sha256(json.dumps([seen, its], sort_keys=True).encode()).hexdigest()]


def _made(of_noise, laid, betas, plain, n, sizes):
    """What `limits` folds: what each size holds of each plane's noise, and the maker of it."""
    if laid.rows is None:
        typical = np.mean([(b + plain[len(b):])[:sizes] for b in betas], 0)
        make = _like(of_noise.field, 640) if of_noise.share else _shaped(typical, 640)
        return [typical] * n, lambda lot, k: make(lot)
    from .replay import differences, gaussian
    make = _like(of_noise.pixels, 1280) if of_noise.share else lambda lot: lot.standard_normal((1280, 1280)).astype(F)
    deep, lot, make = len(laid.left[0]), np.random.default_rng(5), laid.noise(make)
    share = [[float(np.mean(v[8:-8, 8:-8].astype(np.float64) ** 2)) for v in differences(gaussian(make(lot, k), deep))[:deep]] for k in range(n)]
    return share, make


def _others(store, folder, about):
    """What to say of the same arrays that another program folded."""
    mine = [p['sha256'] for p in about[MARK]['planes']]
    for file in store.glob('arrays-*/planes.bin'):
        its = _mark_in(file.parent)
        if file.parent != folder and its and not its.get('half') and [p['sha256'] for p in its.get('planes', [])] == mine and its.get('asked') == about[MARK]['asked']:
            yield (f'{file.parent} holds the same planes, {file.stat().st_size / 1e9:.2f} GB, made with another program or in other words. If nobody needs it, '
                   'that folder may go')


def _two(twice):
    try:
        first, second = twice
    except (TypeError, ValueError):
        raise ValueError('twice= is two arrays, (a, b): the same plane made two times, each with noise of its own') from None
    return first, second


def _span(white, black):
    if not (_number(white) and _number(black)):
        raise ValueError(f'white={white!r} and black={black!r} are numbers: the values of a full pixel and of no light, in the measure of the planes')
    if white <= black:
        raise ValueError(f'white={white:g} is not over black={black:g}: they are the values of a full pixel and of no light, in the measure of the planes')
    return float(white) - float(black)


def _left_out(about):
    out = ["Left out, for each is made for a camera and its lens: the fit of the lens, the fit of its colours, the white balance, the camera's colour matrix, the glint layer "
           'and the restoration. The three colours are taken as those of a screen',
           'Not left out: a finish makes red and blue of green and of their difference from it, smoothed at 1 px, as in every master of Strehl. The merge itself, w.whole, has them as they were folded']
    if about['planes'] == 4:
        out.pop()
    if len(about['frames']) < FINISHED:
        out.append(_few(len(about['frames'])))
    if about.get('noise') and about['noise'][1][0] + about['noise'][1][1] * about['white'] < 1:
        out.append('Its noise is under one step of light everywhere, and the merge reckons with one step at the least: detail fainter than that is averaged as noise')
    return out


def finished(w):
    """Refuse a stack that no finish takes, in words, before the engine is asked."""
    if getattr(w, 'about', {}).get(MARK) and len(w.about['frames']) < FINISHED:
        raise ValueError(_few(len(w.about['frames'])))


def again(w):
    """How a stack from arrays that is not as it was kept comes back; '' for a camera's."""
    return ('Delete that folder, and the same call of stack_from(...), with the same arrays, makes it again' if w.about.get(MARK) else '') if hasattr(w, 'about') else ''


def _merged(part, about, program, store):
    """The engine's own merge of all planes, and its own finish of that, without glint layer and restoration: whole.f32 and the master."""
    from . import _environment, _run
    cells = about['rect'][2] * about['rect'][3]
    empty = np.zeros((about['planes'], cells), '<f4').tobytes()
    (part / 'whole.f32').write_bytes(empty)
    line = about.get('noise') or [[1., 0.]] * 3
    record = {'key': about['key'], 'files': None, 'build': about['build'], 'from': SAYS, 'beyond': None, 'gains': [1., 1., 1.], 'matrix': [SCREEN, 'none: ' + SAYS],
              'stops': 0., 'ceiling': None, 'ceilings': [1.], 'noise': [[float(b), math.sqrt(a)] for a, b in line], 'subject': None, 'restoration': 'Off'}
    text = json.dumps(record, indent=1).encode()
    (part / 'finish.json').write_bytes(text)
    (part / 'finish.sha256').write_text(hashlib.sha256(text).hexdigest())
    (part / 'fill.json').write_text(json.dumps({'refused': _left_out(about), 'warnings': [], 'stack': None}), 'utf-8')
    _head(about | {'whole_sha256': hashlib.sha256(empty).hexdigest(), MARK: about[MARK] | {'half': True}}, part)
    del empty
    need = _need(cells)
    out, finish = pathlib.Path(tempfile.mkdtemp(prefix='fold-', dir=store)), len(about['frames']) >= FINISHED
    try:
        pace.look_first(need)
        with pace.held('a stack from arrays', need, 'BENCH_NEED_GB'):
            _run([program, 'window', part, '--on', 'card', *(['--finish'] if finish else []), '--as-filled', '--out', out / 'fold'], _environment(store, {}), out / 'log.txt')
        whole = (out / 'fold/light-card.f32').read_bytes()
        if finish:
            shutil.move(out / 'fold' / json.loads((out / 'fold/fold.json').read_text())['card']['finished']['file'], part / FILE)
    finally:
        closed.discard(out)
    (part / 'whole.f32').write_bytes(whole)
    if finish:
        import tifffile
        with tifffile.TiffFile(part / FILE, mode='r+b') as t:
            tag = t.pages[0].tags['ImageDescription']
            first, nl, rest = tag.value.partition('\n')
            tag.overwrite(f'{first} {SAYS[0].upper()}{SAYS[1:]}.{nl}{rest}')
        quote = json.dumps
        (part / f'{FILE}.made.toml').write_text('\n'.join([f'picture = {quote(FILE)}', f'picture_sha256 = {quote(closed.sha(part / FILE))}', f'program_sha256 = {quote(about["build"])}',
                                                f'marks = {quote([m.upper() for m in about[MARK]["marks"]])}', f'left_out = {quote(_left_out(about))}', f'placed = {quote(about[MARK]["placed"])}',
                                                'owed = []']) + '\n', 'utf-8')
    _head(about | {'whole_sha256': hashlib.sha256(whole).hexdigest()}, part)

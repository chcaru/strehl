"""lies_on: is a whole render the merge that its record names? Its light is held against the fold of a kept place.

Each whole render measures the lens on its own merge and designs its own restoration, so two sound renders of one stack part a little, most at
glints. By its size alone that cannot be told from a switch that is missing: on the green scarab both were .0004 to .0007 of white. Two
things do tell them apart: how far the render lies on the way from the fold without a switch to the fold with it, and whether a small
filter, the same everywhere, carries the fold over to the render. The figures are in `experiments/agent-toolbox-build/masters`."""
import contextlib
import sys

import cv2
import numpy as np

from . import photograph as ph
from .first_look import FirstLook, beyond, file_of
from .help import call

SHIFT, BY = .03, .1                                 # px: how far a render may lie off, and how far the control is moved
BRIGHT = .002                                       # how far the middle of its light may be off, as a share: green
TINT = .006                                         # and how far red and blue may be off green: of sound renders restored otherwise, up to .0035
SAME = 1e-4                                         # of white: 99 % of the px nearer than this, and no filter is asked for
CELL, PART, MANY = 40, .2, .05                      # px; a cell parts where a tenth of its px are off by this share of its drawing; and how many cells make it all
FILTER = .2                                         # the share of the difference that one small filter must carry
THERE, BLOCK, HALF = .1, 120, .5                    # how far off 1 the place on the way may lie; px of a block, and how far each must lie at the least
REACH = 5                                           # px: of the small filter
GLINT, OFF = .6, 8                                  # of white; px from it
EDGE = 320                                          # px from where the kept window was cut open, where a finished place is not yet true
LEAST = 240                                         # px: what must be left of the place
STANDS_ON = {'STREHL_PYRAMID_COARSE_EVIDENCE': ('STREHL_PYRAMID_PITS',)}      # which the program refuses without the first
GOOD = ('the same', 'restored another way')
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)


def moved(v, by=BY):
    """The light moved along x by a part of a px, and nothing else done to it."""
    f = np.fft.rfftfreq(v.shape[1]).astype(np.float32)[None, :] * np.complex64(-2j * np.pi * by)
    return np.stack([np.fft.irfft(np.fft.rfft(v[..., k], axis=1) * np.exp(f), n=v.shape[1], axis=1).astype(np.float32) for k in range(3)], -1)


def shift(p, q):
    """How far q lies off p, in px, x and y: least squares over the slopes of the root of green."""
    p, q = (np.sqrt(np.maximum(v[..., 1], 0)) for v in (p, q))
    gy, gx = np.gradient((p + q) / 2)
    t = p - q
    a = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]], float)
    if np.linalg.cond(a) > 1e6:
        raise ValueError('nothing is drawn there, so nobody can say whether it moved')
    return np.linalg.solve(a, [float((gx * t).sum()), float((gy * t).sum())])


def _glints(*lights):
    near = np.max([v.max(2) for v in lights], 0) > GLINT
    return cv2.dilate(near.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * OFF + 1,) * 2)) > 0


def _cells(v, how):
    h, w = (n // CELL for n in v.shape[:2])
    return how(v[:h * CELL, :w * CELL].reshape(h, CELL, w, CELL, -1).swapaxes(1, 2).reshape(h, w, -1))


def _filtered(d, f, far):
    """The share of the difference that one small filter carries, the same on the whole place and even to all sides, from the three colours of the
    fold into each: fitted on every second cell of those far from a glint, and asked on the others. The mean of the colours. 0 where too little is far."""
    i, j = np.indices(far.shape) // CELL
    odd = (i + j) % 2 == 0
    fit, ask = (np.flatnonzero((far & s).ravel()) for s in (odd, ~odd))
    if min(len(fit), len(ask)) < 4000:
        return 0.
    fit, ask = (v[::max(1, len(v) // 40000)] for v in (fit, ask))
    w = 1 / np.sqrt(np.maximum(f[..., 1], .002)).ravel()        # as noise goes with light
    rows, cols, out = [], [], []
    for c in range(3):
        for a in range(REACH + 1):
            for b in range(REACH + 1):
                k = np.zeros((2 * REACH + 1,) * 2, np.float32)
                k[[REACH + a, REACH + a, REACH - a, REACH - a], [REACH + b, REACH - b] * 2] = 1
                k /= k.sum()
                k[REACH, REACH] -= 1                # light is moved about and none is made
                if a or b:
                    v = cv2.filter2D(f[..., c], -1, k).ravel()
                    rows.append((v[fit] * w[fit]).astype(float))
                    cols.append((v[ask] * w[ask]).astype(float))
    rows, cols = np.stack(rows, 1), np.stack(cols, 1)
    for c in range(3):
        y, z = ((d[..., c].ravel()[s] * w[s]).astype(float) for s in (fit, ask))
        best, all_ = np.linalg.lstsq(rows, y, rcond=None)[0], float((z ** 2).sum())
        out.append(1 - float(((z - cols @ best) ** 2).sum()) / all_ if all_ else 0.)
    return float(np.mean(out))


def way(m, without, with_):
    """(how far m lies on the way from one fold to the other, away from glints: 0 at the first, 1 at the second; the same for the block of BLOCK px that
    lies least far, of those where the two part most). None where the two are alike."""
    e, far = with_ - without, ~_glints(with_, without)
    if not far.any() or np.quantile(np.abs(e[far]).max(1), .99) < SAME:
        return None
    w = np.where(far, 1 / np.maximum(np.maximum(with_[..., 1], without[..., 1]), .002), 0)[..., None]
    h, wide = (n // BLOCK for n in far.shape)
    block = lambda v: v[:h * BLOCK, :wide * BLOCK].reshape(h, BLOCK, wide, BLOCK, 3).sum((1, 3, 4))
    top, under = (m - without) * e * w, e * e * w
    t, u = block(top), block(under)
    much = u >= np.median(u[u > 0])
    return float(top.sum() / under.sum()), float((t[much] / u[much]).min())


def kind(m, f):
    """(what the light m is to the fold f, in the words of `Lies.kind`, the figures behind it)."""
    n = {'shift': float(np.hypot(*shift(f, m)))}
    d, near = m - f, _glints(m, f)
    lit = (f[..., 1] > .02) & ~near
    green = 1.
    for c, name in ((1, 'light'), (0, 'red'), (2, 'blue')):
        s = lit & (f[..., c] > .005)
        n[name] = float(np.median(m[s][:, c] / f[s][:, c])) if s.sum() > 1000 else green
        green = n['light']
    a = np.abs(d).max(2)
    n['away'], n['near'] = (float(np.quantile(a[s], .99)) if s.any() else 0. for s in (~near, near))
    drawn = f - blur(f, 3)
    cells = _cells(a, lambda v: np.quantile(v, .9, axis=2)) / (np.sqrt(_cells(drawn, lambda v: (v ** 2).mean(2))) + 3e-4)
    over = cells > PART
    n['cells'], n['worst'] = float(over.mean()), tuple(int(v) * CELL + CELL // 2 for v in np.unravel_index(cells.argmax(), cells.shape))
    if n['shift'] > SHIFT:
        return 'moved', n
    if abs(n['light'] - 1) > BRIGHT:
        k, more = kind(m / np.float32(n['light']), f)           # as if its light were right
        if k in GOOD:
            return ('brighter' if n['light'] > 1 else 'darker'), n | {'filter': more.get('filter')}
    tinted = max(abs(n[c] / n['light'] - 1) for c in ('red', 'blue')) > TINT
    if tinted and kind(m / np.float32([n['red'], n['light'], n['blue']]), f)[0] in GOOD:
        return 'another colour', n
    if over.mean() > MANY:
        return 'another merge', n
    if over.any():
        return 'another merge in a part', n
    if tinted:                                      # and something else, too faint for a name
        return 'another colour', n
    if n['away'] <= SAME:
        return 'the same', n
    far = cv2.erode((~near).astype(np.uint8), np.ones((2 * REACH - 1,) * 2, np.uint8)) > 0
    n['filter'] = _filtered(d, f, far)
    return ('restored another way' if n['filter'] >= FILTER else 'not explained'), n


SAYS = {'the same': 'IT IS THE MERGE THAT ITS RECORD NAMES, here, and the restoration is the same too',
        'restored another way': 'IT IS THE MERGE THAT ITS RECORD NAMES, here, restored a little another way: each whole render measures the lens itself',
        'moved': 'IT LIES ELSEWHERE than the fold', 'brighter': 'IT IS THE FOLD, BUT BRIGHTER', 'darker': 'IT IS THE FOLD, BUT DARKER',
        'another colour': 'ITS COLOUR IS NOT THE FOLD\'S',
        'another merge': 'IT IS ANOTHER MERGE', 'another merge in a part': 'A PART OF IT IS ANOTHER MERGE',
        'a switch is not in it': 'A SWITCH THAT ITS RECORD NAMES IS NOT IN ITS LIGHT, or not all over this place',
        'not explained': 'IT PARTS FROM THE FOLD, and neither a shift, nor its brightness, nor another restoration explains it',
        'cannot say': 'THIS PLACE CANNOT SAY: a wrong render would pass here too'}


GIVEN = {'the same': 'IT IS THE FIRST FOLD, here, and the restoration is the same too',
         'restored another way': 'IT IS THE FIRST FOLD, here, restored a little another way: each whole render measures the lens itself',
         'a switch is not in it': 'WHAT PARTS THE FIRST FOLD FROM ANOTHER IS NOT IN ITS LIGHT, or not all over this place'}


class Lies:
    """Whether a render's light is the merge that its record names, at one place. `holds`: True, False, or None where the place cannot say.
    `kind`: 'the same', 'restored another way', 'moved', 'brighter', 'darker', 'another colour', 'another merge', 'another merge in a part',
    'a switch is not in it', 'not explained' or 'cannot say'. `figures`: {what was measured: its number}. `way`: {fold: (how far the render lies on the way from it to the
    fold of all its switches, the same for the block of 120 px that lies least far)}, 1 for there and 0 for not begun, None where the two folds are alike here. `controls`: {what must not hold: the
    kind that it was given}. `blind_to`: the switches that do nothing at this place, so that nothing is said of them. `unseen`: those that no
    kept window can show. `instead`: the name of the fold that it is after all, or None. `at`: x, y of the cell that parts most. `folds`: what it was held against."""

    def __init__(self, w, folds, record):
        self._w, self.folds, self.record = w, folds, record
        self.holds, self.kind, self.figures, self.way, self.controls, self.blind_to, self.unseen, self.at = None, 'cannot say', {}, {}, {}, [], [], None
        self.instead = None

    def __repr__(self):
        n = self.figures
        says = SAYS if self.record else SAYS | GIVEN        # with folds= nobody looked at the record
        out = [f'{says[self.kind]}.' + (f' IT IS THE FOLD {self.instead}.' if self.instead else ''),
               f'  Off the fold by {n["shift"]:.4f} px; its light in green {n["light"]:.4f} of the fold\'s, red {n["red"]:.4f}, blue {n["blue"]:.4f}. 99 % of the px within {n["away"]:.6f} of white away from glints, '
               f'{n["near"]:.6f} beside them.',
               f'  {n["cells"]:.1%} of the cells of {CELL} px part by over {PART} of their drawing; the most at {self.at[0]}, {self.at[1]}.']
        if n.get('filter') is not None:
            out.append(f'  One small filter carries {n["filter"]:.0%} of the difference; {FILTER:.0%} and more is taken for another restoration.')
        out += [f'  On the way from the fold {name} to the first one: {t[0]:.3f}; its block of {BLOCK} px that is least far: {t[1]:.2f}.'
                for name, t in self.way.items() if t is not None]
        if self.kind == 'another merge':
            out.append('  Which one: fold what you suspect, arms(w, {...}, finished=True), and ask again with folds=.')
        if self.blind_to:
            out.append(f'  Nothing is said of {", ".join(self.blind_to)}: at this place the fold is the same without it. Ask at another one.')
        if self.unseen:
            out.append(f'  No kept window shows {", ".join(self.unseen)}: of that nothing is said.')
        out.append('  Must not hold: ' + '; '.join(f'{k}: {v}' + (' (IT PASSES)' if v in GOOD and not self.instead else '') for k, v in self.controls.items()) + '.')
        return '\n'.join(out)


class _Once:
    """Lets each line through once: every fold would say the same of the window."""

    def __init__(self, to):
        self.to, self.said, self.rest = to, set(), ''

    def write(self, text):
        *lines, self.rest = (self.rest + text).split('\n')
        for line in lines:
            if line not in self.said:
                self.said.add(line)
                self.to.write(line + '\n')

    def flush(self):
        self.to.flush()


def _inside(w):
    """The part of the place that is true: EDGE px off each side where the window was cut out of the picture."""
    (x, y, wide, high), (px, py, pw, ph_), (W, H) = w._rect, w._place, w._size
    l, t = (max(0, at + EDGE - p) if at else 0 for at, p in ((x, px), (y, py)))
    r, b = (max(0, p + n - (at + m - EDGE)) if at + m < all_ else 0 for at, m, all_, p, n in ((x, wide, W, px, pw), (y, high, H, py, ph_)))
    # The window tells its sides as the file lies; its arrays stand upright.
    keep = np.zeros((ph_, pw), bool)
    keep[t:ph_ - b, l:pw - r] = True
    keep = np.rot90(keep, w.turn)
    i, j = np.flatnonzero(keep.any(1)), np.flatnonzero(keep.any(0))
    if len(i) < LEAST or len(j) < LEAST:
        raise ValueError(f'of this place {len(j)} x {len(i)} px lie {EDGE} px and more off where the window was cut, and {LEAST} a side are needed: '
                         'open it larger')
    return np.s_[i[0]:i[-1] + 1, j[0]:j[-1] + 1]


def cut(file, w):
    """The master's light at the window's place, upright."""
    x, y, wide, high = w._place
    p = ph.opened(file)
    if (p.shape[1], p.shape[0]) != tuple(w._size):
        raise ValueError(f'the master lies {p.shape[1]} x {p.shape[0]} px and the window is of a picture of {w._size[0]} x {w._size[1]}: they are not of one stack')
    return np.ascontiguousarray(np.rot90(np.asarray(p[y:y + high, x:x + wide], np.float32), w.turn))


def _sets(w, switches):
    """The sets for `arms`: all switches of the record, and each time without one. And the switches that no kept window shows."""
    from .arms import FINISHES, FOLDS
    takes, had = {*FOLDS, *FINISHES}, beyond(w.recipe)
    full = {k: None for k in had if k in takes and k not in switches} | {k: v for k, v in switches.items() if k in takes}
    unseen = sorted(k for k in {*switches, *had} if k not in takes and switches.get(k) != had.get(k))
    also = lambda k: {q: None for q in full if q == k or q.startswith(k + '_') or q in STANDS_ON.get(k, ())}
    sets = {'with all': full} | {f'without {k}': full | also(k) for k in switches if k in takes}
    if len(sets) == 1:                              # a render without a switch: a merge that it is not
        from .arms import HAZE
        sets['with the haze switch'] = full | {HAZE: 'relative-contrast'}
    return sets, unseen


@call
def lies_on(master, w, *, folds=None, measured=None, camera=None, filled_by=None):
    """Asks a whole render's light, at a kept place, whether it is the merge its record names.

    When: Two masters of one stack part a little everywhere. Is that only the restoration, or is a switch missing, is it moved, is it another merge?
    Changes: nothing of the render or the window. It keeps the folds that it makes as arms does, in w.store. It never asks.
    Group: Beside the calls
    Asked as: does the master lie on the fold, is this render the merge that I think, whole render against a kept window, is the switch really in the
        master, was the switch forgotten, is the render shifted, moved by a part of a pixel, other restoration or other merge, verify a master, prove a
        render, hold a master against a window, is the whole picture the same as my trial,
        the same as the small trial
    Arguments:
        master (a photograph, a master's file or its folder): the render. Its record must name its switches, unless you give folds=.
        w (a window): a kept place of the same stack. It must be so large that 240 px a side lie 320 px and more off where the window was cut.
        folds ({name: finished place}): folds that you have, as arms(w, {...}, finished=True) gives them. The first is what the render ought to be; each
            other is one that it must not be. Without it they are made: one with all switches of the record that a kept window can show, and one more without
            each; for a render without a switch, one with the haze switch.
        measured (a file): the whole picture's numbers for a window that has none of its own. See finish.
        camera (a name and an ISO): of a window that an older build filled, as in 'ILCE-7CR:100'. A window that tells its noise itself goes on without it.
        filled_by (a build's name): for a window that another build filled, for a look only: w.build. One that wants camera= wants this too.
    Example:
        from bench.small import laid
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=400, store=m.store)
        haze = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
        a = arms(w, {'with it': haze, 'without it': {}}, finished=True)
        file = laid(m.store / 'laid', w, a['without it'], haze)      # its record names the switch, and its light has it not
        q = lies_on(file, w, folds=a)
        print(q)
        q.kind
    Gives: .holds, True, False, or None where the place cannot say, and .kind, in words. .way, .controls, .blind_to and .at say why: print(q) shows their figures, and help(q) says what each means.
        'restored another way' is no fault: each whole render measures the lens on its own merge, and a window is finished with the numbers of the
        render that filled it. It is said only where each switch of the record that does something here is in the light, by its place on the way from the fold without it, and
        where one small filter carries a fifth or more of the difference. Where the render is one of the other folds, .instead names it.
        With folds= the record is not looked at: the answer is of the first fold that you gave.
        Each time two things are asked that must not hold: the render moved by 0.1 px, and the render against each fold that lacks a switch. Where one of them
        would pass, a render that passes is given None and not True.
    Costs: with folds= seconds. Without, one finished place for all switches and one for each: each is kept. Where BENCH_LOCKS is set each takes a turn.
    Cannot: speak for the rest of the picture: it is one place, so ask at two or three. See each wrong part that is small: squares on the green
        scarab that lacked one faint switch were seen in 12 of 12 at 300 px, in 8 at 120 and in 1 at 60. See a switch that acts before the merge, such as one of the placing: .unseen names it.
        Tell a restoration of Strehl's from what somebody did after it: a render that was sharpened by 10 % or blurred a little passed as restored another way at two
        places of three. See a tint of under 1 %: sound renders part by up to a third of that. Speak for black ground: two merges hardly differ there, and
        a square of another one passed. Promise its lines for your animal: they were set on one animal, the green scarab. Say which of two is better: judge does.
    Near: first_look, arms, finish
    """
    file, record = file_of(master), None
    if folds is None:
        from .arms import arms
        record = FirstLook(master, None)
        if record.switches is None:
            raise ValueError('nobody says under which switches it was made' + (', for it is a mix: ask its parts' if record.of else '') +
                             '. Give the folds yourself, folds=arms(w, {...}, finished=True)')
        sets, unseen = _sets(w, record.switches)
        if getattr(w, 'about', {}).get('noise'):
            camera = None                           # the program refuses it there
        with contextlib.redirect_stderr(_Once(sys.stderr)):
            folds = arms(w, sets, finished=True, measured=measured, camera=camera, filled_by=filled_by)
    else:
        unseen = []
        if len(folds) < 2:
            raise ValueError('folds= needs two and more: the first is what the render ought to be, and each other one that it must not be')
    at = _inside(w)
    light = {}
    for name, a in folds.items():
        v = np.asarray(getattr(a, 'light', a), np.float32)
        if v.shape != (*w.shape, 3):
            raise ValueError(f'the fold {name!r} is {v.shape}, and the place is {(*w.shape, 3)}')
        light[name] = np.ascontiguousarray(v[at])
    m = np.ascontiguousarray(cut(file, w)[at])
    if not np.isfinite(m).all():
        raise ValueError(f'{int((~np.isfinite(m)).any(2).sum())} px of the render hold a value that is no number at this place: first_look says how many it has in all')
    out = Lies(w, folds, record)
    (first, f), *others = light.items()
    out.kind, out.figures = kind(m, f)
    i, j = out.figures.pop('worst')
    out.at, out.unseen = tuple(int(v) for v in w.where(i + at[0].start, j + at[1].start)), unseen
    out.way = {name: way(m, v, f) for name, v in others}
    out.blind_to = [name.removeprefix('without ') for name, t in out.way.items() if t is None]
    told = [t for t in out.way.values() if t is not None]
    if (out.kind in (*GOOD, 'not explained') and any(abs(t - 1) > THERE or low < HALF for t, low in told)
            or out.kind in ('another merge in a part', 'brighter', 'darker', 'another colour') and any(t < HALF for t, _ in told)):
        out.kind = 'a switch is not in it'
    out.controls = {f'moved by {BY} px': kind(moved(m), f)[0]} | {f'against the fold {name}': kind(m, v)[0] for name, v in others if out.way[name] is not None}
    passed = any(k in GOOD for k in out.controls.values())
    if out.kind not in GOOD:                        # it may be one of the others outright
        out.instead = next((name for name, _ in others if out.controls.get(f'against the fold {name}') in GOOD), None)
        out.kind = 'a switch is not in it' if out.instead else out.kind
    elif passed or len(out.controls) < 2:
        out.kind = 'cannot say'
    out.holds = None if out.kind == 'cannot say' else out.kind in GOOD
    return out


"""mix: one master of two, by a mask, in strips, with a record of both.

It is the mixer that one lane wrote for the green scarab's glints and that two readers looked at
(`experiments/quality-fixes-2026-12-18/qf-scarabglints/mix-whole.py`, `gate.py`), for any two renders of one stack."""
import json
import numbers
import pathlib
import shutil

import cv2
import numpy as np

from . import closed, photograph as ph
from .detail import blur
from .first_look import FirstLook, ROWS, file_of, turn_of
from .help import call
from .lies_on import BY, SHIFT, moved, shift

REACH = 48                                          # px beside a strip that a rule of yours sees too, and no strip parts there
SIDE, STEP, LEAST, MOST, FAR = 128, 32, 8, 12, 32   # px of a place, and from one to the next that may be drawn; how many must read, how many are asked; px from the mask
FEW, TINY = 3, 2_000_000                            # places that do for a picture of fewer px than this
READS = (.07, .13)                                  # px: what the control must read
LIGHT = .02                                         # how far the light of the two may be apart where the mask is not, as a share
SEED = 20261227
READER = 'the mix: an independent reading of the finished picture beside both masters'


class Refused(ValueError):
    """A plain reason, and nothing was written."""


class Mixed:
    """A master mixed of two. `file`, where it lies; `folder`; `sha`; `mask`, how much of the second is in each px, 0 to 255, upright;
    `touched`, how many px hold any of it, and `covered`, how many are wholly it; `light`, how the second's light stands to the first's beside the mask; `shifts`,
    {(x, y): (px that the second lies off the first there, what the second reads more when it is moved by 0.1 px along x)}; `trial`, what spoke against it
    where you gave a reason to go on, [] where nothing did."""

    def __init__(self, **what):
        self.__dict__.update(what)

    def __repr__(self):
        n = self.mask.size
        far = max((r for r, _ in self.shifts.values()), default=None)
        out = [f'A mix of two masters, {self.sha[:12]}: {self.touched} px hold light of the second ({self.touched / n:.2%} of the picture), '
               f'{self.covered} are wholly it.',
               '  ' + (f'At {len(self.shifts)} places beside the mask the two lie {far:.3f} px apart at the most, and the light of the second is {self.light:.4f} of the first\'s, px by px.'
                       if self.shifts else 'Nobody could measure whether the two lie on each other.')]
        if self.trial:
            out.append('  A TRIAL, and its record says so: ' + '; '.join(self.trial) + '.')
        return '\n'.join(out)


def _strip(p, a, b, turn):
    return np.array(np.rot90(p[a:b], turn), np.float32, order='C')         # a copy of its own: the file is only read


def _at(a, b, turn, lying):
    """Where the strip of the file's rows a to b lies in the upright picture: x, y, width, height."""
    w, h = lying
    return [(0, a, w, b - a), (a, 0, b - a, w), (0, h - b, w, b - a), (h - b, 0, b - a, w)][turn % 4]


def _held(m, x, y, held):
    """The mask with places held back, each with a soft edge of 4 px."""
    for X, Y, r, share, _ in held:
        i, j = np.ogrid[y:y + m.shape[0], x:x + m.shape[1]]
        m = m * (share + (1 - share) * np.clip((np.hypot(j - X, i - Y) - r) / 4 + .5, 0, 1)).astype(np.float32)
    return m


def _weights(mask, size):
    """The mask as a function of a strip: (over, under, its place) -> how much of the second, 0 to 1."""
    if callable(mask):
        def of(over, under, place):
            m = np.asarray(mask(over, under), np.float32)
            if m.shape != over.shape[:2]:
                raise Refused(f'your rule gave {m.shape} for a strip of {over.shape[:2]}: it must give one number for each px')
            return m
        return of
    a = np.asarray(getattr(mask, 'mask', mask))
    if a.shape != tuple(size)[::-1]:
        raise Refused(f'the mask is {a.shape[1]} x {a.shape[0]} px, and the masters stand {size[0]} x {size[1]}: it must have each px of the upright picture')
    if a is mask and a.dtype == np.uint8 and a.max() == 1:
        raise Refused('the most in the mask is 1 of 255, and the mix would be almost the first master. One of yes and no is given as mask > 0')
    return lambda over, under, place: a[place[1]:place[1] + place[3], place[0]:place[0] + place[2]].astype(np.float32) / (255 if a.dtype == np.uint8 else 1)


def _places(root, touched):
    """Upright x, y of the squares that are asked: by lot, off the mask, of those with more drawing than half of all."""
    near = cv2.dilate(touched.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * FAR + 1,) * 2)) > 0
    all_ = []
    for y in range(0, root.shape[0] - SIDE + 1, STEP):
        for x in range(SIDE // 2, root.shape[1] - SIDE - SIDE // 2 + 1, STEP):      # the control needs light to both sides
            s = np.s_[y:y + SIDE, x:x + SIDE]
            if not near[s].any():
                v = root[s].astype(np.float32)
                if .005 < float(np.median(v)) ** 2 < .6:
                    all_.append((float((blur(v, .8) - blur(v, 3.2)).std()), x, y))
    half, out = np.median([a[0] for a in all_]) if all_ else 0, []
    some = [a[1:] for a in all_ if a[0] >= half]
    for i in np.random.default_rng(SEED).permutation(len(some)):
        x, y = some[i]
        if len(out) < MOST and all(max(abs(x - a), abs(y - b)) >= SIDE for a, b in out):
            out.append((x, y))
    return out


def _piece(p, x, y, wide, high, turn):
    """An upright rectangle of a master."""
    w, h = p.shape[1], p.shape[0]
    a, b, c, d = [(y, y + high, x, x + wide), (x, x + wide, w - y - high, w - y), (h - y - high, h - y, w - x - wide, w - x), (h - x - wide, h - x, y, y + high)][turn % 4]
    return np.ascontiguousarray(np.rot90(np.asarray(p[a:b, c:d], np.float32), turn))


def _lie(P, Q, root, touched, turn):
    """({place: (how far the two lie apart, what the control reads)}, the light of the second as a share of the first's). A place whose control does not
    read is dropped."""
    out, light = {}, []
    for x, y in _places(root, touched):
        u, o = (_piece(p, x - SIDE // 2, y, 2 * SIDE, SIDE, turn) for p in (P, Q))
        i = np.s_[:, SIDE // 2:-(SIDE // 2)]
        try:
            is_, by = shift(u[i], o[i]), shift(u[i], moved(o)[i])
        except ValueError:
            continue
        by = float(by[0] - is_[0])                  # what the control reads more than the master as it is
        if READS[0] <= by <= READS[1]:
            out[int(x), int(y)] = float(np.hypot(*is_)), by
            light.append(float(np.median(o[i][..., 1] / np.maximum(u[i][..., 1], 1e-3))))       # px by px: a haze taken away moves the middle of the light
    return out, float(np.median(light)) if light else 1.


def _speaks(a, b, shifts, light):
    """What speaks against mixing the two: sentences."""
    out, least = [], FEW if a.size[0] * a.size[1] < TINY else LEAST
    for name, what in (('shots', 'they are of two stacks'), ('placing', 'they were placed by two maps')):
        if getattr(a, name) and getattr(b, name) and getattr(a, name) != getattr(b, name):
            out.append(what)
    if len(shifts) < least:
        out.append(f'only {len(shifts)} places beside the mask tell whether the two lie on each other, and {least} are asked')
    far = max(((r, at) for at, (r, _) in shifts.items()), default=(0, None))
    if far[0] > SHIFT:
        out.append(f'at {far[1][0]}, {far[1][1]} the second lies {far[0]:.3f} px off the first, and {SHIFT} is the line')
    if abs(light - 1) > LIGHT:
        out.append(f'beside the mask the light of the second is {light:.3f} of the first\'s')
    return out


def _words(held, back):
    given = getattr(back, 'words', None)
    if back is not None and given is None:
        given = [f'{int(np.count_nonzero(back))} px, by an array: nobody said why']
    return ([f'{X},{Y}, {r} px, share {share}: {why}' for X, Y, r, share, why in held], list(given or []))


def _mixed(P, Q, new, weights, held, gone, turn, size):
    """Writes the mix into the copy `new`, strip by strip, and gives the mask in 8 bits and the root of the first master's green, both upright."""
    m, root = np.zeros(size[::-1], np.uint8), np.zeros(size[::-1], np.float16)
    for r in range(0, len(P), ROWS):
        lo, hi, end = max(0, r - REACH), min(len(P), r + ROWS + REACH), min(r + ROWS, len(P))
        u, o = _strip(P, lo, hi, turn), _strip(Q, lo, hi, turn)
        x, y, wide, high = _at(lo, hi, turn, (P.shape[1], P.shape[0]))
        q = weights(o, u, (x, y, wide, high))
        if not np.isfinite(q).all() or q.min() < 0 or q.max() > 1:
            raise Refused('the mask has values that are no number, or not between 0 and 1')
        q = _held(q, x, y, held)
        if gone is not None:
            q = np.where(gone[y:y + high, x:x + wide], 0, q).astype(np.float32)
        X, Y, W, H = _at(r, end, turn, (P.shape[1], P.shape[0]))
        i = np.s_[Y - y:Y - y + H, X - x:X - x + W]
        q, u, o = q[i], u[i], o[i]
        on = q > 0
        m[Y:Y + H, X:X + W], root[Y:Y + H, X:X + W] = np.ceil(q * 255), np.sqrt(np.maximum(u[..., 1], 0))
        u[on] += (o[on] - u[on]) * q[on][:, None]
        if on.any():
            rows, there = np.array(P[r:end]), np.rot90(on, -turn)
            rows[there] = np.rot90(u, -turn)[there]
            new.seek(P.offset + r * rows[0].nbytes)
            new.write(rows.tobytes())
    return m, root


def _record(file, a, b, m, held, back, trial, reason, unknown):
    """The note beside a mix, in the words that the engine writes beside a master."""
    quote, (by_hand, given) = json.dumps, _words(held, back)
    owed = list(dict.fromkeys([*a.owed, *b.owed, READER]))
    marks = sorted({*a.marks, *b.marks, 'MIXED', 'NOT CLEARED', *(['TRIAL'] if trial else [])})
    lines = ['# Two merges of one stack, mixed by a mask. Written by scripts/bench/mix.py', 'format = 0', f'picture = {quote(file.name)}',
             f'picture_sha256 = {quote(ph.fingerprint(file))}', *([f'files = {quote(a.shots)}'] if a.shots and a.shots == b.shots else []),
             f'of = {{ under = {quote(a.sha)}, over = {quote(b.sha)} }}', f'mask = {{ px_touched = {int((m > 0).sum())}, px_covered = {int((m == 255).sum())} }}',
             f'held_by_hand = {quote(by_hand)}', f'given_back = {quote(given)}', f'marks = {quote(marks)}',
             *([f'trial = {quote(reason + ": " + "; ".join(trial))}'] if trial else []), *([f'unknown = {quote(unknown)}'] if unknown else []), f'owed = {quote(owed)}']
    return '\n'.join(lines) + '\n'


@call
def mix(under, over, mask, out, *, held=(), back=None, trial=None):
    """Lays parts of one master over another by a mask, and writes a third with its record.

    When: One render has the skin right and another of the same stack the glints. I want each where it is better, in one master.
    Changes: writes a new folder: master.tiff, its record, the mask and the depth map of the first master. It never writes into a folder that holds
        anything, and what is refused leaves no file. One that is ended by force leaves a folder .part- in it. Delete the folder, and the mix is gone. It never asks.
    Group: Beside the calls
    Asked as: mix two renders, blend two masters, combine two merges, by a mask, take the glints from one and the skin from the other, best of both,
        lay one master over another, patch a master, composite of two merges, merge two masters, put a part of one render onto another,
        highlights of one render onto another
    Arguments:
        under (a photograph, a master's file or its folder): the master that stays where the mask is 0. Its depth map goes with the mix.
        over (the same): the master that is laid over it. Both must be of one stack and lie on each other.
        mask (a function, or an array): how much of the second goes in, 0 to 1. A function f(over, under) gets the light of a strip of
            both, upright, [i, j, red green blue], 1.0 the sensor's white, and gives one number for each px. It sees 48 px beyond what is written of
            the strip, so it may look that far about and no farther. A ramp over the light is steep beside a bright glint: for an edge that is soft over some px,
            soften the mask that you made. An array has each px of the upright picture: 0 to 1, or 0 to 255 in 8 bits.
        out (a new folder): where the mix is written.
        held (a list): places held back by hand: (x, y, how many px about it, the share that stays, 0 to 1, why). Each has a soft edge of 4 px.
        back (what pieces(...).back gave): whole pieces of the mask that go back to the first master, with the reasons. An array of the picture, True where
            nothing of the second stays, is taken too, and the record says then that nobody said why.
        trial (a reason): goes on though something speaks against it, and marks the mix TRIAL with what that was. Without it such a mix is refused.
    Example:
        import numpy, tempfile
        S = stack('made')                                # a small shell that a program drew, and two renders of it
        off, on = S.renders[0], S.master
        glints = lambda over, under: numpy.clip((over.max(2) - .5) * 4, 0, 1)
        k = mix(off, on, glints, tempfile.mkdtemp() + '/mix')
        print(k)
        stack(k.file)
    Gives: .file, which stack opens, .mask for pieces, .touched, .covered, .shifts and .trial. help(k) says what each is.
        First both are read as first_look does, and both must be sound: what is not is refused, whatever trial= says. Then, at 8 to 12 places by lot beside the mask, 3 to 12 in a picture of under 2 million px, the two must lie within 0.03 px of each other, and the middle of their light
        within 2 %. Each is a square of 128 px and has a control: the second moved by 0.1 px along x must read .07 to .13 more there. A place where it does not is dropped.
        The record names both masters by their hashes, what was held back and given back, and why. It is marked MIXED and NOT CLEARED, and it owes what
        both owed, and an independent reading.
        Where the mask is 0 each px keeps the value of the first master, bit for bit.
    Costs: reads both files, in strips, and writes one as large.
    Cannot: say that the mix is better: pieces shows every part of the mask, and judge has it read blind beside the shots. Make the edge of the mask good: seam measures it.
        Mix merges of two stacks, or of two lights, as if they were one: it refuses. With trial= it goes on, and what comes out is marked TRIAL.
    Near: pieces, first_look, lies_on, seam, judge
    """
    files = [file_of(v) for v in (under, over)]
    if files[0].samefile(files[1]):
        raise Refused('the two are one file')
    if trial is not None and not str(trial).strip():
        raise Refused('trial= is a reason in words, for the record')
    looks = [FirstLook(v, None) for v in (under, over)]
    for what, look in zip(('first', 'second'), looks):
        if not look.sound:
            raise Refused(f'the {what} master is not sound: {"; ".join(look.wrong)}')
    a, b = looks
    turn = turn_of(under)
    if a.size != b.size or turn != turn_of(over):
        raise Refused(f'the first stands {a.size[0]} x {a.size[1]} px and the second {b.size[0]} x {b.size[1]}, or one lies on another side')
    held = [tuple(h) for h in held]
    for h in held:
        if len(h) != 5 or not str(h[4]).strip():
            raise Refused(f'{h} is no place held back: give x, y, px about it, the share that stays, and why')
        if not all(isinstance(v, numbers.Real) for v in h[:4]) or not 0 <= h[3] <= 1:       # no number is not between them either
            raise Refused(f'{h}: the share that stays goes from 0 to 1, as .3 for 30 %')
        if not np.isfinite(h[:3]).all() or h[2] < 0:
            raise Refused(f'{h}: x, y and the px about it are numbers, and no px about it is under 0')
    folder = closed.folder(pathlib.Path(out))
    if folder.exists() and any(folder.iterdir()):
        raise FileExistsError('that folder holds something already: take a new name')
    gone = None if back is None else np.asarray(back)
    if gone is not None and gone.shape != a.size[::-1]:
        raise Refused(f'back= is {gone.shape[1]} x {gone.shape[0]} px: it is of another picture')
    P, Q = (ph.opened(f) for f in files)
    if not isinstance(P, np.memmap):
        raise Refused('the first master is packed or in pieces, and a mix keeps its px where they lie: Strehl writes none like it')
    weights = _weights(mask, a.size)
    was = folder.exists()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with closed.new(folder / 'master.tiff') as file:
            shutil.copyfile(files[0], file)
            with open(file, 'r+b') as new:          # no map of it: what still held one could not be taken away again
                m, root = _mixed(P, Q, new, weights, held, gone, turn, a.size)
            if not m.any():
                raise Refused('the mask is 0 everywhere: the mix would be the first master')
            shifts, light = _lie(P, Q, root, m > 0, turn)
            against = _speaks(a, b, shifts, light)
            if against and trial is None:
                raise Refused(f'{"; ".join(against)}. Nothing was written. trial= takes a reason, goes on and marks it')
            unknown = [f'{what}: nobody says it of both' for name, what in (('shots', 'the shots'), ('placing', 'the placement map')) if not (getattr(a, name) and getattr(b, name))]
            file.with_name('master.tiff.made.toml').write_text(_record(file, a, b, m, held, back, against, str(trial), unknown), 'utf-8')
            np.save(file.with_name('mask.npy'), m)
            for name in ('result.depth.tif', 'picture.depth.tif'):
                if files[0].with_name(name).is_file():
                    shutil.copyfile(files[0].with_name(name), file.with_name('result.depth.tif'))
                    break
    except BaseException:
        if not was and not any(folder.iterdir()):
            folder.rmdir()
        raise
    file = folder / 'master.tiff'
    if ph.Stack(*ph._named(str(file))).turn != turn:
        ph.Stack(*ph._named(str(file))).turn = turn             # it stands as the first does
    return Mixed(file=file, folder=folder, sha=ph.fingerprint(file), mask=m, touched=int((m > 0).sum()), covered=int((m == 255).sum()), light=light, shifts=shifts,
                 trial=against)

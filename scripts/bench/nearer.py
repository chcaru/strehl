"""nearer: at each mended place, is the new picture nearer to the shot that is sharp there than the old one was?"""
import json
import pathlib

import cv2
import numpy as np

from . import closed, near, points
from .drawing import _blur, _finest
from .fallen import _Picture
from .help import call

RING = 2, 17                    # pixels round a part whose colours lead the shot to the picture's: there the two pictures are one
MOVED, STILL = 2., .25          # steps of 255, and steps of the root of a merge's light: a pixel that moved by more is asked
GLINT, BRIGHT = .7, 215         # of the sensor's white, and steps of a finished picture: over that is glint, which the finish draws from other exposures
WHITE = 14848.                  # sensor steps
FEW, ROUND = 20, 120            # pixels: fewer in a part, or in the ring round it, and nothing can be said
AWAY, SOFT = 12, 2.             # the controls: a plane so many away, and the old picture blurred by so many pixels
LEAD = .9                       # nearer, or farther, is by a tenth of the distance


class Nearer:
    """One answer a place. `places`: a dict each, with 'x', 'y', 'plane' (the sharp shot, which it chose itself), 'answer' (nearer, farther, alike, or cannot tell),
    'q' (the new picture's distance from the shot over the old one's: under 1 is nearer), 'far' and 'blurred' (the same for the two controls), 'px' (how many were asked)
    and 'why' where it cannot tell. `count`: {answer: how many}. `controls`: how often each control passes for nearer, which shall be never. `save('file.json')` writes them."""

    def __init__(self, places):
        self.places = places
        self.count = {a: sum(p['answer'] == a for p in places) for a in ('nearer', 'alike', 'farther', 'cannot tell')}
        told = [p for p in places if 'q' in p]
        self.controls = {k: (sum(p[k] < LEAD for p in told), len(told)) for k in ('far', 'blurred')}

    def save(self, file):
        closed.refuse(file)
        with closed.new(file) as part:
            part.write_text(json.dumps({'places': self.places, 'count': self.count, 'controls': self.controls}, indent=1), 'utf-8')
        return pathlib.Path(file)

    def __iter__(self):
        return iter(self.places)

    def __len__(self):
        return len(self.places)

    def __repr__(self):
        c, n = self.count, len(self.places)
        out = [f'Of {n} place{"s" * (n != 1)} the new picture is nearer its sharp shot at {c["nearer"]}, alike at {c["alike"]}, farther at {c["farther"]}, and at {c["cannot tell"]} nothing can be told.']
        far, soft = self.controls['far'], self.controls['blurred']
        if far[1]:
            out.append(f'The controls would pass for nearer: a plane {AWAY} away at {far[0]} of {far[1]}, the old picture blurred by {SOFT:g} px at {soft[0]} of {soft[1]}.' + (
                '' if max(far[0], soft[0]) <= .1 * far[1] else ' THAT IS TOO OFTEN: this measure is blind here, and its answer counts for nothing.'))
        some = sorted((p for p in self.places if p['answer'] == 'farther'), key=lambda p: -p['q'])
        out += [f'  farther: {p["x"]}, {p["y"]}  q {p["q"]:.2f}, plane {p["plane"]}' for p in some[:12]]
        out += [f'  cannot tell: {p["x"]}, {p["y"]}: {p["why"]}' for p in self.places if p['answer'] == 'cannot tell'][:8]
        out.append('It asks whether a place is like the shot that is sharp there, all of it at once: a speck of another depth that the mend dimmed does not show. fallen asks that.')
        return '\n'.join(out)


def _drawn(shot, picture, ring):
    """The root of a shot's light led to the picture's steps: three colours, their squares and a constant, fitted at the ring, where what fits badly weighs little."""
    g = _blur(shot, .4).reshape(-1, 3) / 100
    x, at = np.hstack([g, g ** 2, np.ones((len(g), 1), np.float32)]), ring.ravel()
    y, weight = picture.reshape(-1, 3), np.ones(int(ring.sum()), np.float32)
    for _ in range(12):
        u = x[at] * weight[:, None]
        m = np.linalg.solve(u.T @ x[at] + 1e-2 * np.eye(x.shape[1]), u.T @ y[at])
        off = np.abs(x[at] @ m - y[at]).max(1)
        weight = 1 / np.maximum(off / (np.median(off) + .5), 1) ** 2
    return lambda v: np.clip(np.hstack([(q := _blur(v, .4).reshape(-1, 3) / 100), q ** 2, np.ones((len(q), 1), np.float32)]) @ m, 0, 255).reshape(picture.shape)


def _ask(old, new, part, others, shot, far, light):
    dark = points.most((shot.max(2) > GLINT * WHITE).astype(np.uint8), 5) == 0
    if not light:
        dark &= np.maximum(old, new).max(2) < BRIGHT
    on = part & dark & (np.abs(old - new).max(2) > (STILL if light else MOVED))
    away = cv2.distanceTransform((~part).astype(np.uint8), cv2.DIST_L2, 5)
    ring = (away > RING[0]) & (away < RING[1]) & ~others & dark
    if on.sum() < FEW:
        return f'only {int(on.sum())} px off the glints moved'
    if light:                                                                   # a merge is in the shot's own light, and nothing has to be led
        led = lambda v: v
    elif ring.sum() < ROUND:
        return f'only {int(ring.sum())} px round it are still and off the glints, and the colours of the shot cannot be led to the picture'
    else:
        led = _drawn(points.root(shot), old, ring)
    truth, soft = led(points.root(shot)), np.stack([_blur(old[..., c], SOFT) for c in range(3)], 2)
    miss = lambda v: float(np.sqrt(((v - truth)[on] ** 2).mean()))
    was = max(miss(old), 1e-6)
    return int(on.sum()), *(round(miss(v) / was, 3) for v in (new, led(points.root(far)), soft))


def _parts(inside, w):
    """[(x, y, r)] and the mask of what was laid in, or None."""
    if hasattr(inside, 'near') and getattr(inside, 'near', None):
        return [(n.x, n.y, n.r) for n in inside.near], getattr(inside, 'laid', None)
    if hasattr(inside, 'inside'):
        return [q[:3] for q in inside.inside], None
    some = [inside] if np.isscalar(inside[0]) else list(inside)
    for q in some:
        if not isinstance(q, near.Near) and len(q) != 3:
            raise ValueError(f'a place is (x, y, r), and {tuple(q)} names a plane too. nearer finds the sharp plane itself among all: one that the mend was made '
                             'from would be held against itself, and would always win')
    return [tuple(q[:3]) for q in some], None


@call
def nearer(old, new, inside, shots, *, corner=None):
    """Tells for each mended place whether it came nearer to its sharp shot.

    When: I mended two hundred places. Which of them are truer to what the camera saw now, and did one get worse?
    Changes: nothing. Only `.save('file.json')` writes a file, and refuses a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: is every mended place truer than before, did the mends help, how many of my mends are better, hold each mend against its own sharp frame,
        which mended places got worse
    Arguments:
        old (a picture): before the mends: what through gave, a finished file, an array of 8 or 16 bits [y, x, red green blue], or a merge over the window's place.
        new (a picture): with them, of the same kind, size and place.
        inside (places): what fold(w, inside=...) gave, which knows its places and its mask; or (x, y, r), a list of those, or what lost(w, at='grid') gave. No plane: it finds
            the sharp one itself, the finest detail of all planes in the part, and refuses one that is named, for the mend was made of it.
        shots (a window, or a list of them): kept windows that hold the places. A place that none holds is told so.
        corner (x, y): of files and arrays: the address of their first pixel in the full-size upright photograph, where that is not 0, 0.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=128, store=m.store)
        a = fold(w, inside=(*m.places['mirror'], 40))
        found = nearer(w.whole, a, a, shots=w)
        print(found)
        a.light
    Gives: an answer that prints itself. `.places` has a dict for each: 'answer' is nearer, farther, alike or cannot tell; 'q' the new picture's distance from the shot over the
        old one's; 'far' and 'blurred' the same for two controls, a plane 12 away and the old picture blurred by 2 px: where one comes half as near as the new picture, nothing is told; 'plane', 'px' and 'why'. `.count` and
        `.controls` count them. Nearer is q under 0.9, farther over 1.1.
        Only px that moved are asked, and none on a glint or 2 px about it: a finish draws those from other exposures, and with them in it the blurred control passed at 81
        of 197 places. The shot is led to the finished picture's colours by a map that is fitted round the place, where the two pictures are the same.
    Costs: every plane of each window is read twice. No card.
    Cannot: see a small thing that a mend dimmed inside a place that is better as a whole: fallen(old, new, shots=w) does. Judge a glint. Say that a place is good: it
        says that it is nearer one shot, and of two depths in one part it takes the one with more fine detail. Where the controls pass, it says that it is blind.
        A reader's eye it does not replace: judge.
    Near: fallen, judge, lost, fold, through
    """
    windows = list(shots) if isinstance(shots, (list, tuple)) else [shots]
    a, b = _Picture(old, windows[0], corner), _Picture(new, windows[0], corner)
    if a.light != b.light:
        raise ValueError('one is a finished picture and the other the light of a merge: give two of one kind')
    if a.a.shape[:2] != b.a.shape[:2] or tuple(a.corner) != tuple(b.corner):
        raise ValueError(f'the two are not of one size and place: {a.a.shape[1]} x {a.a.shape[0]} px from {tuple(a.corner)} on, and {b.a.shape[1]} x {b.a.shape[0]} from {tuple(b.corner)}')
    some, laid = _parts(inside, windows[0])
    out, left = [None] * len(some), list(range(len(some)))
    for w in windows:
        (x0, y0), (h, wide) = w.where(0, 0), w.shape
        X, Y = a.corner
        mine = [q for q in left if x0 + some[q][2] <= some[q][0] <= x0 + wide - some[q][2] and y0 + some[q][2] <= some[q][1] <= y0 + h - some[q][2]]
        left = [q for q in left if q not in mine]
        box, part = {}, {}
        for q in mine:
            x, y, r = some[q]
            e = r + near.ROOM + RING[1] + 1
            top, first = max(int(y - e), y0, Y), max(int(x - e), x0, X)
            low_, last = min(int(y + e) + 1, y0 + h, Y + a.a.shape[0]), min(int(x + e) + 1, x0 + wide, X + a.a.shape[1])
            box[q] = top, first, low_, last
            i, j = np.mgrid[top:low_, first:last]
            part[q] = np.hypot(i - y, j - x) <= r if laid is None else (np.hypot(i - y, j - x) <= r + near.ROOM) & (laid[top - y0:low_ - y0, first - x0:last - x0] > .5)
        inw = lambda q: np.s_[box[q][0] - y0:box[q][2] - y0, box[q][1] - x0:box[q][3] - x0]
        ina = lambda q: np.s_[box[q][0] - Y:box[q][2] - Y, box[q][1] - X:box[q][3] - X]
        n = len(w.numbers)
        fine = np.zeros((len(mine), n))
        for k in range(n if mine else 0):
            green = points.root(w.planes[k][..., 1])
            for q, at in enumerate(mine):
                fine[q, k] = float((_finest(green[inw(at)])[part[at]] ** 2).sum())
        best = {at: int(np.argmax([np.median(fine[q, max(k - 1, 0):k + 2]) for k in range(n)])) for q, at in enumerate(mine)}
        off = {at: k + AWAY if k + AWAY + 1 < n else max(k - AWAY, 0) for at, k in best.items()}
        want, held = {}, {}
        for at in mine:
            for which, k in (('near', best[at]), ('far', off[at])):
                for d in range(max(k - 1, 0), min(k + 2, n)):
                    want.setdefault(d, []).append((at, which))
        for k, asks in sorted(want.items()):
            v = w.planes[k]
            for key in asks:
                s, m = held.get(key, (0, 0))
                held[key] = s + np.asarray(v[inw(key[0])], np.float32), m + 1
        every = {at: np.zeros_like(part[at]) for at in mine}
        for at in mine:                                                         # the ring of one place keeps out of all others
            top, first, low_, last = box[at]
            i, j = np.mgrid[top:low_, first:last]
            for x, y, r in some:
                if abs(x - some[at][0]) < 3 * near.WIDE and (x, y, r) != some[at]:
                    every[at] |= np.hypot(i - y, j - x) <= r + 2
        for at in mine:
            x, y, _ = some[at]
            shot, far = (held[at, v][0] / held[at, v][1] for v in ('near', 'far'))
            told = _ask(a.cut(ina(at)), b.cut(ina(at)), part[at], every[at], shot, far, a.light)
            one = {'x': round(float(x)), 'y': round(float(y)), 'plane': int(w.numbers[best[at]])}
            if isinstance(told, str):
                out[at] = one | {'answer': 'cannot tell', 'why': told}
                continue
            px, q, f, s = told
            half = 1 - (1 - q) / 2                                              # where a control comes half as far as the new picture, the measure tells nothing
            blind = '' if q >= LEAD else f'a plane {AWAY} away comes at least half as near' if f < min(half, LEAD) else 'the old picture, blurred, comes at least half as near' if s < min(half, LEAD) else ''
            out[at] = one | {'answer': 'cannot tell' if blind else 'nearer' if q < LEAD else 'farther' if q > 2 - LEAD else 'alike', 'q': q, 'far': f, 'blurred': s, 'px': px} | ({'why': blind} if blind else {})
    for at in left:
        x, y, _ = some[at]
        out[at] = {'x': round(float(x)), 'y': round(float(y)), 'plane': None, 'answer': 'cannot tell', 'why': 'no window that was given holds it whole'}
    return Nearer(out)

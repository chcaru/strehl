"""nearer: at each mended place, is the new picture nearer to the shot that is sharp there than the old one was?"""
import json
import pathlib

import cv2
import numpy as np

from . import _same_place, closed, near, points
from .drawing import _blur
from .fallen import _Picture
from .help import call
from .sharpest import choose

MOVED, STILL = 2., .25          # steps of 255, and steps of the root of a merge's light: a pixel that moved by more is asked
GLINT, BRIGHT = .7, 215         # of the sensor's white, and steps of a finished picture: over that is glint, which the finish draws from other exposures
WHITE = 14848.                  # sensor steps
FEW = 20                        # pixels: fewer in a part, and nothing can be said
AWAY, SOFT = 12, 2.             # the controls: a plane so many away, and the old picture blurred by so many pixels
LEAD = .9                       # nearer, or farther, is by a tenth of the distance
HELD = .9                       # of the px of a place: where the finish held so many, nobody can say how the mend came out
PASS, SOME = .1, 3              # a control that passes at more than this share of the places, and at more than so many, makes the whole answer blind


class Nearer:
    """One answer a place. `places`: a dict each, with 'x', 'y', 'plane' (the sharp shot, which it chose itself), 'answer' (nearer, farther, alike, or cannot tell),
    'q' (the new picture's distance from the shot over the old one's: under 1 is nearer), 'far' and 'blurred' (the same for the two controls), 'px' (how many were asked)
    and 'why' where it cannot tell. `count`: {answer: how many}. `controls`: how often each control passes for nearer, which shall be never; `blind`: those that pass too often, and
    then every answer is cannot tell. `save('file.json')` writes them."""

    def __init__(self, places):
        told = [p for p in places if 'q' in p]
        self.controls = {k: (sum(p[k] < LEAD for p in told if p.get(k) is not None), sum(p.get(k) is not None for p in told)) for k in ('far', 'blurred')}
        self.blind = [k for k, (n, of) in self.controls.items() if n >= SOME and n > PASS * of]
        if self.blind:                                                          # a script reads the answers and not the print: so the answers say it
            places = [p | {'answer': 'cannot tell', 'why': 'the controls pass too often: this measure is blind here'} if 'q' in p else p for p in places]
        self.places = places
        self.count = {a: sum(p['answer'] == a for p in places) for a in ('nearer', 'alike', 'farther', 'cannot tell')}

    def save(self, file):
        """Write the places, the counts and the controls as JSON under a new name."""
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
        words = {'far': f'a plane {AWAY} away', 'blurred': f'the old picture blurred by {SOFT:g} px'}
        some = [f'{words[k]} at {n} of {of}' for k, (n, of) in self.controls.items() if of]
        if some:
            out.append('The controls would pass for nearer: ' + ', '.join(some) + '.' + (' THAT IS TOO OFTEN: this measure is blind here, and says nothing of any place.' if self.blind else ''))
        some = sorted((p for p in self.places if p['answer'] == 'farther'), key=lambda p: -p['q'])
        out += [f'  farther: {p["x"]}, {p["y"]}  q {p["q"]:.2f}, plane {p["plane"]}' for p in some[:12]]
        out += [f'  cannot tell: {p["x"]}, {p["y"]}: {p["why"]}' for p in self.places if p['answer'] == 'cannot tell'][:8]
        out.append('It asks whether a place is like the shot that is sharp there, all of it at once: a speck of another depth that the mend dimmed does not show. fallen asks that.')
        return '\n'.join(out)


def _ask(old, new, part, shot, far, sharp):
    """How far the new picture is from the shot, over how far the old one was: (px asked, that, the same of the plane far away or None, the same of the old picture blurred).
    `shot`, `far`: bare light. `sharp`: the finished shot, where the two are finished pictures, or None where they are merges in the shot's own light."""
    dark = points.most((shot.max(2) > GLINT * WHITE).astype(np.uint8), 5) == 0
    if sharp is not None:
        dark &= np.maximum(old, new).max(2) < BRIGHT
    on = part & dark & (np.abs(old - new).max(2) > (STILL if sharp is None else MOVED))
    if on.sum() < FEW:
        return f'only {int(on.sum())} px off the glints moved'
    truth, soft = points.root(shot) if sharp is None else sharp, np.stack([_blur(old[..., c], SOFT) for c in range(3)], 2)
    miss = lambda v: float(np.sqrt(((v - truth)[on] ** 2).mean()))
    was = max(miss(old), 1e-6)
    return int(on.sum()), round(miss(new) / was, 3), round(miss(points.root(far)) / was, 3) if sharp is None else None, round(miss(soft) / was, 3)


def _parts(inside, w):
    """[(x, y, r)] and the mask of what was laid in, or None."""
    if hasattr(inside, 'near') and getattr(inside, 'near', None):
        return [(n.x, n.y, n.r) for n in inside.near], getattr(inside, 'laid', None)
    if hasattr(inside, 'laid') and hasattr(inside, 'places'):                   # what sharpest(w, at=[...]) gave
        return [tuple(p[:3]) for p in inside.places], inside.laid
    if hasattr(inside, 'inside'):
        return [q[:3] for q in inside.inside], None
    some = [inside] if np.isscalar(inside[0]) else list(inside)
    laid = getattr(inside, 'laid', None)                                        # .near of a fold knows its mask
    for q in some:
        if not isinstance(q, near.Near) and len(q) != 3:
            raise ValueError(f'a place is (x, y, r), and {tuple(q)} names a plane too. nearer finds the sharp plane itself among all: one that the mend was made '
                             'from would be held against itself, and would always win')
    return [tuple(q[:3]) for q in some], laid


@call
def nearer(old, new, inside, shots, *, sharp=None, corner=None):
    """Tells for each mended place whether it came nearer to its sharp shot.

    When: I mended two hundred places. Which of them are truer to the shots now, and did one get worse?
    Changes: nothing. Only `.save('file.json')` writes a file, and refuses a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: is every mended place truer than before, did the mends help, how many of my mends are better, hold each mend against its own sharp frame,
        which mended places got worse
    Arguments:
        old (a merge): the light before the mends, over the window's place: w.whole, what fold gave, or a.before. Or, with sharp=, a finished picture: what through gave, a finished
            file, an array of 8 or 16 bits [y, x, red green blue].
        new (a merge): with them, of the same kind, size and place.
        inside (places): what fold(w, inside=...) gave, which knows its places and its mask; or (x, y, r), a list of those, or what lost(w, at='grid') gave. No plane: it finds
            the sharp one itself, as sharpest(w, at=...) does, the finest detail of all planes in the part, and refuses one that is named, for the mend was made of it.
        shots (a window, or a list of them): kept windows that hold the places. A place that none holds is told so.
        sharp (a finished picture): only for two finished pictures, and they are refused without it: the sharp shots of the places, through the same finish. s = sharpest(w, at=a,
            into=before), then t.lay((w, finish(w, light=s), s), freed=True): freed, for else the finish holds its own px in the shot too. That asks the graphics card once.
        corner (x, y): of files and arrays: the address of their first pixel in the full-size upright photograph, where that is not 0, 0.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=128, store=m.store)
        a = fold(w, inside=(*m.places['mirror'], 40))
        found = nearer(a.before, a, a, shots=w)
        print(found)
        a.light
    Gives: an answer that prints itself. `.places` has a dict for each: 'answer' is nearer, farther, alike or cannot tell; 'q' the new picture's distance from the shot over the
        old one's; 'far' and 'blurred' the same for two controls, a plane 12 away, of merges only, and the old picture blurred by 2 px: where one comes half as near as the new picture, nothing is told; 'plane', 'px' and 'why'. `.count` and
        `.controls` count them. Nearer is q under 0.9, farther over 1.1.
        Where a control passes at three places or more, and at over a tenth of them, the answer is `.blind`, and every place says cannot tell. Under three it is not: read how often each passed. Only px that moved are asked, and none on a glint or 2 px about it.
        Two merges are in the light of the shots. A finish is no map of colours that a shot could be led by: the first form of this call did that, and when the new picture was the finished shot
        itself, it said nearer at 12 of 116 places of a black beetle and farther at 39. In the two merges it says nearer at all 116.
    Costs: every plane of each window is read twice. No card.
    Cannot: see a small thing that a mend dimmed inside a place that is better as a whole: fallen(old, new, shots=w) does. Judge a glint. Say what a finish did to a place, where it was given merges. Say that a place is good: it
        says that it is nearer one shot, and of two depths in one part it takes the one with more fine detail. Where a control passes at three places or more and over a tenth, it says that it is blind.
        Of finished pictures, with a sharp= that was laid without freed=True: where the finish held its own px the shot has them too, and this call sees no fault there. Where the finish held nine tenths of a place or more, in the new
        picture or in the shot, the answer is cannot tell and the why says how many px. That is known of what t.lay(...) gave, and not of a file; its print names those places too.
        A reader's eye it does not replace: judge. Know where a plain array is from: what fold gave is refused over another place, and an array of another place of the same size is not.
    Near: fallen, judge, lost, fold, through
    """
    windows = list(shots) if isinstance(shots, (list, tuple)) else [shots]
    a, b = _Picture(old, windows[0], corner), _Picture(new, windows[0], corner)
    if a.light != b.light:
        raise ValueError('one is a finished picture and the other the light of a merge: give two of one kind')
    if a.light and sharp is not None:
        raise ValueError('sharp= is the finished shot, for two finished pictures; two merges are held against the bare shots by themselves')
    if not a.light and sharp is None:
        raise ValueError('a bare shot cannot be held against finished pictures, for a finish is no map of colours. Give the two merges, nearer(a.before, a, a, shots=w); or the shots through the '
                         'same finish, sharp=t.lay((w, finish(w, light=s), s), freed=True) with s = sharpest(w, at=a, into=a.before)')
    c = None if sharp is None else _Picture(sharp, windows[0], corner)
    if c is not None and (c.light or c.a.shape[:2] != a.a.shape[:2] or tuple(c.corner) != tuple(a.corner)):
        raise ValueError('sharp= is a finished picture of the same size and place as the two')
    if a.a.shape[:2] != b.a.shape[:2] or tuple(a.corner) != tuple(b.corner):
        raise ValueError(f'the two are not of one size and place: {a.a.shape[1]} x {a.a.shape[0]} px from {tuple(a.corner)} on, and {b.a.shape[1]} x {b.a.shape[0]} from {tuple(b.corner)}')
    if len(windows) == 1:
        _same_place(windows[0], inside)
    some, laid = _parts(inside, windows[0])
    if laid is not None and (len(windows) > 1 or laid.shape != windows[0].shape):
        raise ValueError('the mask of a mend lies over the place of one window: give the window that it was made in, shots=w, and ask each window by itself; or give the places as (x, y, r)')
    out, left = [None] * len(some), list(range(len(some)))
    for w in windows:
        (x0, y0), (h, wide) = w.where(0, 0), w.shape
        X, Y = a.corner
        mine = [q for q in left if x0 + some[q][2] <= some[q][0] <= x0 + wide - some[q][2] and y0 + some[q][2] <= some[q][1] <= y0 + h - some[q][2]]
        left = [q for q in left if q not in mine]
        box, part = {}, {}
        for q in mine:
            x, y, r = some[q]
            e = r + near.ROOM + 3
            top, first = max(int(y - e), y0, Y), max(int(x - e), x0, X)
            low_, last = min(int(y + e) + 1, y0 + h, Y + a.a.shape[0]), min(int(x + e) + 1, x0 + wide, X + a.a.shape[1])
            box[q] = top, first, low_, last
            i, j = np.mgrid[top:low_, first:last]
            part[q] = np.hypot(i - y, j - x) <= r if laid is None else (np.hypot(i - y, j - x) <= r + near.ROOM) & (laid[top - y0:low_ - y0, first - x0:last - x0] > .5)
        inw = lambda q: np.s_[box[q][0] - y0:box[q][2] - y0, box[q][1] - x0:box[q][3] - x0]
        ina = lambda q: np.s_[box[q][0] - Y:box[q][2] - Y, box[q][1] - X:box[q][3] - X]
        n = len(w.numbers)
        best = {at: k for at, (k, _) in zip(mine, choose(w, [(inw(at), part[at]) for at in mine]))}       # as sharpest(w, at=...) chooses it, and never from the mend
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
        for at in mine:
            x, y, _ = some[at]
            shot, far = (held[at, v][0] / held[at, v][1] for v in ('near', 'far'))
            there = np.s_[box[at][0]:box[at][2], box[at][1]:box[at][3]]
            kept = max((int((p.held_in(there) & part[at]).sum()) for p in (new, sharp) if hasattr(p, 'held_in')), default=0)       # the mend is not there, or not in its shot
            told = f'the finish held {kept} of its {int(part[at].sum())} px' if kept and kept >= HELD * part[at].sum() else _ask(a.cut(ina(at)), b.cut(ina(at)), part[at], shot, far, None if c is None else c.cut(ina(at)))
            one = {'x': round(float(x)), 'y': round(float(y)), 'plane': int(w.numbers[best[at]])}
            if isinstance(told, str):
                out[at] = one | {'answer': 'cannot tell', 'why': told}
                continue
            px, q, f, s = told
            half = 1 - (1 - q) / 2                                              # where a control comes half as far as the new picture, the measure tells nothing
            blind = '' if q >= LEAD else f'a plane {AWAY} away comes at least half as near' if f is not None and f < min(half, LEAD) else 'the old picture, blurred, comes at least half as near' if s < min(half, LEAD) else ''
            out[at] = one | {'answer': 'cannot tell' if blind else 'nearer' if q < LEAD else 'farther' if q > 2 - LEAD else 'alike', 'q': q, 'far': f, 'blurred': s, 'px': px} | ({'why': blind} if blind else {})
    for at in left:
        x, y, _ = some[at]
        out[at] = {'x': round(float(x)), 'y': round(float(y)), 'plane': None, 'answer': 'cannot tell', 'why': 'no window that was given holds it whole'}
    return Nearer(out)

"""peek: what a few shots through the depth say before the long capture. It asks, and decides nothing.

Every number below was set on a few animals and is frozen: experiments/agent-toolbox-build/m1/README.md says which, and
how it did on others. Lengths are shares of the picture's longer side, so they hold for any sensor.
"""
import os
import pathlib

import numpy as np

from .pins import Later
from . import photograph as ph
from . import shots as few
from .help import call

nd = Later('scipy.ndimage')

BOX = np.ones((3, 3), bool)
TOUCHES = 0.007                 # a side cuts what comes nearer to it than this
FAINT = 0.5                     # stops of light between a part's rim and the ground beside it
LONG = 0.028                    # a faint rim shorter than this is not told
FADES = 6                       # what goes on beyond the outline, averaged, stands so many spreads over the ground
SPOT = 1.7e-4                   # and covers this share of the longer side squared
SAME = 0.90                     # two halves of a body are alike when they share this much of their area
THIN = 0.42                     # what is thinner than this share of the body's half width is a part, not body
STANDS = 0.35                   # a part stands out from the body by this share of its half width
STUMP = 0.08                    # what the frame cuts off is a part from this length on
BESIDE = 0.55                   # partners leave the body at the same height, within this share of its half width
CLOSED = 0.002                  # ground closed in by legs is no hole in the skin from this share of the longer side squared
ALIKE = 0.3                     # and when it is no more than this many stops lighter than the open ground
LONGER = 1.25                   # a body so much longer than wide has its middle line along it, not across,
STILL = 0.84                    # and there its halves need share only this much, for a leg may lie against one of them
AROUND = 0.8                    # a partner that touches something is looked for within this share of the body's half width
THERE = 0.3                     # and is there when skin in one piece stands there, of this share of the part's area at least
ENOUGH = 1.4e-3                 # and of this share of the longer side squared: less is what the two halves of a body differ by
SHORT = 0.56                    # a part shorter than this share of its partner is told as broken off or hidden
RUNS_OUT = 0.38                 # a part fades away when its last stretch keeps less than this of the detail that the rest has,
STANDS_OFF = 0.7                # unless its end stands off by this share of the ground's light, three quarters of a stop,
BRIGHT = 0.5                    # is so bright beside the rest of the part,
EDGE = 0.15                     # and just beyond it less than this of its light is left
EDGELESS = 5                    # a broad part's rim has no edge in any shot under so much detail, the ground's noise being 1,
SOFT = 0.35                     # and under this share of what lies deeper in,
DIM = 0.6                       # and with less than this share of the light there,
FAR = 0.042                     # along this share of the longer side
FULL = 0.8                      # the frame is full when even its emptiest twentieth has this much detail; bare noise gives 0.35


@call
def peek(what, *, shots=7, turn=None, program=None):
    """Reads a few shots before the long capture: cut sides, missing parts, many lost ends.

    When: Before I shoot two hundred planes: does everything lie in the frame, and is a leg or an antenna missing?
    Changes: nothing. The shots are read, never written, and nothing here moves a camera or a lamp. Only `.save('file.png')`
        writes a file, and refuses a name that is taken. It never asks for permission: its answer is a few questions.
    Group: The stage
    Asked as: test shot, first, before the long capture, exposure, too bright, clipped, first and last plane, cut off,
        inside the frame, light on every edge, set up, pinned, stage, melts into the ground, outline, dark leg, missing
        leg, missing antenna, both sides
    Arguments:
        what (a folder of shots, a name in stacks.json, or a photograph): a few shots from near to far are enough. Of
            a long stack it takes a few, spread evenly.
        shots (a number): how many it looks at. One never shows the whole outline; seven did.
        turn (quarter turns to the left): stands the shots upright. A photograph knows its own; else 1.
        program (a built strehl): reads the shots. Without one, BENCH_PROGRAM.
    Example:
        p = peek('made')                                 # the shots of the small made beetle
        print(p.edges, p.lost_ends, p.pairs)             # sides that cut it, ends that melt, left against right
        p
    Gives: an answer that prints its questions; `.questions` lists them, (sentence, (x, y)), in pixels of the upright
        picture, ready for ask(S, sentence, at=(x, y)) once S has a master; before the first merge
        of an animal write them to your person yourself. No question is no leave to shoot: it says what it cannot see.
        `.edges`: the runs where a side cuts the animal, (side, first pixel, last pixel). `.lost_ends`: some of the
        parts that fade away and end without an edge in any shot, what goes on weakly beyond the outline, and rims
        with less than half a stop of light against the ground, (x, y, length, stops). `.pairs`: each part with its
        partner, or None; None for all where no middle line was found. A part has `root`, `tip` and `length`, in
        pixels; `touches` says that its partner is there but touches something. A short one is asked about when it has
        little more than half the length of its partner, or less. `.burnt`: the share of the animal at the sensor's
        white in every shot. `.ends`: the share of it that is sharpest in the first shot and in the last; much there
        says that the depth goes on. `.picture` is the shots laid together, small, with the findings drawn; `.arrays`
        holds outline, light and detail; `.save('file.png')` draws it.
    Costs: the engine reads each shot once. For that long they lie among the temporary files, 120 MB for a shot of 60 million
        pixels; nothing is kept. No card, though the engine runs, some seconds on small shots. shots=16 asks about other places
        than 7 does, for about twice the reading and twice the room among the temporary files.
    Cannot: know what you meant to cut, or whether a leg was ever there: that is why it asks. Name a leg or an
        antenna: it says where. Find every part that melts. A reviewer darkened 15 parts of three beetles that it was
        tuned on: it asked about 14 that faded evenly, 12 that faded over the outer half and 10 whose outer half was
        gone at once. The version before, not yet tuned on all three, found 4, 2 and 3 of 14: expect less than the
        first figures on an animal new to it. No question proves nothing: follow every leg in `.picture`, and
        in one made lighter, `numpy.clip((p.picture - 12.) * 6, 0, 255)`, for a dark foot can hardly be seen in it.
        Its "stands only 0.1 stops off the ground" was wrong of three ends that are plain to see. Tell a leg
        that ends dark from one that melts: with the outer half at a third of its light it asked about 10 of 15. Tell
        two parts that touch apart: of 13 legs turned against another part it asked for a partner that was there in 5.
        Find a partner on an animal seen from the side, or bent. Find a missing part without a middle line: of a
        weevil new to it, in made shots, it asked for no leg of three that were taken away, one at a time, and said "I
        cannot tell". Where it says that, count the parts yourself. Judge anything in a frame full of one thing: it
        says so. Judge dust or colour: look does. Take a shot, or set an exposure: nothing here reaches a camera.
    Not yet:
        beside: peek at both and compare `.edges` and `.lost_ends` yourself.
    Near: ask, look, stack
    """
    from .help import needs
    label, folder, turns = _which(what)
    program = pathlib.Path(program or os.environ.get('BENCH_PROGRAM') or 'none given')
    if not program.is_file():
        needs(program, os.environ.get('BENCH_STORE') or '.')
    if int(shots) < 1:
        raise ValueError('shots= is how many shots to look at: 1 or more')
    return Peek(label, few.read(folder, int(shots), program, turn=(turns if turn is None else turn) % 4))


def _which(what):
    """The name, the folder of the shots and the quarter turns of what `peek` was given."""
    if isinstance(what, ph.Stack):
        name, turn = what.name, what.turn
    else:
        name, turn = str(what), None
    if name == 'made':
        from .made import made_stack
        return name, made_stack().stack, 1
    entry = ph.read(ph.home() / 'stacks.json', {}).get('stacks', {}).get(name)
    if entry is None and not isinstance(what, ph.Stack) and pathlib.Path(name).is_dir():
        return 'these shots', pathlib.Path(name), 1
    if entry is None:
        raise LookupError(f'{name} is neither a folder nor a name in stacks.json. Its names: '
                          f'{", ".join(sorted(ph.read(ph.home() / "stacks.json", {}).get("stacks", {})))}')
    if not entry.get('path'):
        raise LookupError(f'{name}: stacks.json names its masters and not the folder of its shots: add "path"')
    return name, pathlib.Path(entry['path']), entry.get('turn', 1) if turn is None else turn


class Peek:
    """What a few shots show: `edges`, `lost_ends`, `pairs`, `burnt`, `ends`, `questions`, `picture`, `arrays`,
    `save(file)`. Every place is in pixels of the upright picture."""

    _called = 'peek'

    def __init__(self, label, s):
        self.label, self._s = label, s
        self.numbers, self.planes, self.size, self.cell = s.numbers, s.planes, s.size, s.cell
        n = max(s.detail.shape[1:])
        best = s.detail.max(0)
        lum = (s.light * s.wb).mean(-1)
        # Without any ground there is no noise of a ground to stand out from, and no outline.
        self._full = bool(np.percentile(best, 5) > FULL)
        self._m = m = np.zeros(best.shape, bool) if self._full else outline(best, np.median(lum, 0))
        self.arrays = {'outline': m, 'light': s.light, 'detail': s.detail, 'burnt': s.burnt}
        self.edges = [(side, a * s.cell, b * s.cell) for side, a, b in _cuts(m, max(2, round(TOUCHES * n / 2)))]
        self.lost_ends, self._how, self._faint = [], [], np.zeros_like(m)
        self.pairs, self.axis, self.burnt, self.ends = None, None, [], (0., 0.)
        if m.any():
            stops, rim = _rim(s.detail, lum, m, n)
            rims, a = _faint(stops, rim, n, s.cell)
            ends, b = _fading(s.detail, lum, m, n, s.cell)
            limbs, body, half = _limbs(m)
            gone, c = _running_out(s.detail, lum, m, limbs, n, s.cell)
            seen = ends + rims
            gone = [q for q in gone if not any(np.hypot(q[0] - p[0], q[1] - p[1]) < 45 / 594 * n * s.cell for p in seen)]
            self.lost_ends, self._faint = seen + gone, a | b | c
            self._how = ['on'] * len(ends) + ['faint'] * len(rims) + ['out'] * len(gone)
            self.axis = _middle(m)
            if self.axis:
                self.pairs = _pairs(m, self.axis, limbs, body, half, n, s.cell)
            self.burnt = [float(b[m].mean()) for b in s.burnt]
            top = nd.uniform_filter(s.detail, (0, 5, 5)).argmax(0)
            sharp = m & (best > 2 * np.median(best[~m]) if (~m).any() else m)
            if sharp.any() and len(s.detail) > 2:
                self.ends = (float((top[sharp] == 0).mean()), float((top[sharp] == len(s.detail) - 1).mean()))
        self.questions = self._asked()

    def _asked(self):
        out, (w, h) = [], self.size
        if self._full:
            return []
        if not self._m.any():
            return [('Nothing stands out from the ground in these shots. Is the focus on the animal?', (w // 2, h // 2))]
        for side in dict.fromkeys(e[0] for e in self.edges):
            runs = [(a, b) for q, a, b in self.edges if q == side]
            mid = [(a + b) // 2 for a, b in runs]
            where = {'top': lambda v: (v, 0), 'bottom': lambda v: (v, h - 1), 'left': lambda v: (0, v),
                     'right': lambda v: (w - 1, v)}[side]
            at = ', '.join(f'{a} to {b}' for a, b in runs)
            out.append((f'The {side} side cuts the animal at {"x" if side in ("top", "bottom") else "y"} = {at}. Is that meant?',
                        where(mid[0])))
        for (x, y, long, stops), how in zip(self.lost_ends, self._how):
            out.append((f'At {x}, {y} it fades away, over {long} pixels, and no shot shows an edge. I cannot see where it ends: '
                        'is it whole, or does it want light?' if how == 'out' else
                        f'At {x}, {y} something goes on beyond the outline, {long} pixels and very weak. Shall it melt, or does '
                        'it want light?' if how == 'on' else
                        f'At {x}, {y}: {long} pixels stand only {stops:.1f} stops off the ground. Shall it melt, or does it want '
                        'light?' if stops >= 0 else
                        f'At {x}, {y}: {long} pixels are darker than the ground. Shall it melt, or does it want light?',
                        (x, y)))
        for part, partner in self.pairs or ():
            if partner is None:
                x, y = part['mirror']
                out.append((f'The part that leaves the body at {part["root"][0]}, {part["root"][1]} has no partner on the other '
                            f'side: I expected one near {x}, {y}. Is it lost, hidden, or lying elsewhere?', (x, y)))
            elif min(part['length'], partner['length']) < SHORT * max(part['length'], partner['length']) \
                    and not (partner['touches'] or min(part, partner, key=lambda p: p['length'])['cut']):
                less, more = sorted((part, partner), key=lambda p: p['length'])
                x, y = less['tip']
                out.append((f'The part that ends at {x}, {y} is {less["length"]} pixels long and its partner {more["length"]}. '
                            'Is the rest broken off, or hidden?', (x, y)))
        return out

    def __repr__(self):
        share = 100 * self._m.mean()
        out = [f'{self.label}: {len(self.numbers)} of {self.planes} planes looked at, {self.size[0]} x {self.size[1]} pixels; '
               + (f'the animal fills {share:.0f} % of the frame.' if self._m.any() else 'no outline.')]
        if self._full:
            return out[0] + ('\n  The frame is full: there is no ground to stand out from. I looked for nothing here: not for cut '
                             'sides, not for lost ends, not for a missing part.')
        if self._m.any():
            out.append('  Cut by the frame: ' + (', '.join(dict.fromkeys(e[0] for e in self.edges)) or 'no side') + '.')
            out.append(f'  Places seen to melt into the ground: {len(self.lost_ends) or "none"}.')
            if self.pairs is None:
                out.append('  Left against right: I cannot tell. No middle line was found, as on an animal seen from the side.')
            else:
                alone = sum(b is None for _, b in self.pairs)
                out.append(f'  Left against right: {len(self.pairs) - alone} pairs, {alone or "no"} part without a partner.')
            if self.burnt and max(self.burnt) >= .0005:
                out.append(f'  Burnt out in one shot or another: up to {100 * max(self.burnt):.1f} % of the animal.')
        out += [f'  ? {q}' for q, _ in self.questions] or [
            '  I asked nothing, which is no proof. I looked for sides that cut it, for ends that melt'
            + (' and for parts without a partner.' if self.pairs is not None else '; not for a missing part.')]
        return '\n'.join(out + ['  I miss some parts that fade evenly into the ground, and some that are cut off by the dark or '
                                'touch another: follow every leg in .picture.'])

    @property
    def picture(self):
        """The shots laid together, each cell from its sharpest shot, with what was found drawn on it, 8 bits."""
        import cv2
        s, m = self._s, self._m
        k = nd.uniform_filter(s.detail, (0, 3, 3)).argmax(0)
        i, j = np.indices(k.shape)
        rgb = s.light[k, i, j] * s.wb
        a = (np.clip(rgb / max(np.percentile(rgb, 99.5) / 2, 1e-6), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
        a = np.ascontiguousarray(np.repeat(np.repeat(a, 2, 0), 2, 1))
        rim = np.repeat(np.repeat(m & ~nd.binary_erosion(m, border_value=1), 2, 0), 2, 1)
        a[rim] = (70, 150, 90)
        a[np.repeat(np.repeat(self._faint, 2, 0), 2, 1)] = (255, 60, 40)
        f = 2 / self.cell
        for side, p, q in self.edges:
            h, w = a.shape[:2]
            p, q = int(p * f), int(q * f)
            a[{'top': np.s_[:8, p:q], 'bottom': np.s_[h - 8:, p:q], 'left': np.s_[p:q, :8], 'right': np.s_[p:q, w - 8:]}[side]] = \
                (255, 200, 0)
        for part, partner in self.pairs or ():
            for p in (part, partner):
                if p:
                    cv2.circle(a, tuple(int(v * f) for v in p['root']), 7, (90, 170, 255), 2, cv2.LINE_AA)
            if partner is None:
                cv2.circle(a, tuple(int(v * f) for v in part['mirror']), 18, (255, 60, 40), 3, cv2.LINE_AA)
        return a

    def save(self, file):
        """Writes `.picture` as a PNG, never over a file that is there."""
        from .detail import save_png
        return pathlib.Path(save_png(self.picture, file))


# ---- the outline ---------------------------------------------------------------------------------

def outline(best, light=None):
    """Where the animal is: fine detail over what the ground's noise gives, closed, without specks. From round two's
    verdict.py, its lengths turned into shares. With `light` [i, j] a hole as dark as the ground stays a hole: ground
    that two legs close in."""
    n = max(best.shape)
    lo = np.log(np.maximum(nd.median_filter(best, 3), 1e-3))
    h, e = np.histogram(lo, 120)
    h = nd.gaussian_filter1d(np.pad(h.astype(float), 1), 2)
    peaks = [i for i in range(1, 121) if h[i] >= h[i - 1] and h[i] > h[i + 1] and h[i] > h.max() / 5]
    ground = e[(peaks[0] if peaks else int(h.argmax())) - 1]
    below = lo[lo < ground]
    spread = max(float(np.sqrt(np.mean((below - ground) ** 2))) if below.size else 0, .02)
    m = lo > ground + max(5 * spread, .22)
    r = max(2, round(4 * n / 594))
    m = nd.binary_closing(np.pad(m, 2 * r, 'edge'), BOX, r)[2 * r:-2 * r, 2 * r:-2 * r]
    m = nd.binary_opening(m, BOX, 1)
    lab, many = nd.label(~m)                                # a small hole is skin without detail, not ground
    size = np.bincount(lab.ravel(), minlength=many + 1)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    fill = size < 4.3e-4 * n * n
    outside = np.isin(lab, edge[(edge > 0) & ~fill[edge]])
    dark = np.median(light[outside]) if light is not None and outside.any() else None
    for k in np.setdiff1d(np.arange(1, many + 1), edge):
        fill[k] |= dark is None or size[k] < CLOSED * n * n or np.median(light[lab == k]) > 2 ** ALIKE * dark
    fill[0] = False
    m |= fill[lab]
    lab, many = nd.label(m, BOX)
    size = np.bincount(lab.ravel(), minlength=many + 1)
    size[0] = 0
    return (size > 1.13e-3 * n * n)[lab]


def _cuts(m, deep):
    out = []
    for side, line in (('top', m[:deep].any(0)), ('bottom', m[-deep:].any(0)), ('left', m[:, :deep].any(1)),
                       ('right', m[:, -deep:].any(1))):
        lab, many = nd.label(nd.binary_closing(np.pad(line, 6), np.ones(7))[6:-6])
        for k in range(1, many + 1):
            w = np.nonzero(lab == k)[0]
            if len(w) >= 4:
                out.append((side, int(w[0]), int(w[-1]) + 1))
    return out


# ---- what melts ----------------------------------------------------------------------------------

def _rim(detail, lum, m, n):
    """Stops of light between the animal's skin beside its rim and the ground beside that, in the shot where the skin is
    sharpest: medians, for a glint on a dark leg does not make a leg. (stops [i, j], NaN off the rim, rim [i, j])"""
    u = n / 594
    away = nd.distance_transform_edt(~m)
    deep = nd.distance_transform_edt(np.pad(m, 1, 'edge'))[1:-1, 1:-1]
    # The outline lies a little outside the skin; on a thin part its middle is all that is surely skin.
    inside = m & (deep <= 7 * u) & (deep >= np.minimum(3 * u, .6 * nd.maximum_filter(deep, 2 * round(5 * u) + 1)))
    outside = (away >= max(1.5, 3 * u)) & (away <= max(4, 9 * u))
    r = max(3, round(7 * u))
    # One cell's sharpest shot is a matter of luck where a part is dark: the neighbourhood says it.
    shot = nd.uniform_filter(np.where(m, detail, 0).astype(np.float32), (0, 2 * r + 1, 2 * r + 1)).argmax(0)
    # In a crook between a leg and the body the outline bridges a little ground: no rim is asked there.
    crook = nd.uniform_filter(m.astype(np.float32), 2 * round(10 * u) + 1) > .5
    rim = m & ~nd.binary_erosion(m, border_value=1) & ~crook
    stops = np.full(m.shape, np.nan, np.float32)
    for i, j in zip(*np.nonzero(rim)):
        box = np.s_[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1]
        light, a, b = lum[shot[i, j]][box], inside[box], outside[box]
        if a.sum() > 3 and b.sum() > 3:
            stops[i, j] = np.log2(max(np.median(light[a]), .1) / max(np.median(light[b]), .1))
    return stops, rim


def _fading(detail, lum, m, n, cell):
    """What goes on beyond the end of the outline, so weak that only an average over many pixels sees it:
    (x, y, length, stops), and where."""
    u = n / 594
    away = nd.distance_transform_edt(~m)
    mean = nd.uniform_filter(detail, (0, 2 * round(2 * u) + 1, 2 * round(2 * u) + 1))
    weak, shot, drawn = mean.max(0), mean.argmax(0), np.zeros_like(m)
    open_ground = away > 15 * u
    if open_ground.sum() < 500:
        return [], drawn
    usual = np.median(weak[open_ground])
    spread = 1.48 * np.median(np.abs(weak[open_ground] - usual))
    lab, _ = nd.label((weak > usual + FADES * spread) & (away > 4 * u), BOX)
    out = []
    for k in np.setdiff1d(np.unique(lab[(away < 6 * u) & (lab > 0)]), 0):
        i, j = np.nonzero(lab == k)
        if len(i) < SPOT * n * n:
            continue
        ground = np.median(lum[:, open_ground], 1)[shot[i, j]]
        mid = np.argmin((i - i.mean()) ** 2 + (j - j.mean()) ** 2)
        long = np.hypot(np.ptp(i) + 1, np.ptp(j) + 1)
        out.append((int((j[mid] + .5) * cell), int((i[mid] + .5) * cell), int(long * cell),
                    float(np.log2(max(np.median(lum[shot[i, j], i, j] / np.maximum(ground, .1)), .1)))))
        drawn |= lab == k
    return sorted(out, key=lambda q: -q[2]), drawn


def _faint(stops, rim, n, cell):
    """The runs of the rim that hardly stand off the ground: (x, y, length, stops), the longest first."""
    faint = rim & (np.nan_to_num(stops, nan=99) < FAINT)
    joined = nd.binary_dilation(faint, BOX, max(1, round(3 * n / 594)))
    lab, many = nd.label(joined, BOX)
    lab = np.where(faint, lab, 0)
    out, drawn = [], np.zeros_like(rim)
    for k in range(1, many + 1):
        i, j = np.nonzero(lab == k)
        if len(i) < LONG * n:
            continue
        mid = np.argmin((i - i.mean()) ** 2 + (j - j.mean()) ** 2)
        out.append((int((j[mid] + .5) * cell), int((i[mid] + .5) * cell), int(len(i) * cell), float(np.median(stops[i, j]))))
        drawn |= lab == k
    return sorted(out, key=lambda q: -q[2]), drawn


def _running_out(detail, lum, m, limbs, n, cell):
    """Parts that fade away and end without an edge in any shot: (x, y, length, stops), and where.

    A part that is whole, however dark, has about as much detail at its end as before it, and its light stops there. One that
    fades has less and less detail, down to where the outline loses it, and some light goes on. The same is asked of a broad
    part's rim against what lies deeper in."""
    u, box = n / 594, lambda r: 2 * max(1, round(r * n / 594)) + 1
    shot = nd.uniform_filter(np.where(m, detail, 0).astype(np.float32), (0, box(4), box(4))).argmax(0)
    i, j = np.indices(m.shape)
    open_ground = ~nd.binary_dilation(m, BOX, max(1, round(6 * u)))
    if not open_ground.any():
        return [], np.zeros_like(m)
    # The light over the ground beside it, for a ground is seldom even; and the detail over the noise of the ground.
    part = nd.gaussian_filter(open_ground.astype(np.float32), 25 * u) + 1e-6
    beside = np.stack([nd.gaussian_filter(np.where(open_ground, a, 0), 25 * u) / part for a in lum])
    light = lum[shot, i, j] / np.maximum(beside[shot, i, j], .1) - 1
    fine = nd.uniform_filter(detail, (0, 3, 3)).max(0)
    fine = np.sqrt(np.maximum((fine / np.median(fine[~m])) ** 2 - 1, 0))
    deep = nd.distance_transform_edt(np.pad(m, 1, 'edge'))[1:-1, 1:-1]
    away, v = nd.distance_transform_edt(~m), max(u, 1)          # the outline lies some cells outside the skin on any picture
    out, drawn, step = [], np.zeros_like(m), max(1, round(3 * u))
    stops = lambda v: float(np.log2(max(v, 0) + 1))
    for p in limbs:
        far, end = p['far'], p['far'].max()
        if p['cut'] or p['meets'] or end < 8 * step:
            continue
        run = []                                                # (detail, light) down the middle of the part, from its end
        for d in range(0, end - step, step):
            c = (far <= end - d) & (far > end - d - step)
            c &= deep >= .5 * deep[c].max()
            run.append((np.median(fine[c]), np.median(light[c])))
        run = np.array(run)
        rest = np.percentile(run[3:, 0], 80)
        if np.sqrt(run[:3, 0].max() * np.median(run[:5, 0])) < RUNS_OUT * rest:
            y, x = p['end']
            there = np.median(run[1:5, 1])
            past = (away >= 3 * v) & (away < 6 * v) & (np.hypot(i - y, j - x) < 13 * v)
            past = np.sort(lum[shot[y, x]][past] / np.maximum(beside[shot[y, x]][past], .1) - 1)[-8:]
            if there > max(STANDS_OFF, BRIGHT * np.percentile(run[3:, 1], 80)) and past.size and past.mean() < EDGE * there:
                continue
            long = next((k for k, v in enumerate(run[:, 0]) if v > .6 * rest), len(run)) * step
            out.append((*_xy((y, x), cell), int(long * cell), stops(np.median(run[:5, 1]))))
            drawn |= far > end - 5 * step
    crook = nd.uniform_filter(m.astype(np.float32), box(10)) > .56
    weak = np.zeros_like(m)
    r, q = round(8 * v), round(30 * v)
    band, inner = m & (deep >= 3 * v) & (deep <= 7 * v), m & (deep >= 14 * v) & (deep <= 28 * v)
    for y, x in np.argwhere(m & ~nd.binary_erosion(m, border_value=1) & ~crook):
        near, wide = (np.s_[max(y - k, 0):y + k + 1, max(x - k, 0):x + k + 1] for k in (r, q))
        a, b = band[near], inner[wide]
        if a.sum() < 4 or b.sum() < 60:
            continue
        some = np.percentile(fine[near][a], 70)
        weak[y, x] = some < EDGELESS and some < SOFT * np.median(fine[wide][b]) and \
            np.percentile(light[near][a], 70) < DIM * np.median(light[wide][b])
    lab, many = nd.label(nd.binary_dilation(weak, BOX, max(1, round(3 * u))), BOX)
    lab = np.where(weak, lab, 0)
    for k in range(1, many + 1):
        y, x = np.nonzero(lab == k)
        if len(y) >= FAR * n:
            mid = np.argmin((y - y.mean()) ** 2 + (x - x.mean()) ** 2)
            out.append((*_xy((y[mid], x[mid]), cell), int(len(y) * cell), stops(np.median(light[y, x]))))
            drawn |= lab == k
    return out, drawn


# ---- left against right ----------------------------------------------------------------------------

def _body(m):
    """The animal without its thin parts, and its half width in cells."""
    deep = nd.distance_transform_edt(np.pad(m, 1, 'edge'))[1:-1, 1:-1]
    half = float(deep.max())
    core = deep > THIN * half
    return m & (nd.distance_transform_edt(~core) <= THIN * half), half


def _turned(m, angle, off, centre):
    """`m` mirrored in the line through `centre`, moved aside by `off`, that runs at `angle`. 0.5 where it is unknown."""
    normal = np.array([-np.sin(angle), np.cos(angle)])           # of (i, j)
    flip = np.eye(2) - 2 * np.outer(normal, normal)
    point = np.asarray(centre) + off * normal
    return nd.affine_transform(m.astype(np.float32), flip, point - flip @ point, order=1, cval=-9)


def _alike(m, angle, off, centre):
    other = _turned(m, angle, off, centre)
    known = other > -.5
    a, b = m & known, (other > .5) & known
    seen = a.sum() / max(m.sum(), 1)
    if seen < .6:                                               # most of it has its mirror outside the frame
        return 0., 0.
    return float((a & b).sum() / max((a | b).sum(), 1)), float(seen)


def _middle(m):
    """The line that the body is the same on both sides of: (angle, a point on it (i, j)); None where there is none.
    An oval has two such lines. Of a long body the one along it is taken, for a leg that lies aside must not turn the line;
    else the one that the whole animal, with legs and all, agrees with."""
    small = max(1, round(max(m.shape) / 150))
    little = m[::small, ::small]
    body, half = _body(little)
    if not body.any():
        return None
    centre = np.array(nd.center_of_mass(body))

    def score(a, o):
        (b, seen), (w, _) = _alike(body, a, o, centre), _alike(little, a, o, centre)
        return (b + .5 * w) * seen ** .5

    def found(angles, same):
        best = max(((score(a, o), a, o) for a in angles for o in np.arange(-.6, .61, .1) * half))
        for step in (2, 1, .5, .25):
            _, a0, o0 = best
            best = max(((score(a, o), a, o) for a in a0 + np.radians(step) * np.arange(-2, 3) for o in o0 + step * np.arange(-2, 3)))
        _, angle, off = best
        if _alike(body, angle, off, centre)[0] >= same:
            return angle, (centre + off * np.array([-np.sin(angle), np.cos(angle)])) * small
    size, turned = np.linalg.eigh(np.cov(np.argwhere(body).T))
    whole = not (body[0].any() or body[-1].any() or body[:, 0].any() or body[:, -1].any())
    if whole and size[1] > LONGER ** 2 * size[0]:
        long = np.arctan2(turned[1, 1], turned[0, 1])
        return found(long + np.radians(np.arange(-28, 29, 4)), STILL)
    return found(np.radians(np.arange(0, 180, 4)), SAME)


def _limbs(m):
    """Every thin part that leaves the body, the body, and its half width. A part: `far` [i, j], how far each of its cells lies
    from the body, going inside the part, -1 elsewhere; `root` and `end` (i, j); `length`; `area`; `cut` by the frame;
    `meets`: its end is no end, another part begins there."""
    body, half = _body(m)
    near = nd.binary_dilation(body, BOX, max(1, round(.04 * half)))
    lab, many = nd.label(m & ~near, BOX)
    touch, parts = nd.binary_dilation(near, BOX), []
    for k in range(1, many + 1):
        piece = lab == k
        roots, count = nd.label(piece & touch, BOX)
        if not count:
            continue
        far, whose, step = np.where(roots > 0, 0, -1), roots.copy(), 0
        while True:
            grown = nd.grey_dilation(whose, footprint=BOX) * (piece & (whose == 0))
            if not grown.any():
                break
            step += 1
            whose = np.where(grown > 0, grown, whose)
            far[grown > 0] = step
        for r in range(1, count + 1):
            mine = np.where(whose == r, far, -1)
            length = int(mine.max())
            ii, jj = np.nonzero(mine >= 0)
            cut = bool(ii.min() < 2 or jj.min() < 2 or ii.max() > m.shape[0] - 3 or jj.max() > m.shape[1] - 3)
            if length < (STUMP if cut else STANDS) * half:
                continue
            end = np.argwhere(mine == length)[0]
            y, x = end
            others = whose[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3]
            parts.append({'far': mine, 'root': np.argwhere(roots == r).mean(0), 'end': end, 'length': length, 'cut': cut,
                          'area': len(ii), 'meets': bool(((others > 0) & (others != r)).any())})
    return parts, body, half


def _pairs(m, axis, limbs, body, half, n, cell):
    """Every thin part that leaves the body, with its partner across the middle line. [(part, partner or None)]

    Two parts that touch are one piece, and a part that curls back to the body is a lump on it. So before a partner is
    missed, what stands there is counted: where the skin is that a partner would have, it touches something."""
    angle, point = axis
    along, across = np.array([np.cos(angle), np.sin(angle)]), np.array([-np.sin(angle), np.cos(angle)])
    parts = []
    for p in limbs:
        u, t = (p['root'] - point) @ across, (p['root'] - point) @ along
        mirror = p['root'] - 2 * u * across
        if abs(u) >= .12 * half:                                # what leaves on the middle line has no partner: a horn, a tail
            parts.append({'u': u, 't': t, 'root': _xy(p['root'], cell), 'mirror': _xy(mirror, cell), 'tip': _xy(p['end'], cell),
                          'length': p['length'] * cell, 'inside': _within(mirror, m.shape, .02 * n), 'cut': p['cut'],
                          'touches': False, 'limb': p})
    gap = lambda a, b: abs(a['t'] - b['t']) + .5 * abs(abs(a['u']) - abs(b['u']))
    out, left, right = [], [p for p in parts if p['u'] < 0], [p for p in parts if p['u'] > 0]
    while left and right:
        a, b = min(((a, b) for a in left for b in right), key=lambda q: gap(*q))
        if gap(a, b) > BESIDE * half:
            break
        out.append((a, b))
        left, right = [p for p in left if p is not a], [p for p in right if p is not b]
    if left or right:
        off = point @ across - np.array(nd.center_of_mass(m)) @ across
        flip = lambda a: _turned(a, angle, off, nd.center_of_mass(m)) > .5
        trunk = nd.binary_dilation(body & flip(body), BOX, max(2, round(.04 * half)))
        free = m & ~trunk                                       # skin outside the body that belongs to no pair
        for p in parts:
            if not any(p is q for q in left + right):
                free &= p['limb']['far'] < 0
        for p in left + right:
            free &= p['limb']['far'] < 0
        for p in left + right:
            there = nd.distance_transform_edt(~flip(p['limb']['far'] >= 0)) <= AROUND * half
            stands = np.bincount(nd.label(free & there, BOX)[0].ravel())[1:].max(initial=0)
            loose = next((q for q in left + right if q['u'] * p['u'] < 0 and (there & (q['limb']['far'] >= 0)).any()), None)
            if stands + (loose['limb']['area'] if loose else 0) >= max(THERE * p['limb']['area'], ENOUGH * n * n):
                out.append((p, p | {'root': p['mirror'], 'mirror': p['root'], 'touches': True, 'limb': None}))
            elif p['inside']:
                out.append((p, None))
    for pair in out:
        for q in pair:
            if q:
                q.pop('limb', None)
    return out


def _xy(at, cell):
    return int((at[1] + .5) * cell), int((at[0] + .5) * cell)


def _within(at, shape, rim):
    return bool(rim <= at[0] < shape[0] - rim and rim <= at[1] < shape[1] - rim)

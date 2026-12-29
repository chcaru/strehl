"""fallen: every small light and every short line that stands lower in the new picture than in the old one, or higher, one colour at a time; and which side the planes are on."""
import pathlib

import cv2
import numpy as np

from . import _same_place, closed, points
from . import photograph as ph
from .help import call

STEP = 257.                     # 16 bits of a finished picture in steps of 255
MOVED, LOW = 1., .25            # steps, and steps of the root of a merge's light, by which a pixel has to move to be asked about
LEAST = 6.                      # steps: a lower light is not asked
RIM = 16                        # pixels round what moved, for the ring and the lines
LONG, ALONG = 13, 8             # pixels: the ruler that is laid along a line, and the shortest fallen piece that is told as one
SAME, NIGH = 4, 5               # pixels, and planes: two colours of one light are one thing, and are sharp together
CROP = 20                       # pixels to each side in a crop
SAID, MORE = .85, .06           # so alike a plane must be with one of the two pictures round a light, and so much more than with the other, to be on its side
BARE = ('No merges were given, and a bare shot cannot be held against a finish: so only a light that a plane shows as a thing of its own has an answer, and none is called false or blur. '
        'merges=(before, after) settles more.')
REAL, BLUR, TRUE, FALSE = 'fell and is real', 'fell and is blur', 'added and is real', 'added and is false'
OPEN, NOBODY = 'the shots do not settle it', 'no shot is kept here, nobody can say'
SHORT = {REAL: 'REAL', FALSE: 'FALSE', OPEN: '?', NOBODY: 'no shot', BLUR: 'blur', TRUE: 'real'}      # over a crop


def _rulers():
    """Twelve rulers of LONG px through the middle: the line itself, and one to each side of it, 4 px away, each 1.6 px wide or so."""
    h = LONG // 2 + 5
    i, j = np.mgrid[-h:h + 1, -h:h + 1]
    out = []
    for k in range(12):
        t = k * np.pi / 12
        on, off = j * np.cos(t) + i * np.sin(t), i * np.cos(t) - j * np.sin(t)
        long = np.clip((LONG / 2 - np.abs(on)) + .5, 0, 1)
        three = [np.float32(long * np.exp(-((off - d) / .8) ** 2)) for d in (0, -4, 4)]
        out.append([v / v.sum() for v in three])
    return out


RULERS = _rulers()


def _along(a):
    """How high a line stands over what lies on both sides of it, the best of twelve directions."""
    best = np.full(a.shape, -np.inf, np.float32)
    for line, left, right in RULERS:
        m, u, v = (cv2.filter2D(a, cv2.CV_32F, k, borderType=cv2.BORDER_REPLICATE) for k in (line, left, right))
        np.maximum(best, m - np.maximum(u, v), out=best)
    return best


class _Picture:
    """A picture as it is asked: `cut` gives steps of 255, or the root of the light of a merge."""

    def __init__(self, what, w, corner):
        self.light, self.corner = False, (0, 0)
        if isinstance(what, (str, pathlib.Path)):
            if ph.is_master(what):
                raise ValueError('a master is light and no picture: give the finished files, or merges of a window with shots=w')
            what, self.corner = ph.opened(what), corner or (0, 0)
        elif hasattr(what, 'codes') and hasattr(what, 'corner'):                # what through gave
            what, self.corner = what.codes, what.corner
        elif hasattr(what, 'light') and not isinstance(what, np.ndarray):
            if w is not None:
                _same_place(w, what)                                            # two places of one size have one shape
            what = what.light
        else:
            self.corner = corner or (0, 0)
        a = self.a = what
        if getattr(a, 'ndim', 0) != 3 or a.shape[2] < 3:
            raise ValueError(f'a picture is [y, x, red green blue], or what through or fold gave, or a finished file; not {type(what).__name__} {np.shape(a)}')
        if a.dtype.kind == 'f':
            if w is None or a.shape[:2] != w.shape:
                raise ValueError(f'light of {a.shape} is a merge over the place of a window: give that window, shots=w' + (f', whose place is {w.shape}' if w else ''))
            self.light, self.corner = True, w.where(0, 0)
        elif a.dtype not in (np.uint8, np.uint16):
            raise ValueError(f'a finished picture has 8 or 16 bits, and this is {a.dtype}')
        self.step = 1. if a.dtype == np.uint8 else STEP

    def cut(self, at):
        v = np.asarray(self.a[at][..., :3], np.float32)
        return points.root(v) if self.light else v / self.step


def _light_of(merges, windows):
    """[(before, after)] for each window, both as `cut` gives them; None without. `merges`: what fold(w, inside=...) gave, (before, after) over the place of the window, two photographs, or a list
    of the first two for a list of windows. Light of a master is taken back to the camera's colours."""
    if merges is None:
        return None
    pair = merges if isinstance(merges, (tuple, list)) else ()
    if len(pair) == 2 and all(isinstance(q, ph.Stack) for q in pair):
        from .judge import _matrix
        import types
        if pair[0].size != pair[1].size:
            raise ValueError(f'the two merges are of {pair[0].size} and {pair[1].size}: not of one photograph')
        back = np.linalg.inv(_matrix([w.wide for w in windows], types.SimpleNamespace(base=types.SimpleNamespace(S=pair[0]), masters=tuple(pair)))) if windows else None
        out = []
        for w in windows:
            (x, y), (h, wide) = w.where(0, 0), w.shape
            out.append(tuple(_Picture(np.float32(np.array(np.rot90(ph.opened(S.master), S.turn)[y:y + h, x:x + wide], np.float32) @ back), w, None) for S in pair))
        return out
    alone = lambda q: getattr(q, 'before', None) is not None
    some = list(merges) if isinstance(merges, list) else [merges]
    if len(some) != len(windows):
        raise ValueError(f'merges= names {len(some)}, and shots= {len(windows)}: one for each window, in the same order')
    out = []
    for q, w in zip(some, windows):
        q = (q.before, q) if alone(q) else q
        if not isinstance(q, (tuple, list)) or len(q) != 2:
            raise ValueError('merges= is (before, after) over the place of the window, or what fold(w, inside=...) gave, which knows both; for a list of windows a list of these')
        out.append(tuple(_Picture(v, w, None) for v in q))
        if not all(v.light for v in out[-1]):
            raise ValueError('merges= is light before the finish, what fold gave, and no finished picture')
    return out


class Fallen:
    """The small lights and short lines that fell or were added, and which side the planes are on. `against`: those that speak against the new picture: they fell and are real, or were
    added and are false. `unsettled`: the shots do not settle it. `unseen`: no shot is kept there, and nobody can say. `good`: they fell and are blur, or were added and are real.
    `all`: these four, one after the other, in each what fell before what was added, and the largest change first. Each light has .x, .y, .colour, .before, .after, .says, .plane, .shot, .sure and .long: help('fallen').
    `counts`: how many of each. `moved`: how many px moved at all. `floor`: what was asked, and what this cannot see. `crop(k)`: old, new and the .plane of .all[k] side by side.
    `save('file.png')` draws them."""

    def __init__(self, old, new, windows, least, share, merges=None):
        self._old, self._new, self._windows, self._of, self._merges = old, new, windows, {}, merges
        unit = 'steps of the root of the light' if old.light else 'steps of 255'
        self.floor = (f'Asked: lights up to some 4 px wide and lines, {least:g} {unit} or more over what is round them, each colour by itself, of which one picture holds under '
                      f'{share:.0%} of the other. Not seen: a lower or a broader one, the shoulder of a brighter one, many small losses that each stay over that, and one that '
                      'lies within 1 px of a brighter one now. A light of up to 7 px is asked by its brightest px too, from twice that on, .small: of 359 such lights on a finished picture that were smeared '
                      'by .7 px 355 were named, and 47 of the 51 whose mean within 1.3 px stood under 6 steps.' + (f' {BARE}' if windows and merges is None and not old.light else ''))
        every, self.moved, self._asked = [], 0, 0
        for fell, one, other in ((True, old, new), (False, new, old)):
            found, self.moved, asked = self._search(one, other, least, share)
            self._asked += asked
            every += self._told(found, fell, one, other)
        real = [p for p in every if p.says == REAL]
        for k, p in enumerate(every):                                           # another colour of the same thing
            if p.says == OPEN and p.shot is not None and not p.small and p.after < p.before and any(np.hypot(p.x - s.x, p.y - s.y) <= SAME and abs(p.plane - s.plane) <= NIGH for s in real):
                every[k] = p._replace(says=REAL)
                self._of[every[k]] = self._of[p]
        every.sort(key=lambda p: (p.after > p.before, p.says == OPEN and p.shot is None, -abs(p.before - p.after)))
        self.against, self.unsettled, self.unseen, self.good = ([p for s in some for p in every if p.says == s] for some in ((REAL, FALSE), (OPEN,), (NOBODY,), (BLUR, TRUE)))
        self.counts = {s: sum(p.says == s for p in every) for s in (REAL, FALSE, OPEN, NOBODY, BLUR, TRUE)}

    def _told(self, found, fell, one, other):
        """The lights that `one` has and `other` lacks, with what the planes say of each."""
        told = {}
        for n, w in enumerate(self._windows):
            (x0, y0), (h, wide), e = w.where(0, 0), w.shape, points.HALF
            mine = [q for q, (x, y, *_) in enumerate(found) if q not in told and x0 + e <= x < x0 + wide - e and y0 + e <= y < y0 + h - e]
            square = lambda v: lambda i, j, c: points.patch(v.cut(np.s_[max(i + y0 - v.corner[1] - 32, 0):i + y0 - v.corner[1] + 33, max(j + x0 - v.corner[0] - 32, 0):j + x0 - v.corner[0] + 33])[..., c],
                                                            min(i + y0 - v.corner[1], 32), min(j + x0 - v.corner[0], 32))
            at = [(found[q][1] - y0, found[q][0] - x0, found[q][2]) for q in mine]
            a, b = (one, other) if self._merges is None else self._merges[n] if fell else self._merges[n][::-1]     # what the planes are held against
            for q, got in zip(mine, points.asked(w, at, square(a), [bool(found[q][5]) for q in mine], other=square(b))):
                told[q] = w, *got
        out, digits, held = [], 2 if one.light else 1, one.light or self._merges is not None
        for q, (x, y, c, has, lacks, long, around, speck, small) in enumerate(found):
            w, plane, shot, itself, says = None, None, None, False, NOBODY
            if q in told:
                w, stands, (mine, k1), (its, k2), best, sharp, (stood, _, high1, high2, shown), (tip1, tip2, tips, grain, _) = told[q]
                alike = held and stood > LOW                                    # what the finish alone made has no witness among the shots
                if stands:
                    best, shot, itself = stands[0], round(stands[1], 2), stands[2]
                    itself = itself and sharp and around <= has                           # where a higher one stands beside it in the other picture, that is the thing and this was its ring
                    if one.light and not long:                                  # one measure for both: the other merge may hold what the shot holds, and a glow went
                        itself = itself and lacks < points.DIMMED * stands[1] and .7 < stands[1] / has < 1.5
                says = OPEN
                if itself or alike and mine >= SAID and mine - its >= MORE and high1 >= points.HAS * stood:
                    says, best = REAL if fell else TRUE, best if itself else k1
                elif alike and its >= SAID and its - mine >= MORE and high2 < points.HAS * stood and (fell or not shown):          # what any plane shows was not made up
                    says, best = BLUR if fell else FALSE, k2
                if speck:                                                       # a few px: the brightest is asked, a plane beside it bears it out, and what lies round it names the same plane
                    k = points.holds(tips, grain)
                    if small:
                        says, best, shot, itself = OPEN, int(tips.argmax()), round(float(tips.max()), 2), False
                    if k is not None and speck[5] and stands and abs(stands[0] - k) <= points.AGREE and (not held or tips[k] >= (tip1 + tip2) / 2):
                        says, best, shot, itself = REAL if fell else TRUE, k, round(float(tips[k] if small else stands[1]), 2), True       # one measure for its three heights
                    elif says in (REAL, TRUE) and k is None and not itself or says == BLUR and tips.max() >= points.HAS * tip1:
                        says, itself = OPEN, False
                    elif says == OPEN and held and tips.max() < points.FAINT * tip1:
                        says = BLUR if fell else FALSE
                plane = None if best is None else w.numbers[best]
            has, lacks = round(has, digits), round(lacks, digits)
            light = points.Light(x, y, points.COLOURS[c], *((has, lacks) if fell else (lacks, has)), plane, shot, bool(itself), long, says, small)
            self._of[light] = w
            out.append(light)
        return out

    @staticmethod
    def _search(old, new, least, share):
        h, wide = old.a.shape[:2]
        moved, low = np.zeros((h, wide), np.uint8), LOW if old.light else MOVED
        for y in range(0, h, 512):
            moved[y:y + 512] = np.abs(old.cut(np.s_[y:y + 512]) - new.cut(np.s_[y:y + 512])).max(2) > low
        count = int(moved.sum())
        n, which, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(moved, np.ones((9, 9), np.uint8)))
        found, asked = [], 0
        for q in range(1, n):
            x, y, w_, h_ = (int(v) for v in box[q, :4])
            for y1 in range(y, y + h_, 1024):                                   # a part that moved may be the whole picture
                for x1 in range(x, x + w_, 1024):
                    at = np.s_[max(y1 - RIM, 0):min(y1 + 1024, y + h_) + RIM, max(x1 - RIM, 0):min(x1 + 1024, x + w_) + RIM]
                    a, b, on = old.cut(at), new.cut(at), which[at] == q
                    i, j = np.indices(on.shape, sparse=True)
                    on &= (i + at[0].start >= y1) & (i + at[0].start < y1 + 1024) & (j + at[1].start >= x1) & (j + at[1].start < x1 + 1024)
                    asked += int((points.tops(points.height(a), least) & on[..., None]).sum())
                    lines, over = Fallen._lines(a, b, on, least, share)
                    here, was, now = points.fell(a, b, on, least, share)
                    small = points.specks(a, b, on, points.TIPS * least, share)
                    sharp = points.height(b)
                    for i, j, c in here.tolist():
                        if not over[i, j, c]:
                            s = np.s_[max(i - 3, 0):i + 4, max(j - 3, 0):j + 4, c]
                            its = [q_ for q_ in small if q_[2] == c and abs(q_[0] - i) <= 2 and abs(q_[1] - j) <= 2]
                            small = [q_ for q_ in small if q_ not in its]
                            found.append((j + at[1].start + old.corner[0], i + at[0].start + old.corner[1], c, float(was[i, j, c]), float(now[i, j, c]), 0, float(sharp[s].max()), its[0] if its else None, False))
                    for one in small:
                        i, j, c, has, lacks, _ = one
                        if not over[i, j, c]:
                            found.append((j + at[1].start + old.corner[0], i + at[0].start + old.corner[1], c, has, lacks, 0, 0., one, True))
                    found += [(j + at[1].start + old.corner[0], i + at[0].start + old.corner[1], c, u, v, long, 0., None, False) for i, j, c, u, v, long in lines]
        return sorted(found, key=lambda f: f[4] - f[3]), count, asked

    @staticmethod
    def _lines(a, b, on, least, share):
        """[(row, column, colour, before, after, length)] of pieces of a line that fell, ALONG px and more; and the pixels that they cover."""
        was, now = _along(a), points.most(_along(b))
        out, over = [], np.zeros(a.shape, bool)
        for c in range(3):
            ridge = (was[..., c] > least) & (now[..., c] < share * was[..., c]) & on
            n, which, box, _ = cv2.connectedComponentsWithStats(ridge.astype(np.uint8), connectivity=8)
            for q in range(1, n):
                if max(box[q, 2], box[q, 3]) < ALONG:
                    continue
                i, j = np.nonzero(which == q)
                p = np.stack([i - i.mean(), j - j.mean()])
                _, sizes, turn = np.linalg.svd(p, full_matrices=False)
                long = float(np.ptp(turn[0] * sizes[0]))
                if long < ALONG or sizes[1] > .4 * sizes[0]:                    # a line, and no patch
                    continue
                m = int((np.abs(turn[0]) + (was[i, j, c] < np.median(was[i, j, c]))).argmin())
                out.append((int(i[m]), int(j[m]), c, float(np.median(was[i, j, c])), float(np.median(now[i, j, c])), int(round(long))))
                over[..., c] |= cv2.dilate((which == q).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        return out, over

    @property
    def all(self):
        return self.against + self.unsettled + self.unseen + self.good

    def crop(self, k, half=CROP):
        """Old, new and the .plane of the kth of .all side by side, 8 bits, `half` px to each side; it is black where there is none. At an open light that plane is mostly out of focus."""
        p = self.all[k]
        i, j = p.y - self._old.corner[1], p.x - self._old.corner[0]
        pad = lambda v, i, j: np.stack([points.patch(v[..., c], i, j, half) for c in range(3)], 2)
        old, new = (pad(v.cut(np.s_[max(i - half, 0):i + half + 1, max(j - half, 0):j + half + 1]), min(i, half), min(j, half)) for v in (self._old, self._new))
        w, shot = self._of[p], np.zeros_like(old)
        if w is not None and p.plane is not None:
            (x0, y0), k = w.where(0, 0), w.numbers.index(p.plane)
            v = points.root(np.asarray(w.planes[k][max(p.y - y0 - half, 0):p.y - y0 + half + 1, max(p.x - x0 - half, 0):p.x - x0 + half + 1], np.float32)) - points.root(0)
            shot = pad(v, min(p.y - y0, half), min(p.x - x0, half))
            shot = shot * old.mean((0, 1)) / np.maximum(shot.mean((0, 1)), 1e-6)       # each colour as bright as the old picture has it there
        three = np.concatenate([old, new, shot], 1)
        return np.uint8(np.clip(three * (255 / max(float(np.percentile(three, 99.8)), 1) if self._old.light else 1), 0, 255))

    def save(self, file, most=24, times=4):
        """The first `most` of .all as rows on a PNG under a new name: old, new, .plane; with the place, the colour, both heights and what the planes say. At an open light that plane is mostly out of focus."""
        closed.refuse(file)
        some = self.all[:most]
        if not some:
            raise ValueError('nothing fell and nothing was added: there is nothing to draw')
        rows = []
        for k, p in enumerate(some):
            a = np.pad(self.crop(k).repeat(times, 0).repeat(times, 1), ((18, 4), (0, 6), (0, 0)))
            words = f'{k}: {p.x},{p.y} {p.colour} {p.before:g} > {p.after:g}' + (f'  plane {p.plane}' + ', blurred?' * (p.says == OPEN) if p.plane is not None else '  no plane') + (f'  {p.long} px long' if p.long else '') + f'  {SHORT[p.says]}'
            cv2.putText(a, words, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
            rows.append(np.ascontiguousarray(a))
        rows += [rows[0] * 0] * (-len(rows) % 3)
        from .detail import save_png
        return save_png(np.concatenate([np.concatenate(rows[k:k + 3], 1) for k in range(0, len(rows), 3)]), pathlib.Path(file))

    def __iter__(self):
        return iter(self.all)

    def __len__(self):
        return len(self.all)

    def __repr__(self):
        if not self.moved:
            return f'Not one pixel moved: nothing fell and nothing was added. {self.floor}'
        n = self.counts
        down = sum(p.after < p.before for p in self.all)
        out = [f'{self.moved:,} px moved. {down} small lights and lines fell there, and {len(self) - down} were added.']
        one = lambda p: (f'  {p.x}, {p.y} {p.colour}: {p.before:g} to {p.after:g}' + (f', plane {p.plane}' if p.plane is not None else '') + (f', {p.long} px long' if p.long else ''))

        def tell(says, words, most, fell=None):
            some = [p for p in self.all if p.says == says and fell in (None, p.after < p.before)]
            if some:
                out.extend([f'{len(some)} {words}', *map(one, some[:most])] + [f'  and {len(some) - most} more'] * (len(some) > most > 0))
        tell(REAL, 'FELL AND ARE REAL: a plane shows them. Look at each before the new picture takes the old one\'s place:', 20)
        tell(FALSE, 'WERE ADDED AND ARE FALSE: the planes are with the old picture:', 20)
        tell(OPEN, 'FELL, AND THE SHOTS DO NOT SETTLE IT. Look, .save(\'file.png\') draws them; the plane named here only has something of that shape, and is mostly out of focus:', 12, True)
        tell(OPEN, 'were added, and the shots do not settle it. The largest:', 4, False)
        tell(NOBODY, 'LIE WHERE NO SHOT IS KEPT: nobody can say, and that is no yes. A window there would settle them. The largest:', 8)
        if n[BLUR] or n[TRUE]:
            out.append(f'For the new picture speak {n[BLUR]} that fell and are blur, and {n[TRUE]} that were added and are real.')
        return '\n'.join([*out, self.floor])


@call
def fallen(old, new, shots=None, *, merges=None, least=None, corner=None):
    """Names each small light that fell or was added, and which side the shots take.

    When: The new picture is better where I mended it. Did it lose a speck, a sparkle or a hair somewhere on the way?
        On real mends it leaves eight or nine of ten lights open, and of lights one or two px wide that a change smears it misses about one in a hundred.
    Changes: nothing. Only `.save('file.png')` writes a file, and refuses a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: did a speck fall out, a sparkle that is gone in the new version, small lights lost between two versions, which specks are dimmer than before, compare two finished
        files for lost points, did my change take anything away, did my change draw something false
    Arguments:
        old (a picture): the one that counts so far: what through gave, a finished file, an array of 8 or 16 bits [y, x, red green blue], or a merge of a window, what fold gave.
        new (a picture): the one that shall take its place, of the same kind, size and place. Another size is refused.
        shots (a window, or a list of them): kept windows that hold the places. Their planes say which of the two pictures is right at a light. Without them every light is named,
            and of each the answer is that nobody can say. A merge needs the window that it is of.
        merges ((before, after)): for finished pictures: the two merges under them, over the place of the window: what fold(w, inside=...) gave, which knows both, or two lights. With a list of
            windows a list of these; or the two photographs, stack(its master) each. A bare shot is of their kind and not of a finish: without them only a thing that a plane
            shows by itself has an answer, and nothing is called false or blur.
        least (steps of 255): how high a light must stand over what is round it to be asked, 6 without it. Of a merge it is steps of the root of the light, and 0.5.
        corner (x, y): of files and arrays: the address of their first pixel in the full-size upright photograph, where that is not 0, 0. What through gave knows its own.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=128, store=m.store)
        old = w.whole
        new = old.copy()
        new[40:60, 40:60] = numpy.median(new[36:64, 36:64], (0, 1))      # wiped by hand
        found = fallen(old, new, shots=w)
        print(found)
        w.whole
    Gives: an answer that prints itself. Each light has .says, one of six: "fell and is real", "added and is false", "the shots do not settle it", "no shot is kept here, nobody can say", "fell and is
        blur", "added and is real". `.against` has the first two, `.unsettled`, `.unseen` and `.good` the rest, `.all` every one, `.counts` how many. Each has .x, .y, .colour, .before and .after, how high it
        stood and stands over what is round it, .plane, the one that the answer rests on, .shot, how high a thing of that shape stands there in steps of the root of the light or None, and .long, the length of a line in px.
        .small says that a light was found by its brightest px alone, for its mean stands too low or hardly fell: then .before, .after and .shot are heights of that px over the middle of the ring. Of every
        other light, also of one of 1 or 2 px, the three are of the mean. Fell and is real is said of the place and its plane: look at
        .plane before you lay the old light back, for what stood there may have been a hot px over a small light of another depth.
        At an open light .plane is no such plane: it has something of that shape, and is mostly out of focus. On a sheet of a real case 17 of 24 showed a ring or fog there, so judge by the first two pictures.
        `.crop(k)` is old, new and that plane side by side, `.save('file.png')` draws the first 24. `.floor` says what was asked and what this cannot see, and stands under every print.
        How it judges: a plane shows the light as a thing of its own, in its shape, gone ten planes away: real. Else the 13 px round it, in its colour, are held against every plane, once from each picture. Where the
        best plane is .85 alike with one of them, and by .06 more than with the other, it is on that side, if it has the light too, half as high, or on the other side has not. Only planes are asked that
        have half of the drawing there that the sharpest one has: one that is out of focus is alike with every smear.
        And nothing is called false that any plane at all shows, half as high and .6 alike round it.
        Every colour is asked by itself: a green speck beside a red band is not the brightest thing there, and a search of the brightest colour does not see it.
        A light is the mean within 1.3 px less that of the ring from 2.8 to 5.6 px. It fell where the best within 1 px keeps under four fifths. A line is asked with
        a ruler of 13 px in twelve directions, against what lies on both sides of it.
    Costs: both pictures are read, and with shots= every plane of each window twice, for what fell and for what was added. Only where a pixel moved by over a step anything is asked. No card.
    Cannot: see a light under 6 steps, or one that was broad and is dimmer. Those 6 are of the mean within 1.3 px over its ring; of a light of 7 px or fewer its brightest px is asked too, from 12 steps on. Settle most of them. On one beetle, with the merges given, 973 lights fell at 195 mends: 38 were called
        real, 164 blur, 771 open, and two of three specks that a review had found were among the open ones. Of the six called real by what lies round them the eye took three. So where much
        depends on it, look at those that are called real, and at the open ones too. See the shoulder of a brighter light, which is no top of its own: one that went from 39 to 6 was not named in that colour. Of round spots 2 to 3 px wide, planted on plain skin, it named 20 of 24 of 20 steps, and half of those of 10 to 15; in the midst of other
        drawing under half of 20 steps, and one in eight of 10. It misses a loss where a brighter thing came to stand within 1 px, and where many small losses each stay over four fifths.
        Know a light that moved by 2 px: it fell, and was added.
        Tell a change from grain. Two draws of the grain of a merge of three planes, laid on one merge with nothing else changed: 56,301 lights were named on one beetle and 90,195 on another, and 1,903 and
        5,414 of them were called real, as fallen or as added. On the first the shots do hold 1,720 of those 1,903: they stand so low that grain alone takes them under four fifths. So do not ask it of two merges that
        differ by grain alone, and where the new merge has fewer planes than the old one, look for such names among the low ones.
        See a hard edge. Of finished pictures: where the finish held its own px the shot has them too, and this call sees no fault there. The print of t.lay(...) names those places.
        Say which picture is better: nearer does, place by place.
    Near: through, lost, judge, foreign, seam, fold
    """
    windows = [] if shots is None else list(shots) if isinstance(shots, (list, tuple)) else [shots]
    first = windows[0] if windows else None
    a, b = _Picture(old, first, corner), _Picture(new, first, corner)
    if a.light != b.light:
        raise ValueError('one is a finished picture and the other the light of a merge: give two of one kind')
    if a.a.shape[:2] != b.a.shape[:2] or tuple(a.corner) != tuple(b.corner):
        raise ValueError(f'the two are not of one size and place: {a.a.shape[1]} x {a.a.shape[0]} px from {tuple(a.corner)} on, and {b.a.shape[1]} x {b.a.shape[0]} from {tuple(b.corner)}')
    if least is None:
        least = points.LEAST if a.light else LEAST
    if not least > 0:
        raise ValueError(f'least={least!r} is how high a light must stand to be asked, over 0')
    if merges is not None and (a.light or not windows):
        raise ValueError('merges= are the merges under two finished pictures, with the shots that shall judge, shots=w; two merges are held against the shots as they are')
    return Fallen(a, b, windows, float(least), points.FELL, _light_of(merges, windows))

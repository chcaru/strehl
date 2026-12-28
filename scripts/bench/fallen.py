"""fallen: every small light and every short line that stands lower in the new picture than in the old one, one colour at a time."""
import pathlib

import cv2
import numpy as np

from . import closed, points
from . import photograph as ph
from .help import call

STEP = 257.                     # 16 bits of a finished picture in steps of 255
MOVED, LOW = 1., .25            # steps, and steps of the root of a merge's light, by which a pixel has to move to be asked about
LEAST = 6.                      # steps: a lower light is not asked
RIM = 16                        # pixels round what moved, for the ring and the lines
LONG, ALONG = 13, 8             # pixels: the ruler that is laid along a line, and the shortest fallen piece that is told as one
SAME = 4                        # pixels: two colours of one light are one thing
CROP = 20                       # pixels to each side in a crop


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


class Fallen:
    """The small lights and short lines that fell, and where. `sure`: those that the shots show as things of their own, the largest loss first: look at these before
    you put the new picture in the old one's place. `rest`: the others, first those that some plane holds something of, then those that none does: a piece of a ring round a
    blurred glint, grain, a glow that went, or a thing all the same. `all`: both. Each has .x, .y, .colour, .before, .after, .plane, .shot, .sure and .long, how many px a line has, 0 for a point: help('fallen').
    `moved`: how many px moved at all. `unseen`: how many lie in no window that was given. `crop(k)`: old, new and the sharpest plane of .all[k] side by side.
    `save('file.png')` draws them."""

    def __init__(self, old, new, windows, least, share):
        self._old, self._new, self._windows = old, new, windows
        found, self.moved, self._asked = self._search(old, new, least, share)
        told = {}
        for w in windows:
            (x0, y0), (h, wide), e = w.where(0, 0), w.shape, points.HALF
            mine = [q for q, (x, y, *_) in enumerate(found) if q not in told and x0 + e <= x < x0 + wide - e and y0 + e <= y < y0 + h - e]
            patch = lambda i, j, c: points.patch(old.cut(np.s_[max(i + y0 - old.corner[1] - 32, 0):i + y0 - old.corner[1] + 33, max(j + x0 - old.corner[0] - 32, 0):j + x0 - old.corner[0] + 33])[..., c],
                                                 min(i + y0 - old.corner[1], 32), min(j + x0 - old.corner[0], 32))
            at = [(found[q][1] - y0, found[q][0] - x0, found[q][2]) for q in mine]
            for q, one in zip(mine, points.asked(w, at, patch, [bool(found[q][5]) for q in mine])):
                told[q] = one and (w, *one)
        self.unseen, sure, rest, self._of = len(found) - len(told), [], [], {}
        for q, (x, y, c, before, after, long, around) in enumerate(found):
            one, plane, shot, itself = told.get(q), None, None, False
            if one:
                w, k, high, itself = one
                plane, shot = w.numbers[k], round(high, 2)
                itself = itself and around <= before                            # where a higher one stands beside it now, that is the thing and this was its ring
                if old.light and not long:                                      # one measure for both: the new merge may hold what the shot holds, and a glow went
                    itself = itself and after < points.DIMMED * high and .7 < high / before < 1.5
            light = points.Light(x, y, points.COLOURS[c], round(before, 1 if not old.light else 2), round(after, 1 if not old.light else 2), plane, shot, bool(itself), long)
            self._of[light] = one and one[0]
            (sure if itself else rest).append(light)
        beside = lambda p: p.plane is not None and any(np.hypot(p.x - s.x, p.y - s.y) <= SAME for s in sure)
        more = [p for p in rest if beside(p)]                                   # another colour of the same thing
        rest = [p for p in rest if p not in more]
        self.sure = sorted(sure + [p._replace(sure=True) for p in more], key=lambda p: p.after - p.before)
        self._of |= {p._replace(sure=True): self._of[p] for p in more}
        self.rest = sorted(rest, key=lambda p: p.plane is None)                 # and in each the largest loss first, as they were found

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
                    sharp = points.height(b)
                    for i, j, c in here.tolist():
                        if not over[i, j, c]:
                            s = np.s_[max(i - 3, 0):i + 4, max(j - 3, 0):j + 4, c]
                            found.append((j + at[1].start + old.corner[0], i + at[0].start + old.corner[1], c, float(was[i, j, c]), float(now[i, j, c]), 0, float(sharp[s].max())))
                    found += [(j + at[1].start + old.corner[0], i + at[0].start + old.corner[1], c, u, v, long, 0.) for i, j, c, u, v, long in lines]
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
        return self.sure + self.rest

    def crop(self, k, half=CROP):
        """Old, new and the sharpest plane of the kth of .all side by side, 8 bits, `half` px to each side; the plane is black where no window holds it."""
        p = self.all[k]
        i, j = p.y - self._old.corner[1], p.x - self._old.corner[0]
        pad = lambda v, i, j: np.stack([points.patch(v[..., c], i, j, half) for c in range(3)], 2)
        old, new = (pad(v.cut(np.s_[max(i - half, 0):i + half + 1, max(j - half, 0):j + half + 1]), min(i, half), min(j, half)) for v in (self._old, self._new))
        w, shot = self._of[p], np.zeros_like(old)
        if w is not None:
            (x0, y0), k = w.where(0, 0), w.numbers.index(p.plane)
            v = points.root(np.asarray(w.planes[k][max(p.y - y0 - half, 0):p.y - y0 + half + 1, max(p.x - x0 - half, 0):p.x - x0 + half + 1], np.float32)) - points.root(0)
            shot = pad(v, min(p.y - y0, half), min(p.x - x0, half))
            shot = shot * old.mean((0, 1)) / np.maximum(shot.mean((0, 1)), 1e-6)       # each colour as bright as the old picture has it there
        three = np.concatenate([old, new, shot], 1)
        return np.uint8(np.clip(three * (255 / max(float(np.percentile(three, 99.8)), 1) if self._old.light else 1), 0, 255))

    def save(self, file, most=24, times=4):
        """The first `most` of .all as rows on a PNG under a new name: old, new, the sharpest plane; with the place, the colour and the three heights."""
        closed.refuse(file)
        some = self.all[:most]
        if not some:
            raise ValueError('nothing fell, and there is nothing to draw')
        rows = []
        for k, p in enumerate(some):
            a = np.pad(self.crop(k).repeat(times, 0).repeat(times, 1), ((18, 4), (0, 6), (0, 0)))
            words = f'{k}: {p.x},{p.y} {p.colour} {p.before:g} > {p.after:g}' + (f'  plane {p.plane}' if p.plane is not None else '  no plane') + (f'  {p.long} px long' if p.long else '') + ('' if p.sure else '  ?')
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
            return 'Not one pixel moved: nothing fell.'
        unit = 'in steps of the root of the light' if self._old.light else 'in steps of 255'
        out = [f'{self.moved:,} px moved. Of {self._asked:,} small lights in them, each colour by itself, and the lines beside them, {len(self)} fell to under four fifths, {unit}.']
        one = lambda p: (f'  {p.x}, {p.y} {p.colour}: {p.before:g} to {p.after:g}' + (f', sharpest in plane {p.plane}' if p.plane is not None else '') + (f', {p.long} px long' if p.long else ''))
        if self.sure:
            out += [f'{len(self.sure)} of them the planes show as things of their own. Look at each before the new picture takes the old one\'s place:', *map(one, self.sure[:20])]
            out += [f'  and {len(self.sure) - 20} more, in .sure'] * (len(self.sure) > 20)
        some = [p for p in self.rest if p.plane is not None]
        if some:
            out += [f'{len(some)} more: some plane holds something like it there, a thing or a piece of a ring round a blurred glint. Look, .save(\'file.png\') draws them in this order:', *map(one, some[:20])]
            out += [f'  and {len(some) - 20} more, in .rest'] * (len(some) > 20)
        if len(self.rest) > len(some):
            out += [f'{len(self.rest) - len(some)} that no plane shows, last in .rest: mostly pieces of a smear that went, or grain, and may be real all the same. The largest:', *map(one, self.rest[len(some):][:6])]
        if self.unseen:
            out.append(f'{self.unseen} lie in no window that was given: of those nothing is known but that they fell.')
        return '\n'.join(out)


@call
def fallen(old, new, shots=None, *, least=None, corner=None):
    """Names every small light and short line that fell between two pictures.

    When: The new picture is better where I mended it. Did it lose a speck, a sparkle or a hair somewhere on the way?
    Changes: nothing. Only `.save('file.png')` writes a file, and refuses a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: did a speck fall out, a sparkle that is gone in the new version, small lights lost between two versions, which specks are dimmer than before, compare two finished
        files for lost points, did my change take anything away
    Arguments:
        old (a picture): the one that counts so far: what through gave, a finished file, an array of 8 or 16 bits [y, x, red green blue], or a merge of a window, what fold gave.
        new (a picture): the one that shall take its place, of the same kind, size and place. Another size is refused.
        shots (a window, or a list of them): kept windows that hold the places. Their planes say which of the lights are things and which are pieces of a blurred glint. Without
            it every light is told, and none is sure. A merge needs the window that it is of.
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
    Gives: an answer that prints itself. `.sure` has the lights and lines that a plane shows as things of their own, the largest loss first; `.rest` the others, those that some plane holds something of first, `.all` both. Each
        has .x, .y, .colour, .before and .after, how high it stood and stands over what is round it, .plane, where it is sharpest, .shot, how high it stands there in steps of the root of the light, and .long, the
        length of a line in px, 0 for a point. `.crop(k)` is old, new and that plane side by side, `.save('file.png')` draws the first 24. `.unseen` counts those that no window holds.
        Every colour is asked by itself: a green speck beside a red band is not the brightest thing there, and a search of the brightest colour does not see it.
        A light is the mean within 1.3 px less that of the ring from 2.8 to 5.6 px. It fell where the best within 1 px keeps under four fifths. A line is asked with
        a ruler of 13 px in twelve directions, against what lies on both sides of it.
    Costs: both pictures are read, and with shots= every plane of each window once. Only where a pixel moved by over a step anything is asked. No card.
    Cannot: see a light under 6 steps, or one that was broad and is dimmer. Tell for certain a thing from a piece of a ring: `.rest` holds real specks too, so where much depends on it look
        at all. On one beetle, with 195 mends in it, 795 fell: 9 were sure, all things by eye; of the three specks that a review had found one was the first of those, one stood 65th and
        one 522nd. Of the 18 first in .rest none was a loss: smears that the mends had rightly taken. Between two pictures that differ less, 27 of 27 specks that a hand had found were
        named among 78. Of round spots 2 to 3 px wide, planted on plain skin, it named all of 20 steps, two of three of 10 to 15; in the midst of other drawing half of 20 steps, and fewer below. It is fooled UPWARDS, and names what is no loss, by a mend that takes away a smear, whose pieces are small lights too, and by a light that moved by 2 px.
        DOWNWARDS, and misses, where a brighter thing came to stand within 1 px of the lost one, and where many small losses each stay over four fifths.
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
    return Fallen(a, b, windows, float(least), points.FELL)

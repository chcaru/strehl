"""Lines 1 to 7, 11 and 12 of ../pass-lines-b.md, but for the eye, and Gate 0: the checks tried on the present finals and on plants, before a candidate exists.

    python -B checks.py gate scarab|beetle PLACE.npz NUMBERS.json [LOT]       LOT: 0, or 100 for the second lots
    python -B checks.py plants scarab PLACE.npz                               the masks and the three plants of the cards, as files beside this one, with their hashes
    python -B checks.py steps scarab PLACE.npz                                the must-fails that are new, or whose masks changed after Gate 0
    python -B checks.py light 2|4|all|none MIXED_FOLDER KEPT_FOLDER MERGE.tiff  line 12, the light under W computed once more
    python -B checks.py same A.npy B.npy                                      px that differ, over the whole picture
    python -B checks.py ask scarab|beetle PLACE.npz CANDIDATE.tif FINAL.tif E_PX W.npy

PLACE.npz is what open-scarab.py or open-beetle.py cut out: final, open, one and two, the sharp shots, all through one finish; hole; busy. x, y are of the file that the page names. Every picture here is in steps of 255.
A clean place is the same masks over the same pictures moved by (dx, dy): so each figure of a place is made as the candidate's is.
Said by the page, and here in numbers where the page has none: the calm light takes a blur of 12 and then of 24 px where the one of 6 reaches no px (as the reader's probe does). A place is skin where 98 px in 100 of A are over 4 steps. A band of the
seam speaks from 12 px on. A thing is in K where more than half of it lies in K grown by 3. The middle light of a patch is the median of each colour, and it is as far off as the colour that is farthest."""
import hashlib
import json
import pathlib
import sys

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
import bench                                                                    # noqa: E402
from bench import edges as E_                                                   # noqa: E402

g = lambda a, s: cv2.GaussianBlur(np.float32(a), (0, 0), s)                     # noqa: E731
disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)  # noqa: E731
grow = lambda m, r: cv2.dilate(np.uint8(m), disc(r)) > 0                        # noqa: E731
shrink = lambda m, r: cv2.erode(np.uint8(m), disc(r)) > 0                       # noqa: E731
LIGHTS = {'scarab': [(1962, 1867), (1958, 1873)], 'beetle': [(4513, 3260)]}     # of the file
KEPT = {'scarab': [(1975, 1867), (1964, 1890)], 'beetle': []}
REACH, FRAME = {'scarab': 3, 'beetle': 7}, {'scarab': 44, 'beetle': 0}          # A; x of the file less x of the cut's own frame
STEM = {'beetle': [(4475, 3202), (4479, 3202), (4481, 3214), (4478, 3222), (4476, 3230), (4469, 3233), (4467, 3227), (4471, 3220), (4473, 3213), (4474, 3207)]}      # drawn by hand on the final, of the file, before line 7 has run
HAIR = {'beetle': [(4446, 3207), (4450, 3208), (4454, 3210), (4460, 3211), (4464, 3213)]}      # T, a pale hair at the fibre's end: a line of 4 px drawn by hand on O, of the file; it stays covered, by choice
OUTLINE = {'scarab': [(1938, 1872), (1946, 1870), (1953, 1866), (1958, 1861), (1968, 1858), (1978, 1857), (1984, 1853), (1982, 1850), (1960, 1848), (1940, 1858)]}      # P, the crumb's foot and its shadow, drawn by hand
HELD = {(1921, 1832), (1919, 1836), (1944, 1883)}                               # of the ten other lights those that O itself holds at under .8 of the lower shot
BESIDE = pathlib.Path(__file__).resolve().parent


class Place:
    """The place of one fill: its masks, and the pictures as they lie under them."""

    def __init__(self, animal, file):
        z = np.load(file)
        self.animal, self.box = animal, z['box'].tolist()
        self.sixteen = {k: z[k] for k in ('final', 'open')}
        self.final, self.open, self.one, self.two = (np.float32(z[k]) / 257 for k in ('final', 'open', 'one', 'two'))
        self.H, self.busy, self.moved = z['hole'], z['busy'], (0, 0)
        h, w = self.H.shape
        self.Y, self.X = np.mgrid[:h, :w]
        self.lights, self.kept = ([(x - FRAME[animal] - self.box[0], y - self.box[1]) for x, y in some[animal]] for some in (LIGHTS, KEPT))
        self.A = cv2.distanceTransform(np.uint8(~self.H), cv2.DIST_L2, 5) <= REACH[animal]
        self.its, self.margin = np.nonzero(self.A), np.nonzero(grow(self.A, 30))
        self.discs = self.round(5)
        if animal == 'scarab':
            self.K = self.H & (cv2.medianBlur(self.open - self.final, 3).min(-1) >= 25) & ~self.discs
            self.thing = self.open
        else:
            self.K = self.H & (np.min([v[..., :2].min(-1) - v[..., 2] for v in (self.one, self.two)], 0) >= 40)
            self.thing = (self.one + self.two) / 2
        self.P = np.zeros((h, w), bool)
        if OUTLINE.get(animal):
            self.P = (cv2.fillPoly(np.zeros((h, w), np.uint8), [np.int32(OUTLINE[animal]) - (FRAME[animal] + self.box[0], self.box[1])], 1) > 0) & ~self.discs
        self.K3, self.K5 = (grow(self.K, 3) | grow(self.P, 3)) & ~(self.discs & self.P.any()), grow(self.K, 5) & ~self.discs
        self.T = np.zeros((h, w), bool)
        if HAIR.get(animal):
            self.T = (cv2.polylines(np.zeros((h, w), np.uint8), [np.int32(HAIR[animal]) - (FRAME[animal] + self.box[0], self.box[1])], False, 1, 4) > 0) & self.A
        self.E = self.edge(2)
        self.R = np.clip(np.ceil(cv2.distanceTransform(np.pad(np.uint8(self.A), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]) / 4, 0, 1)      # how much of the new light a px takes: a quarter, a half, three quarters, all
        self.stem = None
        if STEM.get(animal):
            self.stem = cv2.fillPoly(np.zeros((h, w), np.uint8), [np.int32(STEM[animal]) - (FRAME[animal] + self.box[0], self.box[1])], 1) > 0

    def round(self, r):
        return np.min([np.hypot(self.X - x, self.Y - y) for x, y in self.lights], 0) <= r

    def edge(self, px):
        """What stays covered, from 0 to 1: K, with T and P, grown by px, less 4 px round each light, with a soft edge of 1.5 that is led to 0 within 3 px of a light."""
        soft = g(grow(self.K | self.T | self.P, px) & ~self.round(4), 1.5)
        far = np.min([np.hypot(self.X - x, self.Y - y) for x, y in self.lights], 0)
        return np.where(soft < 1 / 64, 0, soft) * np.clip((far - 3) / 2, 0, 1)

    def at(self, dx, dy):
        """The same masks over the pictures of a place dx, dy away."""
        p = object.__new__(Place)
        p.__dict__.update(self.__dict__)
        for k in ('final', 'open', 'one', 'two', 'busy'):
            setattr(p, k, np.roll(getattr(self, k), (-dy, -dx), (0, 1)))
        p.moved = dx, dy
        return p

    def clean(self, dx, dy):
        (i, j), (h, w) = self.margin, self.H.shape
        if min(i.min() + dy, j.min() + dx) < 0 or i.max() + dy >= h or j.max() + dx >= w:
            return False
        i, j = self.its
        return not (self.busy | self.A)[i + dy, j + dx].any() and (self.final[i + dy, j + dx].max(-1) > 4).mean() >= .98 and self.one[i + dy, j + dx].any(-1).mean() > .9

    def places(self, seed, many, near, far, ok=lambda p: True):
        lot, out = np.random.default_rng(seed), []
        for _ in range(40000):
            dx, dy = (int(v) for v in lot.integers(-far, far + 1, 2))
            if near <= np.hypot(dx, dy) <= far and self.clean(dx, dy) and all(np.hypot(dx - a, dy - b) >= 20 for a, b in (q.moved for q in out)):
                p = self.at(dx, dy)
                if ok(p):
                    out.append(p)
                    if len(out) == many:
                        return out
        raise RuntimeError(f'only {len(out)} of {many} places with seed {seed}')


def calm(v, A):
    """The light round it carried in from px that are not in A."""
    out, keep = None, np.float32(~A)
    for s in (6, 12, 24):
        far = g(keep, s)
        got = g(v * keep[..., None], s) / np.maximum(far, 1e-6)[..., None]
        out = got if out is None else np.where((last < .02)[..., None], got, out)
        last = far if s == 6 else np.where(last < .02, far, last)
    return out


# ---- the lines: each gives (met or not, its numbers) ------------------------

def high(v, x, y, c):
    """`high` of finished.py, at any px: the brightest px within 3 over the middle one of the ring at 7 to 11 px."""
    a = v[y - 12:y + 13, x - 12:x + 13, c]
    d = np.hypot(*np.mgrid[-12:13, -12:13])
    return float(a[d <= 3].max() - np.median(a[(d >= 7) & (d <= 11)]))


def line_1(p, c16):
    n = int(((c16 != p.sixteen['final']).any(-1) & ~p.A).sum())
    return n == 0, dict(px_outside_A=n)


def small_lights(p):
    """Every light in A that stands 20 steps or more in both shots and does not touch K, less the two and the two that the final keeps."""
    out = []
    for c in range(3):
        top = (p.one[..., c] == cv2.dilate(p.one[..., c], np.ones((7, 7), np.uint8))) & p.A & ~p.discs
        for y, x in np.argwhere(top).tolist():
            if min(high(p.one, x, y, c), high(p.two, x, y, c)) >= 20 and not p.K[y - 3:y + 4, x - 3:x + 4][np.hypot(*np.mgrid[-3:4, -3:4]) <= 3].any() and all(np.hypot(x - a, y - b) > 4 for a, b in p.kept):
                out.append((x, y, c))
    return out


def line_2(p, c, c16=None, w16=None, E=None):
    if p.animal != 'scarab':
        return True, 'not asked'
    told, ok = {}, True
    for x, y in p.lights:
        for k in range(3):
            shots = [high(v, x, y, k) for v in (p.one, p.two)]
            if k == 1 or min(shots) >= 20:
                share = high(c, x, y, k) / max(min(shots), 1e-3)
                told[f'{x + p.box[0] + 44},{y + p.box[1]} {"rgb"[k]}'] = round(share, 2)
                ok &= share >= .8
    if c16 is not None:
        off = int(((c16 != (p.sixteen['open'] if w16 is None else w16)).any(-1) & p.round(3)).sum())
        told['px within 3 that are not that picture'], ok = off, ok and not off
    E = p.E if E is None else E
    for x, y, k in small_lights(p):
        name, at = f'also {x + p.box[0] + 44},{y + p.box[1]} {"rgb"[k]}', (x + p.box[0] + 44, y + p.box[1])
        of_O, of_shot = high(c, x, y, k) / high(p.open, x, y, k), high(c, x, y, k) / min(high(p.one, x, y, k), high(p.two, x, y, k))
        if E[y, x] > 0:
            told[name] = f'under E, not asked ({of_O:.2f} of O)'
            continue
        told[name] = [round(of_O, 3), round(of_shot, 3)] + ['told'] * (at in HELD)
        ok &= of_O >= .9 and (at in HELD or of_shot >= .8)
    for x, y in p.kept:
        share = high(c, x, y, 1) / high(p.final, x, y, 1)
        told[f'kept {x + p.box[0] + 44},{y + p.box[1]}'] = round(share, 2)
        ok &= .9 <= share <= 1.1
    return bool(ok), told


def line_3(p, c):
    if p.animal == 'scarab':
        left = np.abs(c - p.open).sum(-1) < np.abs(c - p.final).sum(-1)
    else:
        left = c[..., :2].min(-1) - c[..., 2] >= 20
    share, q = 100 * float(left[p.K].mean()), calm(p.final, p.A)
    t = (p.thing - q)[p.K5]
    ghost = float((t * (c - q)[p.K5]).sum() / (t * t).sum())
    told = dict(of_100=round(share, 1), ghost=round(ghost, 3))
    if p.T.any():
        on = p.T & (p.open[..., 1] - q[..., 1] >= 15)
        told |= dict(hair_px=int(on.sum()), hair_of_100=round(100 * float((np.abs(c - p.open).sum(-1) < np.abs(c - q).sum(-1))[on].mean()), 1))
    if p.P.any():
        on = p.P & (np.abs(p.open - p.final).max(-1) >= 15)
        told |= dict(foot_px=int(on.sum()), foot_of_100=round(100 * float((np.abs(c - p.open).sum(-1) < np.abs(c - p.final).sum(-1))[on].mean()), 1))
    return share <= 2 and abs(ghost) <= .05 and told.get('hair_of_100', 0) <= 2 and told.get('foot_of_100', 0) <= 2, told


def _search(new, old, refs, moved):
    cut = lambda v: (lambda at: v[at])                                          # noqa: E731
    return E_.search(cut(new), cut(old), [cut(r) for r in refs], moved)[0]


def _box(p):
    i, j = np.nonzero(p.A)
    return np.s_[max(i.min() - 60, 0):i.max() + 61, max(j.min() - 60, 0):j.max() + 61]


def named_4(p, c):
    b = _box(p)
    return sum(len(_search(c[b], p.final[b], [r[b] for r in refs], p.A[b])) for refs in ([p.one], [p.one, p.two]))


def failing_5(p, c):
    """Sides of new chains against the final alone that are not excused: the longest chain of them, and how many sides there were."""
    b = _box(p)
    new, old = c[b], p.final[b]
    chains = _search(new, old, [old], p.A[b])
    if not chains:
        return 0, 0
    s = np.concatenate([q[0] for q in chains])
    given = [p.open[b]] if p.animal == 'scarab' else [p.one[b], p.two[b]]
    far = cv2.distanceTransform(np.uint8(~(p.K | p.P)[b]), cv2.DIST_L2, 5)
    place = p.discs[b] | (far >= 4)
    ok = np.zeros(len(s), bool)
    for down, axis in ((0, 1), (1, 0)):
        on = s[:, 2] == down
        i, j = s[on, 0], s[on, 1]
        (up, low), a = E_.reach([old])[down], np.diff(new, axis=axis)
        over = np.stack([(a - up)[i, j], (-a - low)[i, j]], 1)                  # by direction and colour
        k = over.reshape(len(i), 6).argmax(1)
        steps = np.ones(len(i), bool)
        for v in given:
            u, d = E_.reach([v])[down]
            steps &= np.stack([u[i, j], d[i, j]], 1).reshape(len(i), 6)[np.arange(len(i)), k] >= 10
        ok[on] = steps & (place[i, j] | place[i + down, j + 1 - down])
    left = s[~ok]
    size = E_.chained(left, new.shape[1])[1]
    return int(size.max(initial=0)), len(s)


def line_4(p, c):
    u8 = lambda v: np.uint8(np.clip(v, 0, 255) + .5)                            # noqa: E731
    b = _box(p)
    a, n, one, two = (u8(v[b]) for v in (p.final, c, p.one, p.two))
    e = bench.new_edges(a, n, one, planes=[one, two], inside=np.uint8(p.A[b]))
    seen, laid = sum(q.found for q in e.hidden), len(e.hidden)
    mine, was = ([q for refs in ([one], [one, two]) for q in _search(np.float32(v), np.float32(one), [np.float32(r) for r in refs], p.A[b])] for v in (n, a))
    more = 0
    for s, step in mine:
        y, x, _ = s[step.argmax()]
        more += not any(np.hypot(q[:, 0] - y, q[:, 1] - x).min() <= 2 and len(s) <= len(q) for q, _ in was)
    return e.count == 0 and not more and laid >= 10 and seen >= .8 * laid, dict(edges=e.count, more_than_the_final=more, sight=f'{seen} of {laid}', at=[(int(q.x + b[1].start + p.box[0] + FRAME[p.animal]), int(q.y + b[0].start + p.box[1]), q.sides) for q in list(e)[:6]])


def line_5(p, c):
    b = _box(p)
    a, n = (np.uint8(np.clip(v[b], 0, 255) + .5) for v in (p.final, c))
    e = bench.new_edges(a, n, a, inside=np.uint8(p.A[b]))
    seen, laid = sum(q.found for q in e.hidden), len(e.hidden)
    longest, sides = failing_5(p, c)
    return longest < 8 and laid >= 10 and seen >= .8 * laid, dict(edges=e.count, sides=sides, longest_that_fails=longest, sight=f'{seen} of {laid}')


def things(p, c):
    """Line 7: [(px, in K or not, mask)], each over 12 steps lighter or darker than its reference has within 2 px."""
    v, q = g(c, 1.5), calm(p.final, p.A)
    refs = [g(r, 1.5) for r in (p.one, p.two, *([p.open] if p.animal == 'scarab' else []))]
    k3 = p.K3[..., None]
    top = np.where(k3, cv2.dilate(q, disc(2)), np.max([cv2.dilate(r, disc(2)) for r in refs], 0))
    low = np.where(k3, cv2.erode(q, disc(2)), np.min([cv2.erode(r, disc(2)) for r in refs], 0))
    out = []
    for dark, bad in enumerate((v - top > 12, low - v > 12)):
        for k in range(3):
            n, lab, box, _ = cv2.connectedComponentsWithStats(np.uint8(bad[..., k] & p.A), connectivity=8)
            out += [(int(box[m, 4]), bool(p.K3[lab == m].mean() > .5), bool(dark), lab == m) for m in range(1, n) if box[m, 4] >= 12]
    return out


def split_7(some):
    size = [q[0] for q in some if q[1]]
    return dict(in_K=len(size), largest_in_K=max(size, default=0), beside_K=len(some) - len(size), largest_beside=max((q[0] for q in some if not q[1]), default=0))


def line_7(p, c):
    """Beside K and P alone. Inside them the line was struck after Gate 0, and what it says there is told and carries no weight."""
    n = split_7(things(p, c))
    return not n['beside_K'], n


def seam(p, c, E=None):
    worst = 0
    for m in (p.K, (p.E if E is None else E) > .5, p.H, p.A):
        d = np.where(m, -cv2.distanceTransform(np.uint8(m), cv2.DIST_L2, 5) + .5, cv2.distanceTransform(np.uint8(~m), cv2.DIST_L2, 5) - .5)
        y, x = np.argwhere(m).mean(0)
        turn = ((np.arctan2(p.Y - y, p.X - x) / 2 / np.pi % 1) * 4).astype(int)
        for a in range(4):
            bands = [c[q].mean(0) if (q := (turn == a) & (d >= 3 * k) & (d < 3 * k + 3) & ~p.round(6)).sum() >= 12 else np.full(3, np.nan) for k in range(-4, 4)]
            step = np.abs(np.diff(bands, axis=0))
            worst = max(worst, float(np.nanmax(step)) if np.isfinite(step).any() else 0)
    return worst


def grain(p, c, E=None):
    v = c[..., 1] - g(c[..., 1], 2)
    inner = shrink((p.E if E is None else E) > .5, 3)
    return float(v[inner].std() / v[grow(p.A, 30) & ~grow(p.A, 10)].std()) if inner.sum() >= 30 else float('nan')


def line_11(p, w, final=None, A=None):
    """The new look against the final outside A: nowhere over 3 steps off, and in the ring of 10 px at most 1 px in 100 over 1 step."""
    final, A = p.final if final is None else final, p.A if A is None else A
    by, far = np.abs(w - final).max(-1), cv2.distanceTransform(np.uint8(~A), cv2.DIST_L2, 5)
    out, ring = np.where(A, 0, by), (far > 0) & (far <= 10)
    y, x = np.unravel_index(out.argmax(), out.shape)
    share = 100 * float((by[ring] > 1).mean())
    return bool(out.max() <= 3 and share <= 1), dict(most=round(float(out.max()), 2), at_px=(int(x), int(y)), ring_of_100=round(share, 2), last_over_1=round(float(far[out > 1].max(initial=0)), 1))


# ---- Gate 0 -----------------------------------------------------------------

def patches(p, shape, seed, many, low, top=999):
    """Pieces of skin of this shape, 100 to 250 px away, whose middle light is so far from the final's under it."""
    mid = np.median(p.final[shape], 0)
    off = lambda q: float(np.abs(np.median(q.final[shape], 0) - mid).max())     # noqa: E731
    return [(np.where(shape[..., None], q.final, p.final), q.moved, round(off(q), 1)) for q in p.places(seed, many, 100, 250, lambda q: low <= off(q) <= top)]


def gate(animal, file, to, lot=0):
    p, told, bars = Place(animal, file), {}, {}
    f, tell = p.final, lambda k, v: (told.__setitem__(k, v), print(f'{k}: {v}', flush=True))
    tell('px', {k: int((getattr(p, k) > .5).sum()) for k in ('H', 'A', 'K', 'E', 'discs', 'T', 'P')} | ({} if p.stem is None else {'stem': int(p.stem.sum()), 'stem in K grown by 3': int((p.stem & p.K3).sum())}))
    tell('masks', hashlib.sha256(b''.join(np.packbits(v).tobytes() for v in (p.H, p.A, p.K, p.E > .5, p.discs, p.T, p.P, p.R > .8, *([] if p.stem is None else [p.stem])))).hexdigest()[:16])
    hard = lambda m, v: np.where(m[..., None], v, f)                            # noqa: E731
    clean = p.places(44 + lot, 20, 100, 400)
    tell('clean places', [q.moved for q in clean])
    tell('the lights lie where R is 1, 3 px round each', bool((p.R[p.round(3)] == 1).all()))
    # line 7 at the clean places, then on the final
    at = [split_7(things(q, q.final)) for q in clean]
    bars['7: things in K'], bars['7: px in K'] = sorted(q['in_K'] for q in at)[-2], sorted(q['largest_in_K'] for q in at)[-2]
    tell('point 5, clean places with a thing beside K, of 20', sum(q['beside_K'] > 0 for q in at))
    tell('the bar of 7', [bars['7: things in K'], bars['7: px in K']])
    tell('its 20 values', [(q['in_K'], q['largest_in_K'], q['beside_K'], q['largest_beside']) for q in at])
    some = things(p, f)
    tell('point 3, line 7 on the final', [bool(v) if k == 0 else v for k, v in enumerate(line_7(p, f))])
    if animal == 'scarab':
        tell('point 3, a darker thing within 3 px of each light', [any(q[2] and np.hypot(*(np.argwhere(q[3]) - (y, x)).T).min() <= 3 for q in some) for x, y in p.lights])
    if p.stem is not None:
        cover = lambda q, c: float(np.any([t[3] for t in things(q, c)] or [np.zeros_like(p.H)], 0)[p.stem].mean())      # noqa: E731
        tell('point 3, share of the stem that is named', round(cover(p, f), 2))
        w, rows = g(grow(p.stem, 1), 1.5)[..., None], []
        for q in p.places(45 + lot, 10, 100, 400):
            c = [q.final * (1 - s * w) + f * s * w for s in (1, .5)]
            rows.append([round(cover(q, q.final), 2), *(round(cover(q, v), 2) for v in c), not line_7(q, c[0])[0], not line_7(q, c[1])[0]])
        tell('point 4, the stem planted: share named without it, with it, at half; line 7 missed with it, at half', rows)
        tell('point 4, named', [sum(r[1] >= .5 for r in rows), sum(r[2] >= .5 for r in rows)])
    # the other bars
    bars['9'] = sorted(seam(q, q.final) for q in clean)[-2]
    s = [grain(q, q.final) for q in clean]
    bars['10'] = [.7 * min(s), 1.4 * max(s)]
    tell('the 20 values of 9', sorted(round(seam(q, q.final), 1) for q in clean))
    tell('bars of 9 and 10', [round(bars['9'], 1), [round(v, 2) for v in bars['10']], 'the 20', [round(min(s), 2), round(max(s), 2)]])
    ring = grow(p.K, 4) & ~p.K
    tell('9: final, O, 8 steps in a ring of 4 px round K', [round(seam(p, v), 1) for v in (f, p.open, f + 8 * ring[..., None])])
    smooth = f * (1 - p.E[..., None]) + calm(f, p.A) * p.E[..., None]
    tell('10: final, the calm light on E', [round(grain(p, v), 2) for v in (f, smooth)])
    # lines 1 to 3
    c16 = p.sixteen['final'].copy()
    i, j = np.argwhere(~p.A)[0]
    c16[i, j, 0] ^= 1
    tell('1: final, one px by 1', [line_1(p, v) for v in (p.sixteen['final'], c16)])
    tell('2: final', line_2(p, f))
    tell('2: O', line_2(p, p.open, p.sixteen['open']))
    ghost = f + .1 * (p.thing - f) * p.K5[..., None]
    tell('3: final, O, shot on H, 1 in 10 of the thing', [line_3(p, v) for v in (f, p.open, hard(p.H, p.one), ghost)])
    tell('11: the final, O', [line_11(p, v) for v in (f, p.open)])
    # lines 4 and 5
    for name, v in {'nothing done': f, '5a: K back from the shot, hard': hard(p.K, p.one), '5b: 16 steps on K, hard': f + 16 * p.K[..., None], '5c: the ring of K, 2 px, from the shot': hard(p.K & ~shrink(p.K, 2), p.one), 'O': p.open}.items():
        tell(name, {'4': line_4(p, v), '5': line_5(p, v)})
    for name, shape, seed, many, lo, hi in (('6: H, 12 steps or more', p.H, 41, 3, 12, 999), ('6: K grown by 2, 12 or more', grow(p.K, 2), 41, 3, 12, 999), ('6: H, 6 to 10', p.H, 41, 1, 6, 10)):
        for v, moved, off in patches(p, shape, seed + lot, many, lo, hi):
            tell(f'{name}, {moved}, {off} off', {'4': line_4(p, v), '5': line_5(p, v), '9': round(seam(p, v), 1)})
    gen, missed = np.random.default_rng(43 + lot), []
    for k in range(40):
        rim = (p.K if k % 2 else p.H)
        i, j = np.argwhere(rim & ~shrink(rim, 1))[gen.integers((rim & ~shrink(rim, 1)).sum())]
        s = np.s_[i - 3:i + 3, j - 3:j + 4]
        up = 1 if f[s].max() <= 230 and (gen.integers(2) or f[s].min() < 25) else -1
        v = f.copy()
        v[s] += 25 * up
        n4, n5 = named_4(p, v), failing_5(p, v)[0]
        if not n4 and n5 < 8:
            missed.append((int(j + p.box[0] + FRAME[animal]), int(i + p.box[1]), 'K' if k % 2 else 'H', 25 * up))
    tell('5: of 40 blocks named by 4 or 5', [40 - len(missed), missed])
    pathlib.Path(to).write_text(json.dumps(dict(bars=bars, told=told), indent=1, default=str), 'utf-8')


def plants(animal, file):
    """The masks as they are used, and the coin, the ring and the leftover, cut to A and 24 px round it."""
    p = Place(animal, file)
    i, j = np.nonzero(p.A)
    s = np.s_[i.min() - 24:i.max() + 25, j.min() - 24:j.max() + 25]
    corner = [int(s[1].start + p.box[0] + FRAME[animal]), int(s[0].start + p.box[1])]
    E, f = p.E[..., None], p.final
    laid = g(shrink(p.K, 2), 1.5)[..., None]
    some = dict(coin=f + 16 * E, ring=f + 8 * (grow(p.E > .5, 4) & ~(p.E > .5))[..., None], leftover=np.where(p.A[..., None], p.open * (1 - laid) + f * laid, f))
    sixteen = lambda v: np.uint16(np.clip(np.rint(v * 257), 0, 65535))          # noqa: E731
    masks = dict(H=p.H, A=p.A, K=p.K, P=p.P, discs=p.discs, R=p.R, E2=p.E, E4=p.edge(4))
    np.savez_compressed(BESIDE / f'{animal}-masks.npz', corner=corner, **{k: v[s] for k, v in masks.items()})
    np.savez_compressed(BESIDE / f'{animal}-plants.npz', corner=corner, **{k: sixteen(v)[s] for k, v in some.items()})
    cv2.imwrite(str(BESIDE / f'{animal}-foot-and-shadow.png'), np.uint8(p.P[s]) * 255)
    print('corner', corner, 'px', {k: int((v > 0).sum()) for k, v in masks.items()}, 'P with E over 0 near the lights:', float(p.E[p.round(3)].max()))
    for k, v in (masks | {k: sixteen(v)[s] for k, v in some.items()}).items():
        print(k, hashlib.sha256(np.ascontiguousarray(v[s] if k in masks else v).tobytes()).hexdigest()[:16])
    for n in ('masks.npz', 'plants.npz', 'foot-and-shadow.png'):
        print(f'{animal}-{n}', hashlib.sha256((BESIDE / f'{animal}-{n}').read_bytes()).hexdigest())


def same_masks(p):
    """The masks are those that were committed before W, or it ends here."""
    with np.load(BESIDE / f'{p.animal}-masks.npz') as z:
        (x, y), (h, w) = z['corner'].tolist(), z['A'].shape
        x, y = x - FRAME[p.animal] - p.box[0], y - p.box[1]
        for k, v in dict(H=p.H, A=p.A, K=p.K, P=p.P, discs=p.discs, R=p.R, E2=p.E, E4=p.edge(4)).items():
            assert (z[k] == v[y:y + h, x:x + w]).all() and not (v > 0)[~grow(p.A, 24)].any(), f'the mask {k} is not the one that was committed'


def light(word, folder, kept, merge):
    """Line 12, for the scarab. It reads the kept light, the merge and the committed masks, and nothing of the maker of W but what it wrote."""
    import tifffile
    folder, kept = pathlib.Path(folder), pathlib.Path(kept)
    with np.load(BESIDE / 'scarab-masks.npz') as z:
        (x, y), A, E = z['corner'].tolist(), z['A'], dict(all=np.ones(z['A'].shape), none=np.zeros(z['A'].shape)).get(word)
        E = np.float64(z[f'E{word}'] if E is None else E)[..., None]
    name = json.loads((kept / 'told.json').read_text('utf-8'))['light']
    was, new = np.load(kept / name, mmap_mode='r'), np.load(folder / name, mmap_mode='r')
    x, y = x - FRAME['scarab'], y + 181                                         # the upright merge
    cut = np.s_[y:y + A.shape[0], x:x + A.shape[1]]
    m, k = (np.float64(v[cut]) for v in (np.rot90(tifffile.memmap(merge, mode='r'), 1), was))
    want, got = np.where(A[..., None], m * (1 - E) + k * E, k), np.float64(new[cut])

    def ask(got):
        by = np.abs(got - want).max(-1) / np.maximum(np.abs(want).max(-1), 1e-12)
        return int((got != k).any(-1)[~A].sum()), int((by > 1e-5).sum()), float(by.max())
    beyond = 0
    for i in range(0, len(was), 256):
        d = (np.asarray(was[i:i + 256]) != new[i:i + 256]).any(-1)
        a, b = max(y, i), min(y + A.shape[0], i + 256)
        if b > a:
            d[a - i:b - i, x:x + A.shape[1]] = False
        beyond += int(d.sum())
    a = ask(got)
    print(f'12, {word}: px outside A that are not the kept light {a[0] + beyond}; px that are off by over 1 in 100,000 {a[1]}, the most {a[2]:.2g}; {"met" if not (a[0] or a[1] or beyond) else "MISSED"}')
    for where in (A & (E[..., 0] == 0), A & (E[..., 0] > 0), ~A):
        if where.any():
            v, (i, j) = got.copy(), np.argwhere(where)[len(np.argwhere(where)) // 2]
            v[i, j] *= 1.01
            print('   must fail, one px by 1 in 100:', ask(v))
    print('the account: px drawn, as in the final', int((A & (E[..., 0] > 0)).sum()), '; chosen, the merge\'s own', int((A & (E[..., 0] == 0)).sum()))


def same(a, b):
    a, b = np.load(a, mmap_mode='r'), np.load(b, mmap_mode='r')
    off, most, at = 0, 0, None
    for i in range(0, len(a), 256):
        d = np.abs(np.int64(a[i:i + 256]) - np.int64(b[i:i + 256])).max(-1)
        off += int((d > 0).sum())
        if d.max() > most:
            most, at = int(d.max()), [int(v) for v in np.unravel_index(d.argmax(), d.shape)[::-1]]
            at[1] += i
    print(f'{a.shape} {a.dtype} and {b.shape} {b.dtype}: {off} px off, the most {most} at {at}')


def steps(animal, file):
    p = Place(animal, file)
    f, hard = p.final, lambda m, v: np.where(m[..., None], v, p.final)
    print('must pass, the final: 3', line_3(p, f), '4', line_4(p, f), '5', line_5(p, f))
    print('must fail, O: 3', line_3(p, p.open))
    for name, v in {'5a': hard(p.K, p.one), '5b': f + 16 * p.K[..., None], '5c': hard(p.K & ~shrink(p.K, 2), p.one)}.items():
        print('must fail', name, line_5(p, v), 'and line 4', line_4(p, v)[0])
    some = things(p, f)
    print('must fail, the final: 7', line_7(p, f), 'darker beside, within 3 px of each light:', [any(q[2] and not q[1] and np.hypot(*(np.argwhere(q[3]) - (y, x)).T).min() <= 3 for q in some) for x, y in p.lights])
    print('must fail, the final: 2', line_2(p, f))
    print('S1, line 2 of O', line_2(p, p.open), '\nS3, line 2 of O', line_2(p, p.open, E=p.edge(4)))


def ask(animal, file, candidate, final, px, w):
    import tifffile
    p = Place(animal, file)
    same_masks(p)
    x, y, w_, h = p.box
    cut = np.s_[y:y + h, x + FRAME[animal]:x + FRAME[animal] + w_]
    a, b = tifffile.imread(final), tifffile.imread(candidate)
    same, off = a.shape == b.shape, (a != b).any(-1)
    off[cut] &= ~p.A
    w16, frame = np.load(w, mmap_mode='r'), FRAME[animal]
    a = a[:w16.shape[0], frame:frame + w16.shape[1]]                              # the finished picture's own frame, less what lies beyond the photograph
    A = np.zeros(a.shape[:2], bool)
    A[y:y + h, x:x + w_] = p.A
    fit = line_11(p, np.float32(w16) / 257, np.float32(a) / 257, A)
    tags = [[(t.name, t.value if t.count < 99 else hashlib.sha256(bytes(t.value) if isinstance(t.value, (bytes, tuple)) else str(t.value).encode()).hexdigest()) for t in tifffile.TiffFile(n).pages[0].tags.values()
             if t.name in ('ImageWidth', 'ImageLength', 'BitsPerSample', 'InterColorProfile', 'SamplesPerPixel', 'PhotometricInterpretation')] for n in (final, candidate)]
    c16 = b[cut]
    c, E = np.float32(c16) / 257, p.edge(int(px))
    out = {'1': (not off.any() and tags[0] == tags[1] and same, dict(px_outside_A=int(off.sum()))), '2': line_2(p, c, c16, w16[y:y + h, x:x + w_], E), '3': line_3(p, c), '4': line_4(p, c), '5': line_5(p, c), '7': line_7(p, c), '11': fit}
    for k, (ok, v) in out.items():
        print(f'{k}: {"met" if ok else "MISSED"} {v}', flush=True)
    print(f'struck, told only: 9: {seam(p, c, E):.1f}, 10: {grain(p, c, E):.2f}')


if __name__ == '__main__':
    what, *rest = sys.argv[1:]
    gate(*rest[:3], *map(int, rest[3:])) if what == 'gate' else dict(plants=plants, steps=steps, light=light, same=same, ask=ask)[what](*rest)

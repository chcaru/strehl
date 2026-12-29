"""new_edges: hard edges that a changed picture has, and that neither the old picture nor the sharp shot has. The one judge of them in the bench.

The measure is that of the mends of the black jewel beetle, as their reader settled it: a side is a step between two neighbours of over STEP of 255 in one
colour, more than each reference steps in the same direction within 1 px. Sides beside an edge that the old picture had already are left out, and what
is left is chained where two sides touch at an end. A chain of LONG sides or more is an edge, and it is made whole before it is asked whose it is."""
import collections
import hashlib
import pathlib

import cv2
import numpy as np

from . import closed
from .help import call
from .pins import Later

sparse = Later('scipy.sparse')                                                  # loaded when a count needs it, and not at every start of the bench

STEP, LONG = 10., 8             # steps of 255 beyond every reference; sides that touch
WAS, PAST = 2, 4                # pixels: so near an edge of the old picture a side is not new; and so far beside a pixel that moved it still belongs to the change
BLOCKS, HIGH, MANY, FEW = ((6, 7), (8, 8), (5, 16)), 25., 40, 10              # height and width, in pixels, and steps of 255 of the blocks that the call hides for itself; how many; and under how many places it says nothing of its sight
BADLY = .8                      # of the hidden blocks: a call that finds fewer sees badly
AROUND, TILE = 24, 512          # pixels round what moved in which chains are followed, and the squares that are read
SHOT, PLANES, OLD, GIVER = 'the shot', 'every plane', 'the old picture, no shot there', 'the old picture and the giver'
MADE, CARRIED = 'made', 'carried'
NO_SHOT = 'Not known: no sharp shot was given'

Edge = collections.namedtuple('Edge', 'x y sides step box by kind')
Edge.__doc__ = """A hard edge that is new: x, y, the pixel beside its hardest step; `sides`, how many it has; `step`, how many steps of 255 that one goes beyond every reference; `box`, x, y, width,
height; `by`, against which references it is new: 'the shot', 'every plane', 'the old picture, no shot there', 'the old picture and the giver', or some of these with a plus between; `kind`, 'made'
by the change, or 'carried': the giver had it already and the shot has none."""

Hidden = collections.namedtuple('Hidden', 'x y width height step found')
Hidden.__doc__ = """A block that the call hid for itself, in memory only: x, y, its first pixel; `width`, `height`; `step`, 25 steps of 255, lighter or darker; `found`, whether the call named it."""


class Unjudged(ValueError):
    """Nobody could look there, so nobody can say that it is clean."""


def reach(refs):
    """For the sides across and down: how far the references step up, and down, within 1 px, by colour; the most of them all."""
    out, k = [], np.ones((3, 3), np.uint8)
    for axis in (1, 0):
        up = down = None
        for ref in refs:
            b = np.ascontiguousarray(np.diff(ref, axis=axis))
            u, d = (np.maximum(cv2.dilate(q, k), 0) for q in (b, -b))
            up, down = (u, d) if up is None else (np.maximum(up, u), np.maximum(down, d))
        out.append((up, down))
    return out


def beyond(v, tops):
    """(across, down): how much more each side of `v` steps than EACH reference steps there within 1 px, in the same direction and colour; the largest of the colours. `tops`: what reach gave."""
    out = []
    for axis, (up, down) in zip((1, 0), tops):
        a = np.diff(v, axis=axis)
        out.append(np.maximum(a - up, -a - down).max(-1))
    return out


def chained(sides, wide):
    """A label for each side [(row, column, 0 across or 1 down)], alike where they hang together end to end, and how many sides each label has."""
    if not len(sides):
        return np.zeros(0, int), np.zeros(0, int)
    i, j, down = sides.T
    one, two = np.where(down, (i + 1) * (wide + 1) + j, i * (wide + 1) + j + 1), (i + 1) * (wide + 1) + j + 1
    ends, at = np.unique(np.concatenate([one, two]), return_inverse=True)
    n = len(sides)
    _, lab = sparse.csgraph.connected_components(sparse.coo_matrix((np.ones(n), (at[:n], at[n:])), shape=(len(ends),) * 2), directed=False)
    lab = lab[at[:n]]
    return lab, np.bincount(lab)


def _beside(sides, mask):
    """Whether one of the two pixels of each side lies in the mask."""
    i, j, down = sides.T
    return mask[i, j] | mask[i + down, j + 1 - down]


def search(new, old, refs, moved):
    """The new edges of one picture against one set of references. `new`, `old`, `refs`: functions that give steps of 255 of a square; `moved` [y, x], which
    pixels are asked about. ([(sides, step)] of each new edge, (how many edges the old picture has there, how many sides they have))."""
    H, W = moved.shape
    on = cv2.dilate(moved.astype(np.uint8), np.ones((2 * PAST + 1,) * 2, np.uint8)) > 0
    follow = cv2.dilate(moved.astype(np.uint8), np.ones((2 * AROUND + 1,) * 2, np.uint8)) > 0
    got = {'old': [], 'new': []}
    for y in range(0, H, TILE):
        for x in range(0, W, TILE):
            if not follow[y:y + TILE, x:x + TILE].any():
                continue
            t, l = max(y - 2, 0), max(x - 2, 0)
            at = np.s_[t:min(y + TILE + 3, H), l:min(x + TILE + 3, W)]
            tops = reach([r(at) for r in refs])
            for name, picture in (('old', old), ('new', new)):
                for down, over in enumerate(beyond(picture(at), tops)):
                    i, j = np.nonzero(over > STEP)
                    s = np.stack([i + t, j + l, np.full(len(i), down)], 1)
                    here = (s[:, 0] >= y) & (s[:, 0] < y + TILE) & (s[:, 1] >= x) & (s[:, 1] < x + TILE)
                    here[here] &= _beside(s[here], follow)
                    got[name].append((s[here], over[i, j][here]))
    sides, steps = ({n: np.concatenate([p[q] for p in v]) if v else np.zeros((0, 3), int) if q == 0 else np.zeros(0) for n, v in got.items()} for q in (0, 1))
    lab, size = chained(sides['old'], W)
    edge = size[lab] >= LONG if len(lab) else np.zeros(0, bool)
    was = np.zeros((H, W), np.uint8)
    i, j, down = sides['old'][edge].T
    was[i, j] = was[i + down, j + 1 - down] = 1
    mine = edge & _beside(sides['old'], on) if len(lab) else edge
    before = len(np.unique(lab[mine])), int(mine.sum())
    was = cv2.dilate(was, np.ones((2 * WAS + 1,) * 2, np.uint8)) > 0
    fresh = ~_beside(sides['new'], was)
    left, step = sides['new'][fresh], steps['new'][fresh]
    lab, size = chained(left, W)
    out = []
    if len(lab):
        own = np.unique(lab[_beside(left, on)])
        order = np.argsort(lab, kind='stable')
        cuts = np.searchsorted(lab[order], own), np.searchsorted(lab[order], own, 'right')
        out = [(left[order[a:b]], step[order[a:b]]) for q, a, b in zip(own, *cuts) if size[q] >= LONG]
    return out, before


def _lot(pictures, moved):
    """A lot that is drawn from the pictures: asked again, the same."""
    say = hashlib.sha256(np.packbits(moved).tobytes())
    at = np.flatnonzero(moved.ravel())[::max(int(moved.sum()) // 4096, 1)]
    for p in pictures:
        say.update(np.ascontiguousarray(p.a[..., :3].reshape(-1, 3)[at] if isinstance(p.a, np.ndarray) and not isinstance(p.a, np.memmap) else p.a[at // moved.shape[1], at % moved.shape[1]]).tobytes())
    return np.random.default_rng(np.frombuffer(say.digest()[:16], np.uint32))


def hide(new, moved, off, lot):
    """Where the blocks go: [(row, column, height, width, step)], up to MANY, no two over each other. Each lies whole in the pixels asked about, off cut ground, off `off` [y, x], what was named,
    and where the full step fits in every colour."""
    H, W = moved.shape
    squares = [(y, x, int(moved[y:y + TILE, x:x + TILE].sum())) for y in range(0, H, TILE) for x in range(0, W, TILE)]
    squares = [q for q in squares if q[2]]
    fits, taken, out = {}, {}, []

    def free(k, kind):
        y, x, _ = squares[k]
        c, (h, w), up = np.s_[y:y + TILE, x:x + TILE], BLOCKS[kind[0]], kind[1]
        if (k, up) not in fits:
            v = new(c)
            fits[k, up] = moved[c] & ~off[c] & (v.max(-1) > 2) & ((v.max(-1) <= 255 - HIGH) if up else (v.min(-1) >= HIGH))
        taken.setdefault(k, np.zeros(moved[c].shape, bool))
        ok = np.pad(fits[k, up] & ~taken[k], ((1, 0), (1, 0))).astype(np.int32).cumsum(0).cumsum(1)
        if ok.shape[0] <= h or ok.shape[1] <= w:
            return np.zeros((0, 2), int)
        return np.argwhere(ok[h:, w:] - ok[:-h, w:] - ok[h:, :-w] + ok[:-h, :-w] == h * w)

    kinds = [(k % len(BLOCKS), k % 2 == 1) for k in range(MANY)]
    spent = set()
    for kind in kinds + kinds:                                                  # the second round: where one kind has no place, another may
        if len(out) == MANY:
            break
        while len(alive := [k for k in range(len(squares)) if (k, kind) not in spent]):
            many = np.array([squares[k][2] for k in alive], float)
            k = alive[lot.choice(len(alive), p=many / many.sum())]
            at = free(k, kind)
            if len(at):
                i, j = at[lot.integers(len(at))]
                h, w = BLOCKS[kind[0]]
                taken[k][i:i + h, j:j + w] = True
                out.append((int(i) + squares[k][0], int(j) + squares[k][1], h, w, HIGH if kind[1] else -HIGH))
                break
            spent.add((k, kind))
        if len(fits) > 64:                                                      # a whole picture has many squares
            fits.clear()
    return out


@call
def new_edges(old, new, sharp=None, *, planes=(), giver=None, inside=None, corner=None):
    """Names each hard edge that a change made and that the shots do not have.

    When: The picture looks better where I mended it. But did the mend leave a block, a step or a straight rim that was not there before? One picture was turned down for that, after every other check had passed.
    Changes: nothing. Only `.save('file.png')` writes a file, and refuses a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: hard edges round a patch, blocky patch in my mended picture, hard rim that the repair left, stepped rim where the mend ends, can you see where the patch was laid
    Arguments:
        old (a finished picture): the one that counts so far: what through gave, a file, or an array of 8 or 16 bits [y, x, red green blue].
        new (a finished picture): the one that shall take its place, of the same size and place.
        sharp (a finished picture): the sharp shots of the places through the same finish, with none of the finish's own pixels held: s = sharpest(w, at=a, into=before), then
            t.lay((w, finish(w, light=s), s)). Without it the old picture is the reference, and true detail that came back is named too.
        planes (a list of finished pictures): the same of every plane that the mend was folded from. An edge counts against them only where it steps further than in each.
        giver (a finished picture): the light that was laid, as it was where it came from, brought to the place where it lies now. Then an edge is told as made, which neither the old picture nor
            the giver has, or, with sharp=, as carried: the giver had it, and the shot has none.
        inside (a mask [y, x]): which pixels are asked about. Without it, those that differ between old and new.
        corner (x, y): of files and arrays: the address of their first pixel in the full-size upright photograph, where that is not 0, 0.
    Example:
        import numpy
        old = numpy.full((200, 200, 3), 90, numpy.uint8)
        new = old.copy()
        new[80:100, 80:100] += 25                        # a block, laid with a hard rim
        found = new_edges(old, new)
        print(found)
        new
    Gives: an answer that prints itself. `.edges` has each new edge, the longest first: .x, .y, .sides, .step, .box, and .by, against which reference it is new. `.kind` is 'made' or 'carried'. `.old` says how many edges
        and sides the old picture has at the pixels that are asked, and `.sides` how many the new ones have. `.count` is how many are new, at least so many without sharp=. `.hidden`: the blocks that the call hid for itself, each with .found. `.crop(k)` is old, new and the sharp shot side by side, `.save('file.png')`
        draws the first 24, each pixel a square. `.asked`, how many pixels were asked about.
        A side is a step between two neighbours of over 10 of 255 in one colour, more than the reference has in the same direction within 1 px. An edge is 8 sides or more that touch. What lies
        within 2 px of an edge of the old picture is not new. With sharp= and planes= it is counted twice, and an edge that either count names is told.
    Costs: both pictures and each reference are read once, in squares, and only round what moved. The 40 hidden blocks add about half a second a use. No card.
    Cannot: say that a picture is clean when no sharp shot is given: pixels that a finish held come along with the light, and only the shot shows them. Then, where it finds no edge, .count, .sides, .edges, len() and a bare if
        refuse with a ValueError, and the answer begins 'Not known: no sharp shot'. Find every block: about one small block in twelve is missed, and the count speaks for blocks of 25 steps, not for fainter or softer ones. So each use hides 40
        blocks of its own in what is asked, in memory only, and its first sentence says how many of them it found; under four in five it begins with 'I see badly here'. A good count of hidden blocks says nothing about held pixels: on one beetle, with its own giver and no shot, it found 40 of its 40 blocks and none of the 67 edges, and only
        'Not known' warns of that. It picks what is looked at, and an eye decides. On one beetle it named mends where a reader saw nothing wrong, for a merge of planes can be
        crisper than one shot. See a soft patch, a dim one under 10 steps, or one whose rim fades over some px. See an edge under 8 sides, so a block of 2 px. Know the stump of a smear beside a mend: it was there before.
    Near: nearer, fallen, through, sharpest, retouch, cover
    """
    return Edges(old, new, sharp, planes, giver, inside, corner)


class Edges:
    """The hard edges that a change made. `edges`: each with .x, .y, .sides, .step, .box, .by and .kind, the longest first. `count`: how many. `sides`: how many sides they have. `old`: (edges, sides) of the old picture
    at the same pixels. `asked`: how many pixels were asked about. `hidden`: the blocks that the call hid for itself to try how well it sees here, each with .x, .y, .width, .height, .step and .found; they are in no file and among no edges. `floor`: what was asked, and what this cannot see. `crop(k)`: old, new and the sharp shot side by side. `save('file.png')` draws them."""

    _called = 'answer about hard edges'

    def __init__(self, old, new, sharp, planes, giver, inside, corner):
        from .fallen import _Picture
        read = lambda p: _Picture(p, None, corner)
        a, b = read(old), read(new)
        given = [read(p) for p in planes]
        gave = [read(giver)] if giver is not None else []
        one = [read(sharp)] if sharp is not None else []
        for p in [b, *one, *given, *gave]:
            if p.a.shape[:2] != a.a.shape[:2] or tuple(p.corner) != tuple(a.corner):
                raise ValueError(f'the pictures are not of one size and place: {a.a.shape[1]} x {a.a.shape[0]} px from {tuple(a.corner)} on, and {p.a.shape[1]} x {p.a.shape[0]} from {tuple(p.corner)}')
        H, W = a.a.shape[:2]
        if inside is None:
            moved = np.zeros((H, W), bool)
            for y in range(0, H, TILE):
                at = np.s_[y:y + TILE]
                moved[at] = (np.asarray(a.a[at][..., :3]) != np.asarray(b.a[at][..., :3])).any(-1) if a.step == b.step else np.abs(a.cut(at) - b.cut(at)).max(-1) > .5
        else:
            moved = np.asarray(inside) > 0
            if moved.shape != (H, W):
                raise ValueError(f'inside= is a mask of {moved.shape[1:]}{moved.shape[:1]} px, and the pictures have {H} rows of {W}')
        self._old, self._new, self._shot = a, b, (one or [None])[0]
        self.asked = int(moved.sum())
        shots = [*one, *given]
        ways = [(GIVER, [a, *gave])] if gave else [] if shots else [(OLD, [a])]
        ways += ([(SHOT, one)] if one else []) + ([(PLANES, shots)] if given else [])
        self.old, edges, whose = (0, 0), [], {}                            # whose: pixel -> the edge that has it, so that one found by two counts is told once
        for way, refs in ways:
            some, before = search(b.cut, a.cut, [r.cut for r in refs], moved)
            if way != GIVER or not shots:
                self.old = max(self.old, before)
            for s, step in some:
                i, j, down = s.T
                pixels = set(zip(i.tolist(), j.tolist())) | set(zip((i + down).tolist(), (j + 1 - down).tolist()))
                known = {whose[p] for p in pixels if p in whose}
                for k in known:
                    e = edges[k]
                    if way not in e.by.split(' + '):
                        edges[k] = e._replace(by=f'{e.by} + {way}')
                if known:
                    continue
                whose.update(dict.fromkeys(pixels, len(edges)))
                k, (x0, y0) = int(step.argmax()), a.corner
                box = int(j.min()) + x0, int(i.min()) + y0, int((j + 1 - down).max() - j.min()) + 1, int((i + down).max() - i.min()) + 1
                edges.append(Edge(int(j[k]) + x0, int(i[k]) + y0, len(s), round(float(step[k]), 1), box, way, CARRIED if gave and way != GIVER else MADE))
        edges.sort(key=lambda e: (-e.sides, -e.step))
        self._edges, self._shot_given = edges, bool(shots)
        self.hidden = self._try(a, b, ways, moved, whose)
        self.floor = (f'Asked: steps of over {STEP:g} of 255 beyond {", and beyond ".join(w.split(",")[0] for w, _ in ways)}, {LONG} sides or more in a chain, at {self.asked} px. Not seen: a soft or a dimmer patch, and a shorter edge. '
                      'It picks what is looked at; an eye decides.' + ('' if shots or gave else ' True detail that came back is named too: only sharp= tells it from an edge.'))

    @staticmethod
    def _try(a, b, ways, moved, whose):
        """Blocks of its own, one at a time, laid on a copy of what is asked and searched for against the same references."""
        if not moved.any():
            return []
        H, W = moved.shape
        off = np.zeros((H, W), np.uint8)
        for i, j in whose:
            off[i, j] = 1
        off = cv2.dilate(off, np.ones((5, 5), np.uint8)) > 0
        out = []
        for i, j, h, w, step in hide(b.cut, moved, off, _lot((a, b), moved)):
            t, l = max(i - AROUND - 4, 0), max(j - AROUND - 4, 0)
            c = np.s_[t:min(i + h + AROUND + 4, H), l:min(j + w + AROUND + 4, W)]
            there = lambda p, c=c: (lambda at, v=p.cut(c): v[at])
            laid, block = b.cut(c).copy(), np.zeros(moved[c].shape, bool)
            block[i - t:i - t + h, j - l:j - l + w] = True
            laid[block] += step
            found = any(_beside(sides, block).any() for _, refs in ways for sides, _ in search(lambda at: laid[at], there(a), [there(r) for r in refs], moved[c])[0])
            out.append(Hidden(j + b.corner[0], i + b.corner[1], w, h, step, bool(found)))
        return out

    @property
    def _sight(self):
        """(the words about the call's own blocks, whether it sees badly)."""
        n, laid = sum(h.found for h in self.hidden), len(self.hidden)
        if laid < FEW:
            return f'too few places to try how well I see here, {laid}', False
        return f'of {laid} small blocks that I hid here I found {n}', n < BADLY * laid

    @property
    def _unjudged(self):
        said, badly = self._sight
        return f'{NO_SHOT}, and {"I see badly here: " * badly}{said}. So this picture was not judged for edges that a finish holds, and that none was found says nothing. sharp= is the sharp shot through the same finish, with nothing held'

    # Without a shot a 0 would say that nothing is wrong, and nobody has looked. So nothing that reads as 0, as nothing or as no is handed out then.
    def _known(self):
        if self.asked and not self._shot_given and not self._edges:
            raise Unjudged(self._unjudged)

    @property
    def edges(self):
        self._known()
        return self._edges

    @property
    def count(self):
        self._known()
        return len(self._edges)

    @property
    def sides(self):
        self._known()
        return sum(e.sides for e in self._edges)

    def __bool__(self):
        return self.count > 0

    def __iter__(self):
        return iter(self.edges)

    def __len__(self):
        return self.count

    def crop(self, k, half=24):
        """Old, new and the sharp shot, black where none was given, of the kth edge side by side, 8 bits, `half` px to each side."""
        e = self.edges[k]
        i, j, side = e.y - self._old.corner[1], e.x - self._old.corner[0], 2 * half + 1
        H, W = self._old.a.shape[:2]
        rows, cols = np.clip(np.arange(i - half, i + half + 1), 0, H - 1), np.clip(np.arange(j - half, j + half + 1), 0, W - 1)
        at = np.s_[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
        part = lambda p: np.zeros((side, side, 3)) if p is None else p.cut(at)[np.ix_(rows - rows[0], cols - cols[0])]
        return np.uint8(np.clip(np.concatenate([part(p) for p in (self._old, self._new, self._shot)], 1) + .5, 0, 255))

    def save(self, file, most=24, times=4):
        """The first `most` edges as rows on a PNG under a new name: old, new, the sharp shot; each pixel a square."""
        closed.refuse(file)
        if not self.count:
            raise ValueError('no new edge was found: there is nothing to draw')
        rows = []
        for k, e in enumerate(self.edges[:most]):
            a = np.pad(self.crop(k).repeat(times, 0).repeat(times, 1), ((18, 4), (0, 6), (0, 0)))
            cv2.putText(a, f'{k}: {e.x},{e.y}  {e.sides} sides, {e.step:g} steps  old, new' + ', shot' * (self._shot is not None), (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
            rows.append(a)
        rows += [rows[0] * 0] * (-len(rows) % 2)
        from .detail import save_png
        return save_png(np.concatenate([np.concatenate(rows[k:k + 2], 1) for k in range(0, len(rows), 2)]), pathlib.Path(file))

    def __repr__(self):
        had, n = f'The old picture had {self.old[0]} there, {self.old[1]} sides.', len(self._edges)
        if not self.asked:
            return 'nothing moved, so no pixel was asked about'
        if not self._shot_given and not n:
            return '\n'.join([f'{self._unjudged}.', f'  {had}', self.floor])
        said, badly = self._sight
        many = f'{n} new hard edge{"s" * (n != 1)}, {sum(e.sides for e in self._edges)} sides'
        first = (f'I see badly here: {said}; {many}' if badly else f'{many}; {said}') if self._shot_given else f'{NO_SHOT}, and {"I see badly here: " * badly}{said}; at least {many}'
        out = [f'{first}. {had}']
        bare = '' if self._shot_given else ', no shot there'
        out += [f'  at ({e.x}, {e.y}): {e.sides} sides, up to {e.step:g} steps beyond {e.by}' + bare * (bare not in e.by) + ', carried from the giver' * (e.kind == CARRIED) for e in self._edges[:12]]
        if n > 12:
            out.append(f'  and {n - 12} more in .edges')
        return '\n'.join([*out, self.floor])

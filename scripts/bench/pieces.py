"""pieces: every part of a mask on sheets, the largest first, with its edge drawn, so that a mask is judged by what it does everywhere.

A mask that is right at the places it was built on can be wrong in a hundred others: of one lane's first mask 18 pieces of 230 went back when each was looked at
(`experiments/quality-fixes-2026-12-18/qf-scarabglints/pieces.py`)."""
import pathlib

import cv2
import numpy as np

from . import closed, photograph as ph
from .first_look import file_of, turn_of
from .help import call

SHEET, TALL, GAP = 1240, 2400, 10                   # px of a sheet, and between tiles
ROOM, SMALL, BIG = 24, 96, 400                      # px about a piece; a tile's least side, and its most: a larger piece is shown smaller
AMBER, DIM, INK = (237, 153, 31), (120, 120, 112), (230, 224, 212)
LOT = 90                                            # px between two places by lot
from .mix import _piece                             # noqa: E402


class Back:
    """Pieces that go back: a mask of the whole picture, True where nothing of the second master stays, for mix(..., back=). `words`: which, and why."""

    def __init__(self, on, words):
        self.on, self.words = on, words

    def __array__(self, dtype=None, copy=None):
        return self.on if dtype is None else self.on.astype(dtype)

    def __repr__(self):
        return f'{len(self.words)} pieces go back, {int(self.on.sum())} px:' + ''.join(f'\n  {w}' for w in self.words)


class Pieces:
    """The parts of a mask. `count`; `px`, how many the mask holds by the line; `share`, that of the picture, 0 to 1; `of_animal`, of the animal, None where none was
    given; `rows`, one dict a piece, the largest first: 'n', from 1 on, 'x' and 'y', a px in it near its middle, 'px', 'wide', 'high', and 'on edge', True where it touches
    the animal's outline, None where no animal was given; `faint`, how many parts lie under the line everywhere, so that they are no piece; `files`, the sheets; `line`."""

    def __init__(self, **what):
        self.__dict__.update(what)

    def __repr__(self):
        out = [f'{self.count} pieces, {self.px} px, {self.share:.3%} of the picture' + (f' and {self.of_animal:.2%} of the animal' if self.of_animal is not None else '')
               + (f'; {self.faint} more parts lie under the line everywhere and are no pieces' if self.faint else '') + '.']
        out += [f'  {r["n"]}: {r["px"]} px at {r["x"]}, {r["y"]}, {r["wide"]} x {r["high"]}' + (', ON THE EDGE OF THE ANIMAL' if r['on edge'] else '') for r in self.rows[:12]]
        if self.count > 12:
            out.append(f'  and {self.count - 12} smaller ones: .rows has them.')
        if self.files:
            out.append(f'  {len(self.files)} sheets, {self.shown} of {self.count} pieces: {self.files[0].name} and on.')
        return '\n'.join(out)

    def at(self, n):
        """x, y of piece n, for look."""
        return self.rows[n - 1]['x'], self.rows[n - 1]['y']

    def lot(self, n=12, seed=None, apart=LOT):
        """n places by lot in the mask, each px with the same chance, `apart` px and more from each other, as judge takes them in picked=. Fewer where no
        more fit. Without a seed each call draws others, and the seed stands in the words of the first one."""
        seed = int(np.random.SeedSequence().generate_state(1)[0]) if seed is None else int(seed)
        px = np.flatnonzero(self._m >= self._level)
        out, wide = [], self._m.shape[1]
        for k in np.random.default_rng(seed).permutation(len(px)):
            y, x = divmod(int(px[k]), wide)
            if all(np.hypot(x - a, y - b) >= apart for _, (a, b) in out):
                out.append((f'by lot in the mask, seed {seed}', (x, y)))
                if len(out) == n:
                    break
        return out

    def back(self, why):
        """Pieces that shall go back to the first master: {number: reason}. With each goes the soft edge that lies nearer to it than to another."""
        if not why:
            raise ValueError('name the pieces that go back: {number: why}')
        for n, words in why.items():
            if not (isinstance(n, int) and 1 <= n <= self.count) or not str(words).strip():
                raise ValueError(f'{n}: {words!r}: a piece has a number from 1 to {self.count}, and what goes back a reason')
        labels = self._labels
        _, near = cv2.distanceTransformWithLabels((labels == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        names = np.zeros(int(near.max()) + 1, np.int32)
        names[near[labels > 0]] = labels[labels > 0]
        on = (self._m > 0) & np.isin(names[near], [self.rows[n - 1]['label'] for n in why])
        return Back(on, [f'{self.rows[n - 1]["x"]},{self.rows[n - 1]["y"]}, {self.rows[n - 1]["px"]} px: {words}' for n, words in sorted(why.items())])


def _mask(mask):
    a = getattr(mask, 'mask', mask)
    a = np.load(a) if isinstance(a, (str, pathlib.Path)) else np.asarray(a)
    if a.ndim != 2:
        raise ValueError(f'a mask is [y, x], one number for each px of the upright picture; this one is {a.shape}')
    if a.dtype != np.uint8:
        if not np.isfinite(a).all() or a.min() < 0 or a.max() > 1:
            raise ValueError('a mask goes from 0 to 1, or from 0 to 255 in 8 bits')
        a = np.ceil(a.astype(np.float32) * 255).astype(np.uint8)
    return np.ascontiguousarray(a)


def _curve(v):
    v = np.clip(v, 0, 1)
    return np.round(np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055) * 255).astype(np.uint8)


def _outline(animal, shape):
    """Where the animal's outline runs, 4 px to each side."""
    a = np.asarray(animal)
    if a.ndim != 2 or a.dtype != np.uint8 and not (np.isfinite(a).all() and a.min() >= 0 and a.max() <= 1):
        raise ValueError('animal= is a mask of the picture, [y, x], from 0 to 1, or from 0 to 255 in 8 bits')
    a = a.astype(np.float32) / (255 if a.dtype == np.uint8 and a.max() > 1 else 1)
    a = cv2.resize(a, shape[::-1], interpolation=cv2.INTER_LINEAR) > .5
    d = np.ones((9, 9), np.uint8)
    return a, (cv2.dilate(a.astype(np.uint8), d) != cv2.erode(a.astype(np.uint8), d))


def _tiles(row, m, labels, level, pictures):
    """One piece as it stands in each picture, all in one light, and in the last once more with its edge, and dimmer those of its neighbours."""
    h, w = m.shape
    side = lambda n, all_: min(max(n + 2 * ROOM, SMALL), all_)
    wide, high = side(row['wide'], w), side(row['high'], h)
    x = int(np.clip(row['left'] + row['wide'] // 2 - wide // 2, 0, w - wide))
    y = int(np.clip(row['top'] + row['high'] // 2 - high // 2, 0, h - high))
    cuts = [np.nan_to_num(_piece(p, x, y, wide, high, turn)) for p, turn in pictures]
    white = max(float(np.quantile(cuts[0].max(2), .98)), .02)
    k = max(1, int(np.ceil(max(high / BIG, wide / min(BIG, (SHEET - 2 * GAP) // (len(pictures) + 1) - 2)))))       # all of a row must lie on the sheet
    small = lambda c: cv2.resize(c, (c.shape[1] // k, c.shape[0] // k), interpolation=cv2.INTER_AREA) if k > 1 else c
    shown = [_curve(small(c) / white) for c in cuts]
    edge = shown[-1].copy()
    me = labels[y:y + high, x:x + wide] == row['label']
    for on, colour in (((m[y:y + high, x:x + wide] >= level) & ~me, DIM), (me, AMBER)):
        on = (small(on.astype(np.float32)) >= .5).astype(np.uint8)
        cv2.drawContours(edge, cv2.findContours(on, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, colour, 1)
    said = f'{row["n"]}: {row["px"]} px, {row["x"]},{row["y"]}' + (f' (1:{k})' if k > 1 else '') + (' EDGE' if row['on edge'] else '')
    return [*shown, edge], said


def _sheets(rows, m, labels, level, pictures, names, folder):
    """The sheets, one after the other."""
    head, line, x, y, tall, page, n = 44, 24, GAP, 0, 0, None, 0

    def begin():
        p = np.full((TALL, SHEET, 3), 24, np.uint8)
        cv2.putText(p, ' | '.join([*names, 'the edge of the mask']).encode('ascii', 'replace').decode(), (GAP, 28), cv2.FONT_HERSHEY_SIMPLEX, .55, INK, 1, cv2.LINE_AA)
        return p

    def end(p, to):
        file = folder / f'pieces-{n:02d}.png'
        with closed.new(file) as f:
            cv2.imencode('.png', p[:to, :, ::-1])[1].tofile(f)
        return file
    for row in rows:
        tiles, said = _tiles(row, m, labels, level, pictures)
        h, w = tiles[0].shape[0] + line, max(sum(t.shape[1] + 2 for t in tiles), 190)
        if page is not None and x + w > SHEET - GAP:
            x, y, tall = GAP, y + tall + GAP, 0
        if page is not None and y + h > TALL:
            yield end(page, y)
            page = None
        if page is None:
            page, x, y, tall, n = begin(), GAP, head, 0, n + 1
        cv2.putText(page, said, (x, y + 16), cv2.FONT_HERSHEY_SIMPLEX, .42, INK, 1, cv2.LINE_AA)
        at = x
        for t in tiles:
            page[y + line:y + line + t.shape[0], at:at + t.shape[1]] = t
            at += t.shape[1] + 2
        x, tall = x + w + GAP, max(tall, h)
    if page is not None:
        yield end(page, y + tall)


@call
def pieces(mask, pictures=None, out=None, *, line=.5, animal=None, most=200):
    """Takes a mask apart: every piece on sheets, the largest first, with its edge drawn.

    When: My mask looks right where I built it. What else did it take, and is each of its pieces right?
    Changes: with pictures= writes sheets into a new folder, pieces-01.png and on. Delete it, and nothing is left. It never asks.
    Group: Beside the calls
    Asked as: pieces of a mask, look at every piece, connected parts of a mask, how much of the picture does the mask cover, largest pieces, mask on sheets, edge
        of the mask drawn, count the pieces, places by lot inside a mask, give a piece back, take a piece out of the mask, where is my mask, which areas did my mask touch, places that
        the mask touched, drop parts of a mask, parts that touch the outline, separate spots, how many spots did I change,
        everything that I altered, one by one
    Arguments:
        mask (what mix gave, an array or a .npy file): how much, for each px of the upright picture: 0 to 1, or 0 to 255 in 8 bits.
        pictures ({name: master}): what is shown of each piece, side by side, such as {'under': a, 'over': b, 'the mix': k.file}: photographs, files
            or folders of masters. The last is shown once more with the edge of the piece, and dimmer those of its neighbours.
        out (a new folder): where the sheets go. pictures= needs it.
        line (0 to 1): from how much on a px belongs to a piece. px that touch, also by a corner, are one piece. A mix
            holds the fainter parts too: with line=1/255 every px that it touched is in a piece.
        animal (a mask of the picture, at any scale): the animal: it lies where the mask is over half, .5 or 127 of 255. One of 0 and 1 alone, or of True and
            False, is read too. Then its share is told, and which pieces come within 4 px of its outline.
        most (a number): how many pieces the sheets show, from the largest on. .rows has them all.
    Example:
        import numpy, tempfile
        S = stack('made')                                # a small shell that a program drew, and two renders of it
        k = mix(S.renders[0], S.master, lambda over, under: numpy.clip((over.max(2) - .5) * 4, 0, 1), tempfile.mkdtemp() + '/mix')
        p = pieces(k, {'under': S.renders[0], 'the mix': k.file}, tempfile.mkdtemp() + '/sheets')
        print(p)
        p.back({p.count: 'a test: the smallest one goes back'})
        p.lot(3, seed=1)
    Gives: .count, .px, .share, .rows, .files. help(p) says what each is. p.lot(n) draws places in the mask by lot, for judge(picked=...).
        p.back({7: 'why'}) gives what mix(..., back=) takes: piece 7 goes back with its soft edge, and the record of the mix says why. p.at(7) is its place, for look.
        On a sheet all pictures of a piece are in one light, whose white is taken from the first. A tile is at full size up to 400 px, or less where so many pictures would not lie side by side on a sheet of 1240 px; a larger piece is made smaller, and
        its line says by how much, as 1:3.
    Costs: with sheets it reads the masters only where a piece lies. back needs about 20 bytes of memory for each px of the picture.
    Cannot: say which piece is wrong: that is for your eye, or for judge. Show a soft part that nowhere comes up to the line: .faint counts them, and line= can go down.
    Near: mix, look, judge, seam
    """
    m = _mask(mask)
    if not 0 < line <= 1:
        raise ValueError(f'line= lies over 0 and is no more than 1, and {line} does not')
    level = int(np.ceil(line * 255))
    if pictures is not None and (not isinstance(pictures, dict) or not pictures):
        raise ValueError("pictures= is {name: master}, such as {'under': a, 'over': b}")
    if bool(pictures) != bool(out):
        raise ValueError('sheets need both: pictures=, what they show, and out=, a new folder')
    count, labels, st, mid = cv2.connectedComponentsWithStats((m >= level).astype(np.uint8), None, None, None, 8, cv2.CV_32S)
    if count < 2:
        raise ValueError(f'no px of the mask comes up to {line}: it has no piece')
    inside, edge = _outline(animal, m.shape) if animal is not None else (None, None)
    rows = []
    for n, i in enumerate(np.argsort(-st[1:, 4], kind='stable') + 1, 1):
        l, t, w, h, px = (int(v) for v in st[i])
        me = labels[t:t + h, l:l + w] == i
        ys, xs = np.nonzero(me)
        k = int(np.argmin((xs + l - mid[i][0]) ** 2 + (ys + t - mid[i][1]) ** 2))       # the middle of a ring is not in it
        rows.append({'n': n, 'x': int(xs[k]) + l, 'y': int(ys[k]) + t, 'px': px, 'wide': w, 'high': h, 'left': l, 'top': t, 'label': int(i),
                     'on edge': None if edge is None else bool((edge[t:t + h, l:l + w] & me).any())})
    some, of = cv2.connectedComponents((m > 0).astype(np.uint8), None, 8, cv2.CV_32S)
    faint = some - 1 - len(np.unique(of[labels > 0]))
    del of
    files, shown = [], min(int(most), len(rows))
    if out:
        given = []
        for name, what in pictures.items():
            p, turn = ph.opened(file_of(what)), turn_of(what)
            stands = p.shape[:2][::-1] if turn % 2 == 0 else p.shape[:2]
            if tuple(stands) != m.shape[::-1]:
                raise ValueError(f'the picture {name!r} stands {stands[0]} x {stands[1]} px, and the mask {m.shape[1]} x {m.shape[0]}')
            given.append((p, turn))
        folder = closed.folder(pathlib.Path(out))
        folder.mkdir(parents=True, exist_ok=True)
        if any(folder.iterdir()):
            raise FileExistsError('that folder holds something already: take a new name')
        files = list(_sheets(rows[:shown], m, labels, level, given, [str(n) for n in pictures], folder))
        if shown < len(rows):
            print(f'  the sheets show the {shown} largest of {len(rows)} pieces: most= shows more')
    px = sum(r['px'] for r in rows)
    return Pieces(count=len(rows), px=px, share=px / m.size, of_animal=None if inside is None else float((m >= level)[inside].mean()), rows=rows, faint=faint, files=files,
                  shown=shown, line=line, _m=m, _level=level, _labels=labels)

"""windows: which kept windows are of one photograph, and how much of the animal they hold."""
import collections
import pathlib
import types

import cv2
import numpy as np

from . import closed
from .drawing import EDGE
from .help import call

SMALL = 8                       # the masks have a number for each 8 x 8 px

Kept = collections.namedtuple('Kept', 'folder x y width height planes build why marks', defaults=((),))
Kept.__doc__ = """A kept window: its folder; the address of its first pixel in the upright picture, and its size, all that was kept; its planes; the build that filled it, which
fold and finish want as filled_by= where another builds them now. `why`: '' for one of this photograph; else why it is left out. `marks`: what must be said of its light, as that
it is no camera's."""


class Windows:
    """The kept windows of one photograph. `all`: a row each, with folder, x, y, width, height, planes and build. `share`: how much of the animal they hold; `judged`: how much of it
    lies 500 px and more from a cut edge, where lost(w, at='grid') asks. `left`: (x, y, size) of the largest square of the animal that none holds, or None.
    `others`: the windows that were left out, each with .why. `open(k)` opens one, with its border, upright as the photograph stands; a loop over this opens each."""

    def __init__(self, S, rows, others, animal, how):
        self.S, self.all, self.others, self.how = S, rows, others, how
        W, H = S.size
        held, judged = np.zeros(animal.shape, bool), np.zeros(animal.shape, bool)
        for q in rows:
            at = lambda x0, y0, x1, y1: np.s_[-(-y0 // SMALL):y1 // SMALL, -(-x0 // SMALL):x1 // SMALL]
            held[at(q.x, q.y, q.x + q.width, q.y + q.height)] = True
            inside = [q.x + EDGE * (q.x > 0), q.y + EDGE * (q.y > 0), q.x + q.width - EDGE * (q.x + q.width < W), q.y + q.height - EDGE * (q.y + q.height < H)]
            if inside[0] < inside[2] and inside[1] < inside[3]:
                judged[at(*inside)] = True
        n = max(int(animal.sum()), 1)
        self.share, self.judged = float((held & animal).sum() / n), float((judged & animal).sum() / n)
        far = cv2.distanceTransform(np.pad((animal & ~held).astype(np.uint8), 1), cv2.DIST_C, 3)
        _, most, _, (j, i) = cv2.minMaxLoc(far)
        self.left = ((j - 1) * SMALL + SMALL // 2, (i - 1) * SMALL + SMALL // 2, int(2 * most - 1) * SMALL) if most >= 1 else None

    def open(self, k):
        """The kth window with its border, upright as the photograph stands. It is only read."""
        from . import window
        return window(self.all[k].folder, turn=self.S.turn).wide

    def __iter__(self):
        return (self.open(k) for k in range(len(self.all)))

    def __len__(self):
        return len(self.all)

    def __repr__(self):
        s = 's' * (len(self.all) != 1)
        out = [f'{len(self.all)} kept window{s} of this photograph hold{"" if s else "s"} {self.share:.0%} of the animal; lost(w, at=\'grid\') can ask {self.judged:.0%} of it.' if self.all else
               'No kept window of this photograph is in these stores.']
        out += [f'  {k}: {q.width} x {q.height} px from {q.x}, {q.y} on, {q.planes} planes, build {q.build[:12]}  {q.folder}' + f"  THIS IS NO CAMERA'S: {', '.join(q.marks)}" * bool(q.marks) for k, q in enumerate(self.all)]
        if self.left and self.all:
            out.append(f'The largest square of the animal that none holds is round {self.left[0]}, {self.left[1]}, {self.left[2]} px wide.')
        if self.others:
            out.append(f'{len(self.others)} more in these stores {"are" if len(self.others) > 1 else "is"} left out: ' + '; '.join(
                f'{n} {why}' for why, n in collections.Counter(q.why for q in self.others).most_common()))
        out.append(f'The animal: {self.how}.')
        return '\n'.join(out)


@call
def windows(S, stores=None, *, animal=None):
    """Lists the kept windows of a photograph, and how much of the animal they hold.

    When: Was a place of this photograph opened before, by me or by somebody else? How much of the animal can be asked without a new fill?
    Changes: nothing of the photograph. Without animal= it keeps Strehl's ground of it in BENCH_STORE; delete that when you like. It never asks.
    Group: Beside the calls
    Asked as: which places of this photograph were opened before, how much of the animal is covered by them, already opened by others, is this corner of the animal opened yet
    Arguments:
        S (a photograph): from stack(...).
        stores (a folder, or a list of them): where windows lie: what was BENCH_STORE, or store=, when they were filled; or the folder of one window. It has no default and
            guesses none, for another store may be somebody else's, and a list of half of them would look like all.
        animal (a mask over the whole picture, at any scale): where the animal is. Without it, Strehl's ground and what the animal encloses, and a built strehl is asked for that.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=128, store=m.store)
        S = stack('made')                                # and a small shell: another photograph
        kept = windows(S, m.store)                       # holds no window of the shell
        for w in kept:                                   # each that is of it, opened with its border, upright as S stands
            w.whole
        kept.others[0].why                               # why that one was left out
    Gives: an answer that prints itself. `.all` has a row for each: .folder, .x, .y, .width, .height, .planes, .build, .marks. `.open(k)` opens one, and a loop over the answer
        opens each in turn. `.share` is the share of the animal that they hold, `.judged` the share that lies 500 px or more from a cut edge, where
        lost(w, at='grid') asks; `.left` the largest square that none holds: a place for the next window. `.others` are those that were left out, each with .why.
        A window is of the photograph if the picture has the same size, and the window's smooth light lies as the master's does.
    Costs: the merge of each window is read once, some 50 MB, and the same place of the master. No card. Without animal= it needs BENCH_PROGRAM, for Strehl's ground, and waits while the PC is kept quiet; it says so. With it, none.
    Cannot: tell two renders of one capture apart: a window of either is listed. Say that a window is still good: fold asks that. See a window whose light a finish
        would have changed: it holds the light of its own merge. Find a store: ask who filled it.
    Near: window, lost, stack, first_look
    """
    if not stores:
        raise ValueError('stores= names the folders where windows lie, one or a list: this call guesses none, for a list of half of them would look like all of them')
    from .judge import _animal, _matrix
    from . import Window, photograph as ph
    if not isinstance(S, ph.Stack):
        raise ValueError(f'windows takes a photograph, S = stack(...), and this is {type(S).__name__}')
    found = []
    for store in [stores] if isinstance(stores, (str, pathlib.Path)) else list(stores):
        store = pathlib.Path(store)
        if not store.is_dir():
            raise FileNotFoundError(f'{store} is no folder')
        closed.refuse(store)
        own = [store] if (store / 'window.json').is_file() else sorted(p.parent for p in store.glob('*/window.json'))
        found += [p for p in own if p not in found]
    rows, others = [], []
    pair = types.SimpleNamespace(base=types.SimpleNamespace(S=S), masters=(), size=S.size)
    for folder in found:
        try:
            w = Window(folder, turn=S.turn).wide
            size = tuple(w._size[::-1] if S.turn % 2 else w._size)
            (x, y), (h, wide) = w.where(0, 0), w.shape
            row = Kept(folder, x, y, wide, h, len(w.numbers), str(w.build), '', w.marks)
            why = 'of a picture of another size' if size != tuple(S.size) else 'of single shots' if len(w.about['sites']) == 4 else ''
            if not why:
                try:
                    _matrix([w], pair)
                except ValueError as told:
                    why = 'of another photograph' if 'is not of this photograph' in str(told) else 'too dark to tell' if 'too little light' in str(told) else 'whose light stands off the master\'s'
        except (OSError, ValueError, KeyError) as told:                         # a half window, an old form
            row, why = Kept(folder, 0, 0, 0, 0, 0, '', ''), f'that cannot be read ({type(told).__name__})'
        (others if why else rows).append(row._replace(why=why))
    from .pace import locks
    root = locks()
    if animal is None and root is not None and (root / 'quiet.flag').exists():
        print('windows: without animal= a built strehl draws the ground of this photograph, and no program starts while this PC is kept quiet: this waits until the sign is gone, unless '
              'the ground was drawn before. With animal=, a mask of where the animal is, no program is needed, and nothing waits.', flush=True)
    try:
        where, how = _animal(pair, animal)
    except FileNotFoundError as told:
        raise FileNotFoundError(f'{told}. Or give animal=, a mask of where the animal is: then no program is needed') from None
    return Windows(S, sorted(rows, key=lambda q: (q.y, q.x)), others, where, how)

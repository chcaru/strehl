"""blind(w, pictures): places by lot, sides by lot, and a key that the judge does not see before the answers
are in."""
import json
import math
import pathlib
import secrets
import time

import numpy as np

from . import _same_place, closed
from .detail import picture, save_png
from .help import call

GREY = 90
APART = 100                     # pixels between two places, and from every place that was named as seen
SAME = 2                        # rows that show one picture twice


def _by_chance(wins, of):
    """How often a coin does at least as well, or as badly, in so many throws."""
    far = abs(wins - of / 2)
    return sum(math.comb(of, k) for k in range(of + 1) if abs(k - of / 2) >= far - 1e-9) / 2 ** of


class Sheet:
    """A blind sheet on disk. `files` are its pictures, a file for each row, `rows` how many there are, and
    `folder` is where they lie. The key lies elsewhere and is not told until `score` has the answers.
    `Sheet(folder)` opens one again, in another program too."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self._note = json.loads((self.folder / 'sheet.json').read_text())
        self.rows = self._note['rows']
        self.files = [str(self.folder / f'row-{n:02}.png') for n in range(1, self.rows + 1)]

    def __repr__(self):
        return (f'{self.rows} rows, {self.files[0]} and on. In each say which side is better: left, right or none. Then '
                "s.score({1: 'left', 2: 'none', ...}). Do not look for the key before.")

    def score(self, answers):
        """Takes the judge's answers, {row: 'left', 'right' or 'none'}, one for every row, writes them down,
        and then opens the key. It takes them once: a second time it tells the first ones again. Gives a
        `Score`."""
        file = self.folder / 'answers.json'
        if not file.is_file():
            answers = {int(k): v for k, v in answers.items()}
            wrong = [n for n in range(1, self.rows + 1) if answers.get(n) not in ('left', 'right', 'none')]
            if wrong or len(answers) != self.rows:
                raise ValueError(f"every row from 1 to {self.rows} needs 'left', 'right' or 'none', also where nothing is "
                                 f'to be seen; not so: {wrong or sorted(set(answers) - set(range(1, self.rows + 1)))}')
            with open(file, 'x', encoding='utf-8') as f:
                json.dump({'answers': answers, 'at': time.strftime('%Y-%m-%d')}, f, indent=1)
            first = True
        else:
            first = False
        told = {int(k): v for k, v in json.loads(file.read_text())['answers'].items()}
        return Score(json.loads(pathlib.Path(self._note['key']).read_text()), told, first)


class Score:
    """What the judge chose. `wins` is how often each picture was the better one, `none` how often neither,
    `same` how many rows showed one picture twice, and `fooled` in how many of those a side was called
    better all the same. `chance` is how often a coin would do as well or as badly over the rows that were
    decided. `rows` lists every row: its place, its kind, what stood left and right, and the answer. `first`
    is False where the sheet had been scored before."""

    def __init__(self, key, answers, first):
        self.first, self.rows = first, [row | {'answer': answers[row['row']]} for row in key]
        real = [r for r in self.rows if r['left'] != r['right']]
        names = sorted({r[side] for r in real for side in ('left', 'right')})
        chosen = [r[r['answer']] for r in real if r['answer'] != 'none']
        self.wins = {n: chosen.count(n) for n in names}
        self.none, self.same = len(real) - len(chosen), len(self.rows) - len(real)
        self.fooled = sum(r['answer'] != 'none' for r in self.rows if r['left'] == r['right'])
        self.chance = _by_chance(max(self.wins.values(), default=0), len(chosen)) if chosen else 1.0

    def __repr__(self):
        out = ['' if self.first else 'This sheet was scored before: these are the first answers.']
        out.append(', '.join(f'{n} was better {k} times' for n, k in self.wins.items()) + f', neither {self.none} times. '
                   f'A coin does as well or as badly in {self.chance:.0%} of cases.')
        if self.same:
            out.append(f'{self.same} rows showed one picture twice; in {self.fooled} of them a side was called better.')
        kinds = dict.fromkeys(r['kind'] for r in self.rows if r['left'] != r['right'])
        for kind in kinds:
            rows = [r for r in self.rows if r['kind'] == kind and r['left'] != r['right']]
            out.append(f'  {kind}: ' + ', '.join(
                f"{r['x']}, {r['y']} {'neither' if r['answer'] == 'none' else r[r['answer']]}" for r in rows))
        return '\n'.join(line for line in out if line)


@call
def blind(w, pictures, *, rows=12, size=128, kinds=None, seen=(), out=None, lot=None):
    """Makes a sheet for a blind choice between two pictures of one place, and scores it.

    When: I believe that my version is better. Would somebody choose it who does not know which one is mine?
    Changes: nothing of the photograph. It writes a new folder with the sheet, and the key into another one;
        delete both when you are done. It never asks.
    Group: Beside the calls
    Asked as: blind test, which is better, choose, compare two versions, a judge, unbiased, by lot, random places, vote, prove that it
        is better, a or b, side by side
    Arguments:
        w (a window): says where in the full-size picture the places lie.
        pictures (two pictures by name): {'today': a, 'mine': b}, each [i, j, red green blue] over the
            place, or a merge.
        rows (a count): how many places are shown, the rows with one picture twice not counted. Fewer, where
            the place has no room for so many 100 px apart.
        size (pixels): the side of each cut, 32 to 400. Beside it the same cut stands 3 times as large.
        kinds (masks by name): {'pits': mask, ...}: places are drawn from each in turn. Without it, half are
            drawn from where the two differ most, half from anywhere.
        seen (places, [(x, y), ...]): places that the judge knows already; none is drawn within 100 px of
            one.
        out (a folder): where the sheet goes, and never inside a capture. Without it, the window's store.
        lot (a number): makes the same draw again, for a check. Without it nobody can know the draw.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=400, store=m.store)
        a = fold(w)
        b = fold(w, without='clamp')
        s = blind(w, {'with the clamp': a, 'without it': b}, rows=3, size=64)
        print(s)                                         # look at the files, then:
        r = s.score({n: 'none' for n in range(1, s.rows + 1)})
        print(r)
        numpy.hstack([a.light, b.light])
    Gives: a sheet: .files, a picture for each row, two cuts side by side in one light, at full size and
        larger; which one stands left is drawn by lot. s.score(answers) writes the answers down, then opens
        the key and counts: how often each picture was the better one, how often a coin does as well or as
        badly, and every place. 2 rows more show one picture twice: who finds one side better there sees
        what is not there, and the score says so. Sheet(folder), from bench.blind, opens a sheet in another
        program.
    Costs: a small folder. One light for both cuts of a row, set by the first picture.
    Cannot: judge a whole render, or lay the single shots beside the two: judge does both. Hide what gives itself away: who has seen the change knows it again, and so does the program
        that made both. Let somebody else judge, and name the places you showed them in seen=. The key is a
        plain file: nothing stops who looks for it, and the folder's sheet.json names it. A place by lot can
        be black ground, or one your change never touched: 7 of 8 rows showed no difference where a change
        was in one corner. Give kinds=. Few rows prove little: 5 of 5 is still 1 in 16 by chance. This call
        moves to the shelf when a shelf tool can take a window.
    Near: judge, offer, replay, texture
    """
    if len(pictures) != 2:
        raise ValueError(f'two pictures, by name; there are {len(pictures)}')
    for p in pictures.values():
        _same_place(w, p)
    names = list(pictures)
    light = [np.asarray(getattr(p, 'light', p), np.float32) for p in pictures.values()]
    if any(p.shape[:2] != w.shape for p in light) or light[0].shape != light[1].shape:
        raise ValueError(f'both pictures lie over the place, {w.shape}; they are {[p.shape for p in light]}')
    if not 32 <= size <= 400 or size > min(w.shape):
        raise ValueError(f'a cut is 32 to 400 pixels, and no larger than the place; it is {size}')
    draw = np.random.default_rng(secrets.randbits(128) if lot is None else lot)
    left, top = w.where(0, 0)
    if kinds is None:
        apart = np.abs(light[0] - light[1]).reshape(*w.shape, -1).max(-1)
        kinds = {'where they differ': apart >= max(np.quantile(apart, .9), 1e-3), 'anywhere': np.ones(w.shape, bool)}
    h = size // 2
    inside = np.zeros(w.shape, bool)
    inside[h:w.shape[0] - h + 1, h:w.shape[1] - h + 1] = True
    left_over = {}
    for kind, mask in kinds.items():
        where = np.argwhere(np.asarray(mask, bool) & inside)
        left_over[kind] = list(draw.permutation(where)) if len(where) else []
    used, places = [tuple(p) for p in seen], []
    while len(places) < rows + SAME and any(left_over.values()):
        for kind, where in left_over.items():
            while where and len(places) < rows + SAME:
                i, j = (int(v) for v in where.pop())
                if all(math.hypot(left + j - x, top + i - y) >= APART for x, y in used):
                    places.append((kind, i, j))
                    used.append((left + j, top + i))
                    break
    if len(places) <= SAME:
        raise ValueError(f'only {len(places)} places {APART} pixels apart were found, {SAME} of which would show one '
                         'picture twice: open a larger place, or name fewer as seen')
    order = draw.permutation(len(places))
    twice = set(draw.permutation(len(places))[:SAME].tolist())
    store = closed.folder(out or w.store)
    name = 'blind-' + secrets.token_hex(4)
    folder, keys = store / name, pathlib.Path(w.store) / 'keys'
    folder.mkdir(parents=True)
    keys.mkdir(parents=True, exist_ok=True)
    gain = np.array([1.0])
    if light[0].ndim == 3:
        mean = np.maximum(light[0].reshape(-1, 3).mean(0), 1e-3)
        gain = np.clip(mean[1] / mean, .5, 4)
    key = []
    for row, n in enumerate(order, 1):
        kind, i, j = places[n]
        side = [int(v) for v in draw.permutation(2)]
        if n in twice:
            side = [side[0]] * 2
        cut = np.s_[i - h:i - h + size, j - h:j - h + size]
        white = max(float(np.quantile(light[0][cut] * gain, .98)), 50.0)
        codes = [picture(light[s][cut] * gain, 0, white) for s in side]
        save_png(_row(codes, size), folder / f'row-{row:02}.png')
        key.append({'row': row, 'kind': kind, 'x': left + j, 'y': top + i, 'left': names[side[0]], 'right': names[side[1]]})
    (keys / f'{name}.json').write_text(json.dumps(key, indent=1))
    (folder / 'sheet.json').write_text(json.dumps({'rows': len(key), 'key': str(keys / f'{name}.json')}))
    return Sheet(folder)


def _row(codes, size, times=3, gap=8):
    big = [c.repeat(times, 0).repeat(times, 1) for c in codes]
    out = np.full((size * times, 2 * size + 2 * size * times + 5 * gap, 3), GREY, np.uint8)
    x = gap
    for c in codes:
        out[size:2 * size, x:x + size] = c
        x += size + gap
    for c in big:
        out[:, x:x + size * times] = c
        x += size * times + gap
    return out

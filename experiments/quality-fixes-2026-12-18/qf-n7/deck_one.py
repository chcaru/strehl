"""The deck of line 4f: six cards.   WALK=walk-lots python -B deck_one.py DECK KEYS TO    (DECK and KEYS as - -: only TO/planted-one.png, the three planted cards for the author; no key is made)

One card is the slab, the file as it is and the file with mend 50 of window two left out. Two show one picture twice, three have a straight side planted into one of the two (seed 422): places by lot from both windows
by the rule of the two boxes. The planted side is as strong, after the look, as the one at the slab in the file. Counted by `count.py one`, committed before a key exists."""
import json
import sys

import cards as k_
import depth
import see
import steps as s
import try_one as one
from cards import cell, codes8, write
from lots import THINGS, W, X, Y, cv2, grounds, np
from steps import grid, lay, plane, shown, square, through, up

N, SEED = 120, 422
rng = np.random.default_rng(SEED)
frame = lambda x, y: one.box_of(x, y, N)
grey = lambda v: np.float32(v).mean(-1) / 257


def slab():
    """Where the side runs in the file, and how strong it is there: the middle step over its longest run."""
    x, y = one.PLACE
    v = grey(shown(one.box_of(x, y, 60)))
    j = one.side(np.repeat(v[..., None], 3, -1))['column']
    g = np.diff(v, axis=1)[:, j]
    on, best, start = np.abs(g) > 12, (0, 0), None
    for i, o in enumerate([*on, False]):
        if o and start is None:
            start = i
        if not o and start is not None:
            best, start = max(best, (i - start, start)), None
    n, i = best
    return x - 30 + j + 1, y - 30 + i + n // 2, n, float(np.median(np.abs(g[i:i + n])))


def places(count):
    """Places by lot from both windows, 100 px and more from the slab and from the five, each heard by both boxes at one depth; no black ground within 20 px."""
    away = [one.PLACE] + [((a + b) / 2 - X, (c + e) / 2 - Y) for _, a, b, c, e in THINGS.values()]
    some, sizes = [], {n: g['light'].size for n, g in grounds.items()}
    while len(some) < 60:
        name = 'one' if rng.random() < sizes['one'] / sum(sizes.values()) else 'two'
        g = grounds[name]
        h, w = g['light'].shape
        i, j = int(rng.integers(115, h - 115)), int(rng.integers(115, w - 115))
        x, y = j + g['corner'][0], i + g['corner'][1]
        if g['black'][i - 20:i + 20, j - 20:j + 20].any() or any(np.hypot(x - a, y - b) < 100 for a, b in away) or any(max(abs(x - p['at'][0]), abs(y - p['at'][1])) < N for p in some):
            continue
        some.append(dict(window=name, at=[x, y]))
    depth.heard(some)
    ok = [p for p in some if abs(p['small box'] - p['larger box']) <= 5 and 1 <= p['larger box'] <= 180]
    print('places drawn', len(some), 'both boxes at one depth', len(ok), flush=True)
    return ok


def planted(p, strong):
    """The file's square with a straight side: an even light that begins at a line of 15 to 20 px and fades over 8 px to one side of it."""
    long, down, turn = int(rng.integers(15, 21)), bool(rng.integers(2)), 1 if rng.integers(2) else -1
    f = frame(*p['at'])
    L, z = see.final(f), s.OFF - s.BOX + N // 2
    i, j = np.indices(L.shape[:2], np.float32) - z
    along, across = (i, turn * j) if down else (j, turn * i)
    m = np.where(across >= 0, np.clip(1 - across / 8, 0, 1), 0) * np.clip((long / 2 - np.abs(along)) / 2 + .5, 0, 1)
    c, k = np.cbrt(np.maximum(L, 0)), s.slopes(L[43:-43, 43:-43], s.shown(f))
    put = lambda t: np.float32(L + (c + m[..., None] * t * 40 / k) ** 3 - c ** 3)
    was, h = grey(shown(f)), long // 2 - 1

    def step(t):
        v = grey(through(put(t), f)) - was
        a = v if down else v.T
        q = N // 2
        return float(np.median(np.abs(a[q - h:q + h, q] - a[q - h:q + h, q - 1]))) if turn > 0 else float(np.median(np.abs(a[q - h:q + h, q] - a[q - h:q + h, q + 1])))
    low, high = 0., 1.
    while step(high) < strong:
        high *= 2
        if high > 8:
            return None
    for _ in range(12):
        t = (low + high) / 2
        low, high = (t, high) if step(t) < strong else (low, t)
    return through(put(high), f), {'long': long, 'down': down, 'step after the look': round(step(high), 1)}


def main(deck, keys, to):
    x, y, long, strong = slab()
    print('the side in the file: middle', x + X, y + Y, 'long', long, 'step', round(strong, 1), flush=True)
    f, some = frame(x, y), []
    c = square(f)
    without = through(lay(lay(up[c], c, grid), c, W.mends([('two', 50)])), f)

    def card(what, kind, window, pair, at, a, b, names, **more):
        shots = [codes8(through(plane(window, frame(*at), n), frame(*at))) for n in pair]
        some.append({'pictures': dict(zip(names, (codes8(a), codes8(b)))), 'shots': shots, 'under': [(n, None) for n in names], 'key': {'what': what, 'kind': kind, 'file px': [at[0] + X, at[1] + Y], 'planes': pair} | more})

    card('slab', 'slab', 'two', [112, 113], (x, y), shown(f), without, ('present', 'candidate'))
    ok, made = places(5), 0
    for p in ok:
        pair, now = [p['larger box'], p['larger box'] + 1], shown(frame(*p['at']))
        if made < 3:
            got = planted(p, strong)
            if got is None:
                print('no such side can be laid at', p['at'], flush=True)
                continue
            made += 1
            card(f'planted {made}', 'planted', p['window'], pair, p['at'], now, got[0], ('plain', 'planted'), **got[1])
            print(some[-1]['key'], flush=True)
        elif len(some) < 6:
            card(f'twice {len(some) - 3}', 'twice', p['window'], pair, p['at'], now, now, ('same', 'same again'))
    if len(some) != 6:
        sys.exit('too few places')

    def page(c, labels):
        at = {q: n for q, (n, _) in zip(labels, c['under'])}
        show = [('FIRST', c['pictures'][at['first']]), ('SECOND', c['pictures'][at['second']]), ('SHOT 1', c['shots'][0]), ('SHOT 2', c['shots'][1])]
        return np.vstack([np.hstack([cv2.copyMakeBorder(v, 26, 14, 125, 125, cv2.BORDER_CONSTANT, value=(40, 40, 40)) for _, v in show]), np.hstack([cell(v, (0, 0, 24, 24), N, n) for n, v in show])])

    readme = """6 cards, card-1 to card-6. Each card shows one small piece of the back of a beetle four times: FIRST and SECOND are two finished pictures of the same place, SHOT 1 and SHOT 2 are single shots of it that are sharp there. Above at full size, below at three times.
The white ticks round the large pictures mark a small square in the middle of each.

Two questions for each card:
1. Has either picture a straight or hard side at the ticks that the shots have not? Which: the first, the second, both, or neither?
2. Which of the two is nearer to the shots there, or are they alike?
A shot is noisier: that is no answer. FIRST and SECOND may be the same.

Look at every card by eye. Write the answers to a file. "side" is one of "first", "second", "both" and "neither"; "nearer" is one of "first", "second" and "alike"; "what" is a few words of what you saw and where:
{"1": {"side": "neither", "nearer": "alike", "what": "no difference seen"}, "2": ...}
"""
    if deck == '-':
        cv2.imwrite(str(W.pathlib.Path(to) / 'planted-one.png'), np.vstack([page(c, ['first', 'second']) for c in some if c['key']['kind'] == 'planted'])[..., ::-1])
        return
    for hand in (1, 2):
        write(deck, keys, hand, lambda c, labels, lot: [page(c, labels)], some, lambda lot, n: [['first', 'second'][int(k)] for k in lot.permutation(2)], readme, 'one')


if __name__ == '__main__':
    main(*sys.argv[1:])

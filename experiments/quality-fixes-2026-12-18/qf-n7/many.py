"""Line 3e: how common are such things, and of what kinds? Eighteen squares by lot beside their two sharp shots.

    WALK=walk-lots python -B many.py lot TO          the places (seed 420) into TO/many.json, and a sheet of the places for planting alone, TO/planting.png
    WALK=walk-lots python -B many.py deck DECK KEYS TO     DECK/hand-1 and hand-2 with a READ-ME, the keys into KEYS, a sheet of the two planted ones into TO
    WALK=walk-lots python -B many.py deck - - TO           the sheet of the two planted ones alone, for the author; no key is made

Of the lot, in its order: twelve squares as they are, four with the mean of the two planes beside the pair in the place of the finished square, and the rest to plant in. The author sees none of the first sixteen.
Counted by `count.py many`, committed before a key exists."""
import json
import sys

import cards as k_
import lots as q
import rests
import see
import steps as s
from cards import cell, codes8, reach, write
from lots import W, d, grounds, np, windows
from steps import blur, cv2, plane, through

N, HIGH, SEED = 120, 20, 420
FAR = 60 + s.OFF + 3                                                            # px that a middle keeps from the rim of a kept window, for the look
corner = lambda p: (p['at'][0] - N // 2 + s.BOX, p['at'][1] - N // 2 + s.BOX, N - 2 * s.BOX, N - 2 * s.BOX)
apart = lambda a, b, n=N: max(abs(a[0] - b[0]), abs(a[1] - b[1])) >= n          # no two squares share a px


def lot(to):
    calm = [r for r in json.loads((W.HERE / 'doubles.json').read_text('utf-8'))['doubles'] if r['role'] == 'calm']
    known = [(r['box'][0] + r['box'][2] / 2, r['box'][1] + r['box'][3] / 2) for k, r in enumerate(calm) if k in (1, 3, 4, 5)]      # the four that question 4 may try on; nothing else is left out
    pool, seen = [], None
    for name, g in grounds.items():
        ok = cv2.blur(g['black'], (N, N)) < .1
        ok[:FAR], ok[-FAR:], ok[:, :FAR], ok[:, -FAR:] = False, False, False, False
        i, j = np.nonzero(ok)
        at = np.stack([j + g['corner'][0], i + g['corner'][1]], 1)
        if seen is not None:                                                    # a px that both windows have is in the lot once
            (x0, y0), old = seen
            v = at - (x0, y0)
            inside = (v >= 0).all(1) & (v[:, 0] < old.shape[1]) & (v[:, 1] < old.shape[0])
            inside[inside] = old[v[inside, 1], v[inside, 0]]
            at = at[~inside]
        seen = (g['corner'], ok)
        pool += [(name, at)]
        print('window', name, 'px to choose from', len(at), flush=True)
    sizes = [len(v) for _, v in pool]
    rng, some, off = np.random.default_rng(SEED), [], 0
    for n in rng.permutation(sum(sizes))[:400]:
        name, at = pool[0] if n < sizes[0] else pool[1]
        x, y = (int(v) for v in at[n if n < sizes[0] else n - sizes[0]])
        if all(apart((x, y), o, 160) for o in known):
            some.append(dict(window=name, at=[x, y]))
        else:
            off += 1
    print('drawn', len(some) + off, 'of them near the four calm squares of line 1.2', off, flush=True)
    some = some[:90]
    for name, w in windows.items():
        mine = [p for p in some if p['window'] == name]
        x_ = [(p['at'][0], p['at'][1]) for p in mine]
        has = d.read(w, [(x - 10, y - 10, 20, 20, False) for x, y in x_] + [(x - 34, y - 34, 68, 68, True) for x, y in x_]) if mine else ()
        for p, small, large in zip(mine, has, has[len(mine):]):
            a, b, n = d.voice(small, w.numbers)[0], d.voice(large, w.numbers)[0], w.numbers
            p |= {'box': [p['at'][0] - 10, p['at'][1] - 10, 20, 20], 'small box': a, 'larger box': b, 'pair': None}
            p['glint, px'] = q.to_glint(p)
            if a is None or b is None or abs(a - b) > 5 or not 2 <= n.index(b) <= len(n) - 3:
                continue
            k = n.index(b)
            p['pair'] = [b, n[max((k - 1, k + 1), key=lambda v: large[v])]]
    got, passed = [], []
    for p in some:
        if len(got) == 24:
            break
        if all(apart(p['at'], o['at']) for o in got):
            (got if p['pair'] else passed).append(p)
    near = lambda v: f"{sum(p['glint, px'] <= 20 for p in v)} of {len(v)}"
    told = {'px to choose from': dict(zip(grounds, sizes)), 'taken': len(got), 'passed over': len(passed), 'within 20 px of a glint, taken': near(got), 'the same, passed over': near(passed),
            'passed over for no voice': sum(p['small box'] is None or p['larger box'] is None for p in passed), 'the first sixteen in window one': sum(p['window'] == 'one' for p in got[:16])}
    print(told, flush=True)
    if len(got) < 22:
        sys.exit('too few places')
    for p in got:                                                               # of each tenth of the square the share of px whose sharpest plane lies within 6 of the pair
        m = np.load(f"G:/strehl-work/qf-n7/sharp/sharp-{p['window']}.npz")['plane']
        x0, y0 = grounds[p['window']]['corner']
        i, j = (p['at'][1] - 60 - y0) // 2, (p['at'][0] - 60 - x0) // 2
        v = np.abs(m[i:i + 60, j:j + 60].astype(int) - p['pair'][0]) <= 6
        p['sharp'] = np.round(v.reshape(10, 6, 10, 6).mean((1, 3)), 2).tolist()
    to = W.pathlib.Path(to)
    (to / 'many.json').write_text(rests.lines(json.dumps({'told': told, 'places': got}, indent=1)) + '\n', 'utf-8', newline='\n')
    cells = [cell(codes8(s.shown(corner(p))), (0, 0, N, N), N, str(k)) for k, p in list(enumerate(got))[16:22]]
    cv2.imwrite(str(to / 'planting.png'), k_.page(cells, 3, 2)[..., ::-1])


# By eye, from planting.png: (which place, the middle of the soft patch in the square of 120 px), (which place, the course of a true line there)
PATCH, LINE = (16, (95, 68)), (19, [(35, 75), (48, 58), (62, 43), (72, 29)])


def patch(shape, x, y, rng):
    """A blot of some 14 px with no straight side, 1 inside, soft at its rim."""
    i, j = np.indices(shape, np.float32)
    rim = cv2.GaussianBlur(np.float32(rng.normal(size=shape)), (0, 0), 3)
    return cv2.GaussianBlur(np.float32(np.hypot((i - y) / .8, j - x) < 7 + 2.5 * rim / rim.std()), (0, 0), 1.6)


def main(deck, keys, to):
    places, some = json.loads((W.pathlib.Path(to) / 'many.json').read_text('utf-8'))['places'], []

    def card(what, kind, p, light=None, box=None, high=None, sense=()):
        b = corner(p)
        end = s.shown(b) if light is None else through(light, b)
        some.append({'pictures': [codes8(end), *(codes8(through(plane(p['window'], b, n), b)) for n in p['pair'])], 'under': [],
                     'key': {'what': what, 'kind': kind, 'planes': p['pair'], 'box': box, 'steps high': high, 'sense': list(sense), 'sharp': p['sharp']}})

    for k, p in enumerate(places[:12] if deck != '-' else ()):
        card(f'square {k}', 'square', p)
    for k, p in enumerate(places[12:16] if deck != '-' else ()):
        card(f'nothing {k}', 'nothing', p, plane(p['window'], corner(p), min(p['pair']) - 1, max(p['pair']) + 1))
    for what, (at, where) in (('patch', PATCH), ('line', LINE)):
        p = places[at]
        f = corner(p)
        L = see.final(f)
        k, z = s.slopes(L[43:-43, 43:-43], s.shown(f)), s.OFF - s.BOX
        if what == 'patch':
            box = (where[0] - 8, where[1] - 7, 17, 15)
            m = patch(L.shape[:2], where[0] + z, where[1] + z, np.random.default_rng([SEED, 1]))[..., None]
            c = np.cbrt(np.maximum(L, 0))
            put = lambda t: L + np.maximum(c + m * t * HIGH * np.float32([-1, .15, 0]) / k, 0) ** 3 - c ** 3      # laid under the skin's own drawing, which stays
        else:
            on = np.array(where)
            box = (int(on[:, 0].min()) - 3, int(on[:, 1].min()) - 3, int(np.ptp(on[:, 0])) + 7, int(np.ptp(on[:, 1])) + 7)
            m8 = np.zeros(L.shape[:2], np.uint8)
            cv2.polylines(m8, [(on + z).astype(np.int32)], False, 1, 5)
            m, beside = see.carried(L, m8)
            put = lambda t: L + m * min(t, 1) * (beside - L)
        stands = lambda t: see.whole(np.float32(put(t)), L, f, (box[0] + f[0] - s.BOX, box[1] + f[1] - s.BOX, box[2], box[3]), k)
        full = stands(1)
        if what == 'line' and full < HIGH:
            sys.exit(f'that line stands at {full:.1f} steps only')
        t = 1 if what == 'patch' else reach(stands, HIGH)                       # the patch's own change is 20 steps at the most: of a broad blot the height, calm light taken off, is only a part
        after = np.abs(blur(np.float32(through(np.float32(put(t)), f)) / 257) - blur(np.float32(s.shown(f)) / 257)).max()
        print(what, 'place', at, 'strength', round(t, 2), 'stands at', round(stands(t), 1), 'steps before the look, at most', round(float(after), 1), 'after it', flush=True)
        card(what, 'planted', p, np.float32(put(t)), box, round(stands(t), 1), ('more', 'other colour') if what == 'patch' else ('missing', 'other colour'))

    def pages(c, labels, lot):
        two = [1, 2] if lot.integers(2) else [2, 1]
        show = [('SHOT 1', c['pictures'][two[0]]), ('SHOT 2', c['pictures'][two[1]])]
        show.insert(int(lot.integers(3)), ('FINISHED', c['pictures'][0]))
        return [see.strips(show, N)]

    readme = """18 cards, card-1 to card-18. Each card shows one small piece of the back of a beetle three times: FINISHED is a finished picture, SHOT 1 and SHOT 2 are single shots of the same place. Above at full size, below at three times.
The finished picture was made from many shots. SHOT 1 and SHOT 2 are those that are sharp there.

One question for each card:
What does the finished picture have that neither shot has, and what do both shots have that it lacks or shows in another colour? For each: where, in words and in tenths of the square; what; plain or faint at full size; seen only at 3 times. Or: nothing. A shot is noisier and is out of focus in part: that is no answer. The finished picture may be a little crisper and has less grain. That is no answer.

For each thing say also which of these it is most like:
"olive": olive flecks, strokes or small marks
"line": a thin line or a bead of light, lost or dulled
"stain": a stain of violet, pink or crimson
"smooth": skin that has gone smooth, or is of another colour over a larger piece
"block": a block with hard edges
"else": something else

Tenths of the square: x runs from 0 at the left to 10 at the right, y from 0 at the top to 10 at the bottom. The small ticks round the large pictures stand at the tenths.
Look at every card by eye. "Nothing" is a full answer, an empty list. Take it where it is true.
Write the answers to a file. "is" is one of "more" (the finished picture has it, neither shot), "missing" (both shots have it, the finished picture lacks it or has it weaker) and "other colour"; "seen" is one of "plain", "faint" and "only at 3 times":
{"1": [{"x": 3.5, "y": 6, "is": "more", "like": "else", "what": "a small dark bar", "where": "left of the yellow patch", "seen": "faint"}], "2": [], ...}
"""
    for hand in (1, 2) if deck != '-' else ():
        write(deck, keys, hand, pages, some, lambda lot, n: [], readme, 'many')
    rows = [np.hstack([cell(v, (0, 0, N, N), N, n) for v, n in zip(c['pictures'], ('FINISHED', 'shot', 'shot'))]) for c in some[-2:]]
    cv2.imwrite(str(W.pathlib.Path(to) / 'planted.png'), np.vstack(rows)[..., ::-1])


if __name__ == '__main__':
    lot(*sys.argv[2:]) if sys.argv[1] == 'lot' else main(*sys.argv[2:])

"""Line 3f: a fault, or another depth rightly shown? 31 small cards, the finished place over the shots that can be sharp THERE.

    WALK=walk-lots python -B depth.py lot KEYS ANSWERS-1 ANSWERS-2 TO      after line 3e: its 19 places, 6 unnamed ones and 4 for the nothing-cards (seed 421) into TO/depth.json; TO/spare.png, the squares for planting
    WALK=walk-lots python -B depth.py deck DECK KEYS TO                    DECK/hand-1 and hand-2 with a READ-ME, the keys into KEYS
                                                                          (the deck waits for a ruling: `main` is not written yet)
    WALK=walk-lots python -B depth.py deck - - TO                          the two planted cards alone into TO/planted-f.png, for the author; no key is made

TO holds many.json, the squares of 3e. Counted by `count.py depth`, committed before a key exists. The author sees no card but the two planted ones."""
import json
import sys

import cards as k_
import lots as q
import many
import rests
import see
import steps as s
from cards import cell, codes8, reach, write
from count import key_of, said_in, same_spots
from lots import W, d, grounds, np, windows
from steps import blur, cv2, plane, through

N, SEED, TICKS = 60, 421, 16
frame = lambda x, y: (x - N // 2 + s.BOX, y - N // 2 + s.BOX, N - 2 * s.BOX, N - 2 * s.BOX)
tenth = lambda v: min(max(int(v // 12), 0), 9)


def heard(some):
    """The plane that the box of 20 px round each place names, and the one of that box grown by 24 px; no voice is asked for."""
    for name, w in windows.items():
        mine = [p for p in some if p['window'] == name]
        has = d.read(w, [(p['at'][0] - 10, p['at'][1] - 10, 20, 20, False) for p in mine] + [(p['at'][0] - 34, p['at'][1] - 34, 68, 68, True) for p in mine]) if mine else ()
        for p, a, b in zip(mine, has, has[len(mine):]):
            p['small box'], p['larger box'] = d.voice(a, w.numbers)[3], d.voice(b, w.numbers)[3]


def shots(p):
    """The planes under a card: those that the two boxes name, 4 and 8 to each side of both, and the first of the square's own pair."""
    n = windows[p['window']].numbers
    return sorted({v + o for v in (p['small box'], p['larger box']) for o in (-8, -4, 0, 4, 8) if v + o in n} | {p['pair'][0]})


def lot(keys, first, second, to):
    to = W.pathlib.Path(to)
    squares, keys = json.loads((to / 'many.json').read_text('utf-8'))['places'], [key_of(keys, h) for h in (1, 2)]
    saids = [{k['what']: said[k['card']] for k in key} for key, said in ((k, said_in(p, k)) for k, p in zip(keys, (first, second)))]
    out, named = [], []
    of = lambda k, u, v, kind, **more: dict(kind=kind, square=k, window=squares[k]['window'], at=[squares[k]['at'][0] - 60 + u, squares[k]['at'][1] - 60 + v], pair=squares[k]['pair'], sharp=squares[k]['sharp'][tenth(v)][tenth(u)]) | more
    for k in range(12):
        a, b = (said[f'square {k}'] for said in saids)
        named += [(k, 12 * float(v['x']), 12 * float(v['y'])) for v in (*a, *b)]
        for i, j in same_spots(a, b):
            u, v = (int(round(6 * (float(a[i][c]) + float(b[j][c])))) for c in 'xy')
            out.append(of(k, u, v, 'named', like=[a[i]['like'], b[j]['like']], seen=[a[i]['seen'], b[j]['seen']]))
    rng, taken = np.random.default_rng(SEED), []

    def free(k, u, v):
        g, (x, y) = grounds[squares[k]['window']], (squares[k]['at'][0] - 60 + u, squares[k]['at'][1] - 60 + v)
        i, j = y - g['corner'][1], x - g['corner'][0]
        return all(o != k or np.hypot(u - a, v - b) >= 24 for o, a, b in (*named, *taken)) and not g['black'][i - 10:i + 10, j - 10:j + 10].any()

    draw = lambda: (int(rng.integers(12)), int(rng.integers(12, 108)), int(rng.integers(12, 108)))
    while sum(p['kind'] == 'unnamed' for p in out) < 6:
        t = draw()
        if free(*t):
            taken.append(t)
            out.append(of(*t, 'unnamed'))
    heard(out)
    passed, some = 0, []                                                        # where the square's own pair is not sharp, and both boxes name another depth: forty of the lot are asked at once, the first four that hold are taken
    while len(some) < 40:
        t = draw()
        if free(*t) and squares[t[0]]['sharp'][tenth(t[2])][tenth(t[1])] < .5:
            some.append((t, of(*t, 'nothing')))
    heard([p for _, p in some])
    for t, p in some:
        if sum(o['kind'] == 'nothing' for o in out) == 4:
            break
        if not free(*t):
            continue
        if abs(p['small box'] - p['larger box']) <= 5 and abs(p['small box'] - p['pair'][0]) > 8 and {p['small box'] - 1, p['small box'] + 1} <= set(windows[p['window']].numbers):
            taken.append(t)
            out.append(p)
        else:
            passed += 1
    for p in out + [p for _, p in some]:                                        # told in the log: does the map's word hold against the two boxes?
        print(p['kind'], p['square'], 'share sharp', p['sharp'], 'small box', p['small box'], 'larger box', p['larger box'], 'own pair', p['pair'][0], flush=True)
    (W.HERE / 'depth.json').write_text(rests.lines(json.dumps([[p['kind'], p['square'], *p['at'], p['sharp'], p['small box'], p['larger box'], p['pair'][0]] for p in out + [p for _, p in some]], indent=1)) + '\n', 'utf-8', newline='\n')      # kind, square, x, y of the merge, share by the map, the two boxes, the own pair
    if sum(o['kind'] == 'nothing' for o in out) < 4:
        sys.exit(f'too few places for the nothing-cards; passed over {passed}')
    told = {'nothing-cards, places passed over': passed, 'of the 19 both boxes within 5 planes': sum(abs(p['small box'] - p['larger box']) <= 5 for p in out if p['kind'] == 'named'),
            'of the 19 the own pair within 8 of either box': sum(min(abs(p['pair'][0] - p[b]) for b in ('small box', 'larger box')) <= 8 for p in out if p['kind'] == 'named')}
    print(told)
    for p in out:
        g = grounds[p['window']]
        x, y = p['at'][0] - g['corner'][0], p['at'][1] - g['corner'][1]
        p['room'] = int(min(x, y, g['light'].shape[1] - x, g['light'].shape[0] - y))
        print(p['kind'], p['square'], 'sharp', p['sharp'], 'boxes', p['small box'], p['larger box'], 'own', p['pair'][0], 'letters', len(shots(p)), 'px to the rim of the window', p['room'], flush=True)
    (to / 'depth.json').write_text(rests.lines(json.dumps({'told': told, 'places': out}, indent=1)) + '\n', 'utf-8', newline='\n')
    cells = []
    for k, p in list(enumerate(squares))[16:24]:
        v = cell(codes8(s.shown(many.corner(p))), (0, 0, 120, 120), 120, str(k))
        for i in range(10):
            for j in range(10):
                if p['sharp'][i][j] < .5:                                       # a dot where the square's own pair is not sharp
                    cv2.circle(v, (5 + 36 * j + 18, 26 + 36 * i + 18), 2, (255, 0, 255), -1)
        cells.append(v)
    cv2.imwrite(str(to / 'spare.png'), k_.page(cells, 4, 2)[..., ::-1])


if __name__ == '__main__':
    lot(*sys.argv[2:]) if sys.argv[1] == 'lot' else main(*sys.argv[2:])

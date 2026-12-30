"""Line 1.1b: the twelve addresses of the cards that are not of the five.   WALK=walk-lots python -B addresses.py   Written: addresses.json. No picture is drawn, and none of the five is read.

The addresses that an eye has passed, in the order of the lots (made, then the two near lots), the first of each patch: middles 120 px or more apart. Then the next by seed 415, by the rule of the two boxes,
first within 20 px of a glint until there are eight such, then anywhere."""
import json

import lots as q
import rests
from lots import THINGS, W, X, Y, cv2, np

LOCAL, OUT = W.pathlib.Path('G:/strehl-work/qf-n7/local'), W.HERE / 'addresses.json'
mid = lambda p: (p['box'][0] + p['box'][2] / 2, p['box'][1] + p['box'][3] / 2)
free = lambda p, some: all(p['window'] != o['window'] or np.hypot(*np.subtract(mid(p), mid(o))) >= 120 for o in some)

lots, near = (json.loads((W.HERE / f).read_text('utf-8')) for f in ('lots.json', 'near.json'))
two, three = (json.loads((LOCAL / f'pairs-{n}.json').read_text('utf-8')) for n in (2, 3))
passed = [(f'made {k}', v[0]) for k, v in enumerate(lots['made']) if two['made'].get(str(k), three['made'].get(str(k), {})).get('ok')]
passed += [(f'near {lot} {k}', p | {'pair': three['near'][f'{lot} {k}']['pair']}) for lot in ('skin', 'spot') for k, p in enumerate(near[lot]['places']) if three['near'][f'{lot} {k}']['pair']]
some = []
for name, p in passed:
    if free(p, some):
        some.append({'from': name, 'window': p['window'], 'box': p['box'], 'pair': p['pair'], 'glint, px': q.to_glint(p)})
beside = lambda: sum(p['glint, px'] <= 20 for p in some)
print('passed by an eye', len(passed), '; one of each patch', len(some), '; within 20 px of a glint', beside(), flush=True)
calm = [p for p in some if p['glint, px'] > 20][:4]                              # eight of the twelve lie beside a glint, so four at the most do not: the first four
some = [p for p in some if p['glint, px'] <= 20 or p in calm]

own = [q.around(w, a - X, c - Y, b - a + 1, e - c + 1) for n, (w, a, b, c, e) in THINGS.items() if n in ('blocks', 'ribs', 'thread')]
own = [float(np.median(v)) for v in zip(*own)]
told = []
for k, (where, enough) in enumerate(((cv2.erode(q.grounds['one']['glint'], np.ones((21, 21), np.uint8)) <= 20, lambda: beside() >= 8), (None, lambda: len(some) == 12))):
    lot, _, px = q.in_order([415, k], 'one', 21, 21, 150, own=own, some=where)
    q.heard(lot)
    seen = taken = 0
    for p in lot:
        if enough() or len(some) == 12:
            break
        seen += 1
        if p['pair'] and free(p, some):
            taken += 1
            some.append({'from': f'seed 415, {k}, {seen}', 'window': 'one', 'box': p['box'], 'pair': p['pair'], 'glint, px': p['glint, px']})
    told.append({'px to choose from': px, 'in the lot': len(lot), 'seen': seen, 'taken': taken})
    print(told[-1], flush=True)
for p in some:
    print(p, flush=True)
print('addresses', len(some), '; within 20 px of a glint', beside())
OUT.write_text(rests.lines(json.dumps({'addresses': some, 'lots of seed 415': told, 'within 20 px of a glint': beside()}, indent=1)) + '\n', 'utf-8', newline='\n')

# Line 2.5, seed 417: calm places where the walk by number named a step with nothing planted, 120 px or more apart, those within 20 px of a glint first. The first three of each step stay empty, six more are planted
walk, size = json.loads((W.HERE / 'steps.json').read_text('utf-8'))['calm'], {n: (b - a + 1, e - c + 1) for n, (_, a, b, c, e) in THINGS.items()}
pool = [{'from': f'calm {n}', 'window': THINGS[n][0], 'box': [r['at, file'][0] - X, r['at, file'][1] - Y, *size[n]], 'pair': r['pair'], 'the walk named': r['named']} for n, v in walk.items() for r in v if r.get('named')]
for p in pool:
    p['glint, px'] = q.to_glint(p)
pool = [pool[int(k)] for k in np.random.default_rng(417).permutation(len(pool))]
bases = {n: (np.load(q.both.OUT / f'base-{n}.npy', mmap_mode='r').shape, q.both.opened(n).where(0, 0)) for n in ('one', 'two')}


def reached(p, n=130):
    """The kept bare merge must reach the whole square and what the look reads round it, wherever the box lies in it by up to 25 px."""
    (h, w, _), (x0, y0) = bases[p['window']]
    x, y = mid(p)
    return n <= x - x0 <= w - n and n <= y - y0 <= h - n


print('the bare merge reaches', sum(map(reached, pool)), 'of', len(pool))
pool = [p for p in pool if reached(p)]
pool, got = sorted(pool, key=lambda p: p['glint, px'] > 20), []
for role, step, n in (('empty', 'restored', 3), ('empty', 'bare', 3), ('planted', None, 6)):
    k = 0
    for p in pool:
        if k < n and step in (None, p['the walk named']) and free(p, got):
            got.append(p | {'role': role})
            k += 1
    print('line 2.5', role, step, k, 'of', n)
for p in got:
    print(p)
kept = json.loads(OUT.read_text('utf-8')) | {'line 2.5': got}
OUT.write_text(rests.lines(json.dumps(kept, indent=1)) + '\n', 'utf-8', newline='\n')

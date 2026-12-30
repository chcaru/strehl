"""Part 4, step 1: the lot of places and the cards of their sharp planes. No weight is looked at, no fold is made. Lines: pass-lines-4.md. For these photographs only.

    python -B lot.py draw beetle         the pieces in their three groups, the lot -> told/4-lot-2-beetle.json
    python -B lot.py cards beetle        a card for each place that needs an eye -> the folder that another person reads
    python -B lot.py stands beetle ANSWERS   counts the answers of the eye check -> told/4-stands-beetle.json

The beetle's sum, least, greatest, pair and depth are this lane's kept arrays. The first form of this program, at 52d20b424, drew the void lot."""
import sys

import fall as A                                                                # first: the guard of memory, the scratch folders and the look for a flag
import json
import pathlib

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
CARDS = pathlib.Path('G:/strehl-work/blind-b/set-30')
SEED, FALL, PART, LEAST, LIT, SORT = 1229, 10., .25, 20, 30., np.log(1.25)
ONE, WITHIN, APART, NEAR, SPARE = .9, 3, 100, 40, 3                              # one depth: so many of the px within so many planes; px; px; reserves of each sort
STEPS, OTHER, TILE, CLOSE, BIG, GAINS = (-20, -8, -3, 0, 3, 8, 20), 14, 200, 150, 3, np.float32((2., 1., 1.6))
DISC_AWAY, DISC_BRIGHT, KNOWN = 20, 10., (4898, 3593, 12)                       # the sign of a glint's disc; (ii) and the plane that `sharpest` names there


def arrays(name):
    """sum, least, greatest, pair, the first of the pair or None, the plane of `sharpest` by px (-1: it has no word), corner, middles that are kept out"""
    if name == 'beetle':
        load = lambda f: np.load(A.MINE / f, mmap_mode='r')
        z = load('p1/sharp.npz')
        own = np.where(z['told'], z['plane'].astype(np.int32), -1).repeat(2, 0).repeat(2, 1)
        return A.light(A.SUM), load('p1/low.npy'), load('p1/high.npy'), load('p3/pair.npy'), np.load('G:/strehl-work/qf-mends2/edges-whole-2/rim-depth.npy').astype(np.int32), own, A.AT, list(A.SPOTS.values())
    z = np.load(A.OUT / f'given-{name}.npz')
    return z['sum'], z['low'], z['high'], z['pair'], None, z['own'].astype(np.int32), tuple(z['corner'].tolist()), []


def depth_of(own, kept):
    """(the plane of `sharpest`, the share of ALL px within 3 planes of it, the group)"""
    some = own[own >= 0]
    if not len(some):
        return None, 0., 'no one depth'
    d = int(np.median(some))
    share = float(((own >= 0) & (np.abs(own - d) <= WITHIN)).mean())
    return d, round(share, 3), 'no one depth' if share < ONE else 'two answers' if kept is not None and abs(float(np.median(kept)) - d) > WITHIN else 'one depth'


def draw(name):
    total, low, high, pair, depth, own, (X, Y), out = arrays(name)
    cut = lambda v, c: None if v is None else v[c]
    under = low - total
    lit = pair[..., 1] > LIT
    count, which, stat, _ = cv2.connectedComponentsWithStats(np.uint8((under > np.maximum(FALL, PART * low)).any(2) & lit), connectivity=8)
    pieces, left, px = [], {'under 20 px': 0, 'near the two spots': 0, 'a colour that does not lack': 0}, []
    for q in range(1, count):
        x, y, w, h, n = (int(v) for v in stat[q])
        if n < LEAST:
            left['under 20 px'] += 1
            continue
        s = np.s_[y:y + h, x:x + w]
        i, j = np.nonzero(which[s] == q)
        i, j = i + y, j + x
        if any((np.hypot(j + X - a, i + Y - b) <= NEAR).any() for a, b in out):
            left['near the two spots'] += 1
            continue
        miss, great, place = (np.median(v, 0) for v in (np.asarray(pair[i, j]) - total[i, j], high[i, j], pair[i, j]))
        if miss.min() <= 0:
            left['a colour that does not lack'] += 1
            continue
        d, share, group = depth_of(own[i, j], cut(depth, (i, j)))
        k = int(np.hypot(i - np.median(i), j - np.median(j)).argmin())
        turn = float(np.log(great[0] / great[1]) - np.log(place[0] / place[1]))
        pieces.append({'x': int(j[k]) + X, 'y': int(i[k]) + Y, 'px': n, 'first': d if depth is None else int(np.median(depth[i, j])), 'sharpest': d, 'within': share, 'group': group,
                       'sort': 'redder' if turn > SORT else 'greener' if turn < -SORT else 'alike', 'missing': [round(float(v), 1) for v in miss], 'pair': [round(float(v), 1) for v in place], 'greatest': [round(float(v), 1) for v in great], 'q': q})
        if group != 'one depth':
            px.append(np.stack((j + X, i + Y), 1))
    every = sum(p['px'] for p in pieces)
    print(name, ': pieces', len(pieces), '; left out', left, '; falling px in them', every)
    for group in ('one depth', 'no one depth', 'two answers'):
        some = [p for p in pieces if p['group'] == group]
        n = [p['px'] for p in some] or [0]
        print('  ', group, len(some), 'pieces,', sum(n), 'px,', round(100 * sum(n) / every, 1), 'in 100 of the falling px; by the brightest', {c: sum(p['sort'] == c for p in some) for c in ('greener', 'redder', 'alike')}, '; px of a piece, the middle and the most', int(np.median(n)), max(n))
    lot = np.random.default_rng(SEED)
    order = [pieces[k] for k in lot.permutation(len(pieces))]
    taken = []
    far = lambda x, y, some: all(np.hypot(x - t['x'], y - t['y']) >= APART for t in some)

    def take(some, n, role):
        got = 0
        for p in some:
            if got < n and p['q'] not in [t.get('q') for t in taken] and far(p['x'], p['y'], taken):
                taken.append(p | {'role': role})
                got += 1
        return got
    sorts = {c: [p for p in order if p['group'] == 'one depth' and p['sort'] == c] for c in ('redder', 'greener')}
    got = {c: take(sorts[c], 5, 'lot') for c in sorts}
    for c, d in (('redder', 'greener'), ('greener', 'redder')):
        if got[c] < 5:
            print('   only', got[c], c, ': the other sort fills up with', take(sorts[d], 5 - got[c], 'lot'))
    spare = take(sorts['redder'], SPARE, 'reserve')
    print('   in reserve, redder', spare, '; greener', take(sorts['greener'], 2 * SPARE - spare, 'reserve'), '; the lot has', sum(t['role'] == 'lot' for t in taken))

    r = A.MIDDLE
    ball = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r

    def round_(x, y):
        """The disc of 8 px as an index, or None at the edge."""
        a, b = x - X, y - Y
        if min(a, b) < r or a + r >= lit.shape[1] or b + r >= lit.shape[0]:
            return None
        i, j = np.nonzero(ball)
        return i + b - r, j + a - r
    # five px by lot from the other half
    px = np.concatenate(px) if px else np.zeros((0, 2), int)
    half, passed = [], 0
    for k in lot.permutation(len(px)):
        x, y = (int(v) for v in px[k])
        if len(half) == 5:
            break
        if not far(x, y, taken + half):
            continue
        c = round_(x, y)
        d, share, _ = (None, 0., '') if c is None else depth_of(own[c], None)
        if share < ONE:
            passed += 1
            continue
        half.append({'x': x, 'y': y, 'first': d, 'sharpest': d, 'within': share, 'map': None if depth is None else int(np.median(depth[c])), 'role': 'other half', 'pair': [round(float(v), 1) for v in np.median(np.asarray(pair[c]), 0)]})
    print('   of the other half', len(px), 'falling px; five by lot, passed over for want of one depth in the disc', passed)
    # quiet places: no px of the sum outside the planes' range in a disc of 8 px, and one depth by the same rule
    calm = cv2.erode(np.uint8(((total >= low) & (total <= high)).all(2) & lit), np.uint8(ball), borderType=cv2.BORDER_CONSTANT, borderValue=0)
    i, j = np.nonzero(calm)
    quiet, passed = [], 0
    for k in lot.permutation(len(i)):
        x, y = int(j[k]) + X, int(i[k]) + Y
        if len(quiet) == 10:
            break
        c = round_(x, y)
        if c is None or not far(x, y, taken + half + quiet):
            continue
        d, share, group = depth_of(own[c], cut(depth, c))
        if group != 'one depth':
            passed += 1
            continue
        quiet.append({'x': x, 'y': y, 'first': d if depth is None else int(np.median(depth[c])), 'sharpest': d, 'within': share, 'role': 'quiet', 'pair': [round(float(v), 1) for v in np.median(np.asarray(pair[c]), 0)]})
    print('   quiet places', len(quiet), '; passed over by the rule', passed)
    for p in taken + half:
        some = [q['first'] for q in taken if abs(q['first'] - p['first']) >= 20] or [q['first'] for q in quiet if abs(q['first'] - p['first']) >= 20]
        p['wrong'] = int(some[lot.integers(len(some))]) if some else None
    known = refused(name, lot, depth, own, (X, Y), round_, taken + half) if depth is not None else []
    for p in taken + half + quiet + known:
        print('  ', p)
    (HERE / f'told/4-lot-2-{name}.json').write_text(json.dumps({'seed': SEED, 'corner': [X, Y], 'places': taken, 'other half': half, 'quiet': quiet, 'must be refused': known}, indent=1) + '\n', 'utf-8')


def refused(name, lot, depth, own, corner, round_, some):
    """Three places where the plane in question is a glint's disc: (ii) with plane 12, and two by lot by the same sign."""
    w = A.opened()
    X, Y = corner
    of = lambda c, q: float(np.median(np.asarray(w.planes[q][c[0].min():c[0].max() + 1, c[1].min():c[1].max() + 1], np.float32)[c[0] - c[0].min(), c[1] - c[1].min()][:, 1]))
    x, y, q = KNOWN
    c = round_(x, y)
    out = [{'x': x, 'y': y, 'first': q, 'map': int(np.median(depth[c])), 'light': [round(of(c, q), 1), round(of(c, int(np.median(depth[c]))), 1)], 'role': 'must be refused'}]
    i, j = np.nonzero((own >= 0) & (np.abs(own - depth) > DISC_AWAY))
    looked = 0
    for k in lot.permutation(len(i))[:4000]:
        x, y = int(j[k]) + X, int(i[k]) + Y
        c = round_(x, y)
        if len(out) == 3:
            break
        if c is None or not all(np.hypot(x - t['x'], y - t['y']) >= APART for t in some + out):
            continue
        d, share, _ = depth_of(own[c], None)
        m = int(np.median(depth[c]))
        if share < ONE or abs(d - m) <= DISC_AWAY:
            continue
        looked += 1
        a, b = of(c, d), of(c, m)
        if a >= DISC_BRIGHT * max(b, 1.):
            out.append({'x': x, 'y': y, 'first': d, 'map': m, 'light': [round(a, 1), round(b, 1)], 'role': 'must be refused'})
    print('   discs of glints by the sign: found', len(out) - 1, 'of 2, looked at', looked)
    return out


READ = """One question for each card, and nothing else.

A card shows one place of one photograph in seven single shots, A to G, taken at different depths. The letters are laid by lot and tell nothing about the order.
The place is the point that the four yellow ticks at the edges of each picture aim at, in the middle of the picture. It is some 16 px wide in the top row, and some 50 px wide below.
The TOP row shows all seven at full size, one pixel for one pixel. Below, the same seven stand once more at three times that size, a little closer.
A black strip means that the kept part of the photograph ends there. All pictures of a card have the same brightness. Colours are only roughly true. Look at the card at 100 %, not shrunk.

THE QUESTION: in which picture is the surface at the ticks sharpest?
Answer for each card, one line: its name, then one of
   a letter         the surface at the ticks is drawn there, and in no other picture better. If two are alike, name both, the better first
   none             no picture draws a surface at the ticks. A soft, round or oval disc of light is not a surface: it is something that is sharp elsewhere
   cannot tell
A few words of reason, if you like.
"None" and "cannot tell" are good answers. You need not guess what the pictures are for. Please open nothing beside this folder.
"""


def tiles_of(w, x, y, planes, half):
    """The same square round a place out of each of these planes, colours roughly true; black past the edge of the window."""
    X, Y = w.where(0, 0)
    a, b, out = x - X, y - Y, []
    for q in planes:
        v = np.zeros((2 * half, 2 * half, 3), np.float32)
        y0, y1, x0, x1 = max(b - half, 0), min(b + half, w.shape[0]), max(a - half, 0), min(a + half, w.shape[1])
        v[y0 - b + half:y1 - b + half, x0 - a + half:x1 - a + half] = np.asarray(w.planes[w.numbers.index(q)][y0:y1, x0:x1], np.float32) * GAINS
        out.append(v)
    return out


def tone(tiles):
    """One tone for a card, from the 50 px at the mark of all its planes alike."""
    m = len(tiles[0]) // 2
    return float(np.percentile(np.stack([v[m - 25:m + 25, m - 25:m + 25].max(-1) for v in tiles]), 97))


def shown(v, n, white):
    v = np.uint8(255 * np.clip(v / white, 0, 1) ** (1 / 2.2) + .5)
    v = cv2.resize(v, None, fx=n, fy=n, interpolation=cv2.INTER_NEAREST)
    m, t = len(v) // 2, 6 * n
    for c in (np.s_[:t, m - 1:m + 1], np.s_[-t:, m - 1:m + 1], np.s_[m - 1:m + 1, :t], np.s_[m - 1:m + 1, -t:]):
        v[c] = 255, 255, 0
    return v


def seven(w, first):
    return [first + (s if first + s in w.numbers else -OTHER * int(np.sign(s))) for s in STEPS]


def deck(w, some, to, note, seed):
    """One card for each place, planes and cards laid by lot. What each shows goes into `note`, apart from the cards."""
    to.mkdir(parents=True)
    lot = np.random.default_rng(seed)
    key, gap, head, big = {}, 12, 26, CLOSE * BIG
    wide = 4 * big + 3 * gap
    left, close = (wide - 7 * TILE - 6 * gap) // 2, (TILE - CLOSE) // 2
    for p, k in zip(some, lot.permutation(len(some))):
        planes = seven(w, p['first'])
        assert len(set(planes)) == 7 and all(q in w.numbers for q in planes), (p, planes)
        planes = [planes[q] for q in lot.permutation(7)]
        tiles = tiles_of(w, p['x'], p['y'], planes, TILE // 2)
        white = tone(tiles)
        page = np.full((3 * head + TILE + 2 * big + 2 * gap, wide, 3), 60, np.uint8)
        write = lambda s, x, y: cv2.putText(page, s, (x, y), cv2.FONT_HERSHEY_SIMPLEX, .7, (235, 235, 235), 2, cv2.LINE_AA)
        for n, (v, s) in enumerate(zip(tiles, 'ABCDEFG')):
            x = left + n * (TILE + gap)
            page[head:head + TILE, x:x + TILE] = shown(v, 1, white)
            write(s, x + 4, head - 6)
            row, col = divmod(n, 4)
            x, y = col * (big + gap), head + TILE + gap + head + row * (big + head)
            page[y:y + big, x:x + big] = shown(v[close:close + CLOSE, close:close + CLOSE], BIG, white)
            write(s, x + 4, y - 6)
        card = f'card-{k + 1:02d}'
        assert cv2.imwrite(str(to / f'{card}.png'), page[..., ::-1])
        key[card] = {n: p.get(n) for n in ('x', 'y', 'first', 'sharp', 'role', 'sort')} | {'steps of A to G': [q - p['first'] for q in planes], 'stands if': [s for s, q in zip('ABCDEFG', planes) if abs(q - p['first']) <= 3]}
    (to / 'READ-ME.txt').write_text(READ, 'utf-8')
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(json.dumps(dict(sorted(key.items())), indent=1), 'utf-8')
    print(len(key), 'cards of', page.shape[1], 'x', page.shape[0], 'px')


def cards(name):
    from bench import window
    told = json.loads((HERE / f'told/4-lot-2-{name}.json').read_text('utf-8'))
    w = A.opened() if name == 'beetle' else window(A.WINDOWS[name]).inner
    some = told['places'] + told['other half'] + told['must be refused']
    deck(w, some, CARDS / name, A.MINE / f'keys/set-30/key-{name}.json', [SEED, 30, len(some)])


def answered(name, file):
    """The key with the answer of each card in it."""
    said = {}
    for line in pathlib.Path(file).read_text('utf-8').splitlines():
        if line.startswith('card-'):
            card, answer = (v.strip() for v in line.split('|')[:2])
            said[card] = answer
    key = json.loads((A.MINE / f'keys/set-30/key-{name}.json').read_text('utf-8'))
    assert said.keys() == key.keys(), 'a card has no answer'
    for card, k in key.items():
        k['said'], first = said[card], said[card].split(',')[0].strip()         # of two letters the first counts
        k['planes away'] = dict(zip('ABCDEFG', k['steps of A to G'])).get(first)
        k['stands'] = first in k['stands if']
        assert k['stands'] == (k['planes away'] is not None and abs(k['planes away']) <= 3)
    return key


def tell(card, k):
    print('  ', card, k['x'], k['y'], 'plane', k['first'], k['sort'] or '', '; said', k['said'], '' if k['planes away'] is None else f"= {k['planes away']:+d} planes", '->', 'STANDS' if k['stands'] else 'refused')


def stands(name):
    """Counts the answers against the key, by the lines fixed before the draw. The three that must be refused come first: if one is let stand, nothing else is counted."""
    key = answered(name, sys.argv[3])
    must = {c: k for c, k in key.items() if k['role'] == 'must be refused'}
    print('must be refused:')
    for one in must.items():
        tell(*one)
    if len(must) != 3 or any(k['stands'] for k in must.values()):
        sys.exit('ONE THAT MUST BE REFUSED WAS LET STAND: stop, no weight is looked at')
    seats(name, key)


def seats(name, key):
    """Who sits in the lot of ten, when the eye has spoken: a refused place gives its seat to the next of its sort in the reserve."""
    of = {(k['x'], k['y']): k['stands'] for k in key.values()}
    for role in ('lot', 'reserve', 'other half'):
        print(role + ':')
        for c, k in key.items():
            if k['role'] == role:
                tell(c, k)
    told = json.loads((HERE / f'told/4-lot-2-{name}.json').read_text('utf-8'))
    ok = lambda p: of[p['x'], p['y']]
    lot = [p for p in told['places'] if p['role'] == 'lot']
    spare, taken = [p for p in told['places'] if p['role'] == 'reserve' and ok(p)], [p for p in lot if ok(p)]
    for p in lot:
        if not ok(p) and spare:
            q = next((q for q in spare if q['sort'] == p['sort']), spare[0])     # the next of its sort, in the order drawn; else of the other
            spare.remove(q)
            taken.append(q | {'role': 'lot', 'in the seat of': [p['x'], p['y']]})
            print('   the seat of', p['x'], p['y'], 'goes to', q['x'], q['y'], q['sort'])
    half = [p for p in told['other half'] if ok(p)]
    print('ten places of the lot stand:', len(taken) == 10, len(taken), {c: sum(p['sort'] == c for p in taken) for c in ('redder', 'greener')}, '; of the other half', len(half), 'of', len(told['other half']))
    (HERE / f'told/4-stands-{name}.json').write_text(json.dumps({'places': taken, 'other half': half, 'quiet': told['quiet'], 'the eye refused': [[k['x'], k['y'], k['role']] for k in key.values() if not k['stands']]}, indent=1) + '\n', 'utf-8')


if __name__ == '__main__':
    {'draw': draw, 'cards': cards, 'stands': stands}[sys.argv[1]](sys.argv[2])
    A.peak()

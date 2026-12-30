"""My own count of the deck of line 3e, from the two answer files and the two keys. It shares no line with the lane's program.   python -B many.py KEYS ANSWERS-1 ANSWERS-2"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import base64
import collections
import itertools
import json
import zlib
import numpy as np

deck = []
for h in (1, 2):
    key = {k['what']: k for k in json.loads(zlib.decompress(base64.b85decode(open(f'{sys.argv[1]}/hand-{h}.sealed', 'rb').read())))}
    t = open(sys.argv[1 + h], encoding='utf-8').read()
    said = json.JSONDecoder().raw_decode(t[t.index('{'):])[0]
    deck.append({n: (k, said[str(k['card'])]) for n, k in key.items()})
assert set(deck[0]) == set(deck[1])
print('what a key says of a card:', sorted(next(iter(deck[0].values()))[0]))
far = lambda a, b: 12 * float(np.hypot(a['x'] - b['x'], a['y'] - b['y']))


def shared(A, B, reach=12):
    """The most pairs that can be made within reach, and of these the pairing with the least way."""
    best = ()
    small, big, turned = (A, B, False) if len(A) <= len(B) else (B, A, True)
    for n in range(len(small), 0, -1):
        got = [(sum(far(small[i], big[j]) for i, j in zip(I, J)), tuple(zip(I, J))) for I in itertools.combinations(range(len(small)), n) for J in itertools.permutations(range(len(big)), n) if all(far(small[i], big[j]) <= reach for i, j in zip(I, J))]
        if got:
            best = min(got)[1]
            break
    return [(big[j], small[i]) if turned else (small[i], big[j]) for i, j in best]


names = sorted(deck[0], key=lambda n: (deck[0][n][0]['kind'], int(n.split()[1]) if n.split()[-1].isdigit() else 0))
total, kinds, plain, squares = [], collections.Counter(), 0, set()
for n in names:
    k, A = deck[0][n]
    B = deck[1][n][1]
    pairs = shared(A, B)
    print(f"{n} ({k['kind']}) box {k.get('box') if k['kind'] == 'planted' else ''} named {len(A)} and {len(B)}, both {len(pairs)}")
    for a, b in pairs:
        both = a['seen'] == b['seen'] == 'plain'
        print(f"     {far(a, b):4.1f} px apart | {a['is']}/{b['is']} | {a['like']}/{b['like']} | {a['seen']}/{b['seen']}{'  PLAIN TO BOTH' if both else ''} | {a['what'][:60]} || {b['what'][:60]}")
        if k['kind'] == 'square':
            kinds[a['like'] if a['like'] == b['like'] else 'differ'] += 1
            plain += both
            squares |= {n} if both else set()
    if k['kind'] == 'planted':
        for h, S in ((1, A), (2, B)):
            x0, y0, w, t = k['box']
            print('     hand', h, [(round(float(np.hypot(max(x0 - 12 * a['x'], 0, 12 * a['x'] - x0 - w), max(y0 - 12 * a['y'], 0, 12 * a['y'] - y0 - t))), 1), a['is'], a['like'], a['what'][:50]) for a in S])
    if k['kind'] == 'square':
        total.append(len(pairs))
print('squares with something', sum(v > 0 for v in total), 'of', len(total), '| things', sum(total), total, '| kinds', dict(kinds), '| plain to both', plain, 'on', len(squares))
sq = [n for n in names if deck[0][n][0]['kind'] == 'square']
print('by accident, a square', round(np.mean([len(shared(deck[0][a][1], deck[1][b][1])) for a in sq for b in sq if a != b]), 2))
for r in (6, 9, 12, 18):
    v = [len(shared(deck[0][n][1], deck[1][n][1], r)) for n in sq]
    print('within', r, 'px:', sum(v), 'things on', sum(q > 0 for q in v), 'squares')
from math import comb
up = lambda k, n: next(p for p in np.arange(0, 1.0001, .001) if sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1)) <= .025)
k = sum(v > 0 for v in total)
print('range', round(1 - up(12 - k, 12), 2), round(up(k, 12), 2))

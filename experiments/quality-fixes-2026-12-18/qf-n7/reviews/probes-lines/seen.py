"""My own count of the deck of line 1.2, from the two answer files and the two keys. It shares no line with the lane's program.   python -B seen.py KEYS ANSWERS-1 ANSWERS-2"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import base64
import json
import zlib
import numpy as np

deck, five = [], ['blocks', 'ribs', 'thread', 'streak', 'spot']
for h in (1, 2):
    key = {k['what']: k for k in json.loads(zlib.decompress(base64.b85decode(open(f'{sys.argv[1]}/hand-{h}.sealed', 'rb').read())))}
    t = open(sys.argv[1 + h], encoding='utf-8').read()
    said = json.JSONDecoder().raw_decode(t[t.index('{'):])[0]
    deck.append({n: (k, [(12 * a['x'], 12 * a['y'], a['is'], a['seen'], a['what']) for a in said[str(k['card'])]]) for n, k in key.items()})
assert set(deck[0]) == set(deck[1]) and all(deck[0][n][0]['box'] == deck[1][n][0]['box'] for n in deck[0])


def off(a, box):
    x0, y0, w, h = box
    return float(np.hypot(max(x0 - a[0], 0, a[0] - x0 - w), max(y0 - a[1], 0, a[1] - y0 - h)))


print('things named', [sum(len(v[1]) for v in d.values()) for d in deck])
for n in sorted(deck[0], key=lambda n: (deck[0][n][0]['kind'], n)):
    k = deck[0][n][0]
    print(f"\n{n} ({k['kind']}) box {k['box']} sense {k.get('sense')} steps {k.get('steps high')}")
    for h, d in enumerate(deck, 1):
        for a in d[n][1]:
            print(f"   hand {h}: {off(a, k['box']):5.1f} px off, {a[2]}, {a[3]}: {a[4][:80]}")
calm = [n for n in deck[0] if deck[0][n][0]['kind'] == 'calm']
print('\nPAIRS of the two hands within 12 px of each other')
for n in deck[0]:
    A, B = deck[0][n][1], deck[1][n][1]
    near = [(a, b) for a in A for b in B if np.hypot(a[0] - b[0], a[1] - b[1]) <= 12]
    print(f"   {n:10s} {deck[0][n][0]['kind']:7s} named {len(A)} and {len(B)}; pairs {len(near)}, of one sense {sum(a[2] == b[2] for a, b in near)}")
print('\nBY CHANCE on the calm squares, all six, the middle of the box 15 to 40 px from the middle of the square')
for n in five:
    w, h = deck[0][n][0]['box'][2:]
    for word, sense in (('the author\'s senses', set(deck[0][n][0]['sense'])), ('any sense', {'more', 'missing', 'other colour'})):
        got = []
        for c in calm:
            for x in range(120):
                for y in range(120):
                    if 15 <= np.hypot(x - 60, y - 60) <= 40:
                        got.append(all(any(off(a, (x - w / 2, y - h / 2, w, h)) <= 12 and a[2] in sense for a in d[c][1]) for d in deck))
        print(f'   {n:7s} {word:20s} both hands {100 * np.mean(got):.0f} in 100')

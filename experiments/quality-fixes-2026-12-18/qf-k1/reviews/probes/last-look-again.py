"""The last look counted once more, from the readers' own words and the key alone. No program of the lane is used, no picture is opened.

    python -B last-look-again.py <key.json> <answers of reader 1> <of reader 2>

A place is named if a given point lies within 15 px of a px of the piece. BY CHANCE: the same answers held to the places of all 33 other cards, each in turn. The LIST: what was named, in px of the upright merge; two answers within 20 px in one
picture are one thing. It is told for a picture lane, for no line."""
import json
import re
import sys
import numpy as np

key = json.load(open(sys.argv[1], encoding='utf-8'))
P = key['places']
said, listed = {}, []
for hand, f in zip('12', sys.argv[2:4]):
    cards = {c['card']: c for c in key['cards'][hand]}
    for line in open(f, encoding='utf-8'):
        q = re.match(r'\s*(\d+)\s*\|\s*([AB])\s*\|\s*(\d+)\s*,\s*(\d+)\s*\|\s*([13])x\s*\|\s*(.*)', line)
        if not q:
            if line.strip() and 'nothing' not in line:
                print('NOT AN ANSWER, reader', hand + ':', line.strip())
            continue
        c = cards[int(q[1])]
        side = 'newer' if q[2] == c['newer'] else 'chosen'
        p, at = P[c['place']], np.array([int(q[3]), int(q[4])])
        said.setdefault(hand, []).append((c['place'], side, at, q[5] == '1', q[6].strip()))
        x, y = np.array([p['x'], p['y']]) - p['shift'] + at - 100
        listed.append((side, int(x), int(y), hand, q[5] == '1', q[6].strip(), c['place']))
hit = lambda at, p: np.hypot(*(np.array(p['form']) + 100 + p['shift'] - at).T).min() <= key['reach']
n = len(P)
role = [p['role'] for p in P]
for hand, rows in said.items():
    print('reader', hand, 'named', len(rows), {(s, z): sum(r[1] == s and r[3] == (z == '1x') for r in rows) for s in ('newer', 'chosen') for z in ('1x', '3x')})
    for side in ('newer', 'chosen'):
        for word, full in (('full size', True), ('3 times too', False)):
            got = lambda k: [{q for q, s, at, one, _ in rows if s == side and (one or not full) and role[q] == r and hit(at, P[(q + k) % n] | {'form': P[(q + k) % n]['form']})} for r in ('lot', 'nothing lacks', 'must be caught')]
            own = got(0)
            chance = np.mean([[len(g) for g in got(k)] for k in range(1, n)], 0)
            print('  ', side, word, 'lot', len(own[0]), 'of 20, empty', len(own[1]), 'of 10, checks', len(own[2]), 'of 4 | by chance', chance.round(2).tolist(), '|', [(P[q]['x'], P[q]['y']) for q in sorted(own[0])])
print('nothing named in the newer picture: cards', {h: n - len({r[0] for r in v if r[1] == 'newer'}) for h, v in said.items()}, 'in the chosen', {h: n - len({r[0] for r in v if r[1] == 'chosen'}) for h, v in said.items()})
for side in ('newer', 'chosen'):
    left, things = [t for t in listed if t[0] == side], []
    for t in left:
        for g in things:
            if any(np.hypot(t[1] - u[1], t[2] - u[2]) <= 20 for u in g):
                g.append(t)
                break
        else:
            things.append([t])
    both = [g for g in things if {t[3] for t in g} == {'1', '2'}]
    full = [g for g in both if {t[3] for t in g if t[4]} == {'1', '2'}]
    print('\n' + side, 'things', len(things), '; by both readers', len(both), '; by both at full size', len(full))
    for g in sorted(both, key=lambda g: g not in full):
        x, y = np.mean([t[1:3] for t in g], 0).round().astype(int)
        known = next((f"{p['role']} {p.get('kind', '')} {p['x']},{p['y']}" for p in P if np.hypot(p['x'] - x, p['y'] - y) <= 25), '')
        print(f'   {x},{y}', 'both 1x' if g in full else 'one at 1x' if any(t[4] for t in g) else '3x', '|', ' // '.join(f'{t[3]}: {t[5]}' for t in g[:3])[:170], '|', known)

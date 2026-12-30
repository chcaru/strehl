"""The answers to the decks, by lines 1.1b, 1.2, 2.5, 3e, 3f and 4f of the page. No picture is opened.

    python -B count.py planes KEYS ANSWERS-1 ANSWERS-2      whether a plane of the window has the thing
    python -B count.py steps KEYS ANSWERS-1 ANSWERS-2       in which step it appears
    python -B count.py see KEYS ANSWERS-1 ANSWERS-2         line 1.2: whether the five are seen beside both sharp shots
    python -B count.py many KEYS ANSWERS-1 ANSWERS-2        line 3e: how many such things a square holds, and of which kinds
    python -B count.py depth KEYS ANSWERS-1 ANSWERS-2       line 3f: a fault, or another depth
    python -B count.py one KEYS ANSWERS-1 ANSWERS-2         line 4f: the file, or the file with one mend left out
    python -B count.py try                                  made readers on made keys: the honest one counts, and those that the page names do not

First whether each reader counts; the five are told only if both do."""
import base64
import json
import pathlib
import sys
import zlib

sys.path.insert(0, 'C:/strehl-scratch/impl/root')
import memguard                                                                 # noqa: E402

memguard.limit(2.5)
FIVE, STATES = ['blocks', 'ribs', 'streak', 'spot', 'thread'], ['shot 1', 'shot 2', 'bare', 'restored', 'mends', 'plain']
CHAIN = STATES[2:5]


def key_of(keys, hand):
    return json.loads(zlib.decompress(base64.b85decode((pathlib.Path(keys) / f'hand-{hand}.sealed').read_bytes())))


def said_in(path, key):
    text = pathlib.Path(path).read_text('utf-8')
    said = {int(k): v for k, v in json.loads(text[text.index('{'):text.rindex('}') + 1]).items()}
    if sorted(said) != sorted(k['card'] for k in key):
        sys.exit(f'answers for other cards: {sorted(said)}')
    return said


def planes_one(key, said):
    """What one reader said, by thing: ('plane', p), ('parts', {words: plane}), ('none', None) or ('cannot tell', None); and whether he counts."""
    out = {}
    for k in key:
        a, letters = said[k['card']], k['letters']
        w = str(a['drawn in']).strip()
        parts = {q: letters[v] for q, v in (a.get('parts') or {}).items() if v in letters}
        if w in letters:
            got = ('plane', letters[w])
        elif w == 'parts' and len(set(parts.values())) > 1:
            got = ('parts', parts)
        elif w == 'parts' and parts:
            got = ('plane', next(iter(parts.values())))
        elif w in ('none', 'cannot tell'):
            got = (w, None)
        else:
            sys.exit(f"card {k['card']}: no such answer: {w}")
        out[k['what']] = got
    made, foreign = ([k for k in key if k['kind'] == kind] for kind in ('made', 'foreign'))
    found, none = sum(out[k['what']][0] in ('plane', 'parts') for k in made), sum(out[k['what']][0] == 'none' for k in foreign)
    far = {k['what']: [abs(v - k['cut']) for v in ([out[k['what']][1]] if out[k['what']][0] == 'plane' else out[k['what']][1].values())] for k in made if out[k['what']][1] is not None}
    return out, {'made ones found, of 6': found, 'none at the foreign ones, of 6': none, 'planes from the one that was cut': far, 'counts': found >= 5 and none >= 5}


def planes_word(a, b):
    if a[0] == b[0] == 'none':
        return 'no plane of the window has it'
    if a[0] == b[0] == 'plane' and abs(a[1] - b[1]) <= 12:
        return f'a shot of another depth has it: {a[1]} and {b[1]}'
    if a[0] == b[0] == 'parts':
        return f'each part of it is in a shot of its own depth: {a[1]} and {b[1]}'
    return f'not settled: {a} and {b}'


def step_of(a, letters):
    """What the answers for one card say: (the word, the step or None)."""
    if str(a['what']).strip().lower() in ('', 'nothing'):
        return 'nothing', None
    at = {letters[q]: v for q, v in a['letters'].items()}
    if set(at) != set(STATES) or set(at.values()) - {'same', 'weaker', 'not there', 'cannot tell'}:
        sys.exit(f'no such answer: {a}')
    if 'same' in (at['shot 1'], at['shot 2']):
        return 'a shot has it', None
    end = '; the last row makes it plain' if at['plain'] == 'not there' else ''
    if at['shot 1'] == at['shot 2'] == 'not there':
        for n, s in enumerate(CHAIN):
            if all(at[q] == 'same' for q in CHAIN[n:]):
                before = [at[q] for q in CHAIN[:n]]
                if not before or before[-1] == 'not there':
                    return ('made by ' + s + end, s) if all(v == 'not there' for v in before) else ('not settled', None)
                first = next((q for q in range(n) if before[q] != 'not there'), n)
                if all(v == 'weaker' for v in before[first:]):
                    return f'begun by {CHAIN[first]}, made stronger by {s}{end}', f'{CHAIN[first]} and {s}'
                break
    return 'not settled', None


def steps_one(key, said):
    out = {k['what']: step_of(said[k['card']], k['letters']) for k in key}
    planted, empty = ([k for k in key if k['kind'] == kind] for kind in ('planted', 'empty'))
    right, wrong = sum(out[k['what']][1] == k['step'] for k in planted), sum(out[k['what']][1] is not None for k in empty)
    last = all(said[k['card']]['letters'][next(q for q, v in k['letters'].items() if v == 'mends')] == 'same' for k in key if out[k['what']][0] != 'nothing')
    return out, {'planted steps right, of 6': right, 'a step at the empty ones, of 6': wrong, 'the finished square is the same as itself': last, 'counts': right >= 5 and wrong <= 1 and last}


def steps_word(a, b):
    return a[0] if a[1] and a[1] == b[1] and a[0] == b[0] else f'by step {a[1]}, but: {a[0]} / {b[0]}' if a[1] and a[1] == b[1] else f'not settled: {a[0]} / {b[0]}'


def count(which, keys, *answers):
    one, word = (planes_one, planes_word) if which == 'planes' else (steps_one, steps_word)
    got = []
    for hand, path in enumerate(answers, 1):
        key = key_of(keys, hand)
        out, bars = one(key, said_in(path, key))
        got.append((out, bars))
        print('hand', hand, bars, flush=True)
        for k in key:
            if k['kind'] != 'five':
                print('   ', k['what'], {q: k[q] for q in ('cut', 'step', 'steps high') if k.get(q) is not None}, out[k['what']], flush=True)
    if len(got) == 2 and all(b['counts'] for _, b in got):
        for n in FIVE:
            print(n, '|', word(got[0][0][n], got[1][0][n]), flush=True)
    else:
        print('the five are not told: two readers who count are needed')


def try_():
    key = [dict(card=n + 1, what=w, kind='five' if n < 5 else 'made' if n < 11 else 'foreign', cut=40, letters={'A': 40, 'B': 48, 'C': 130}) for n, w in enumerate(FIVE + [f'card {q}' for q in range(12)])]
    for name, f, counts in (('honest', lambda k: 'B' if k['kind'] == 'made' else 'none', True), ('none everywhere', lambda k: 'none', False), ('a letter everywhere', lambda k: 'A', False), ('two made ones missed', lambda k: 'B' if k['kind'] == 'made' and k['card'] > 7 else 'none', False)):
        assert planes_one(key, {k['card']: {'drawn in': f(k)} for k in key})[1]['counts'] is counts, name
        print('planes:', name, counts)
    assert planes_word(('plane', 40), ('plane', 52)).startswith('a shot') and planes_word(('plane', 40), ('plane', 53)).startswith('not settled') and planes_word(('none', None), ('cannot tell', None)).startswith('not settled')
    letters = dict(zip('ABCDEF', STATES))
    key = [dict(card=n + 1, what=w, kind='five' if n < 5 else 'planted' if n < 11 else 'empty', step=CHAIN[n % 3], letters=letters) for n, w in enumerate(FIVE + [f'card {q}' for q in range(12)])]
    row = lambda *v: {'what': 'a block', 'letters': dict(zip('ABCDEF', v))}
    true = {s: row('not there', 'not there', *['same' if q >= n else 'not there' for q in range(3)], 'same') for n, s in enumerate(CHAIN)}
    nothing = {'what': 'nothing', 'letters': {}}
    for name, f, counts in (('honest', lambda k: true[k['step']] if k['kind'] == 'planted' else nothing, True), ('the same for every letter', lambda k: row(*['same'] * 6), False),
                            ('not there for every letter but the last state', lambda k: row(*['not there'] * 4, 'same', 'not there'), False), ('nothing everywhere', lambda k: nothing, False),
                            ('a step at two empty ones', lambda k: true['bare'] if k['card'] in (12, 13) else true[k['step']] if k['kind'] == 'planted' else nothing, False),
                            ('the finished square not the same as itself', lambda k: row(*['not there'] * 6) if k['card'] == 12 else true[k['step']] if k['kind'] == 'planted' else nothing, False)):
        assert steps_one(key, {k['card']: f(k) for k in key})[1]['counts'] is counts, name
        print('steps:', name, counts)
    for a, w in ((row('not there', 'not there', 'weaker', 'same', 'same', 'not there'), 'begun by bare, made stronger by restored; the last row makes it plain'), (row('same', 'not there', 'same', 'same', 'same', 'same'), 'a shot has it'),
                 (row('weaker', 'not there', 'same', 'same', 'same', 'same'), 'not settled'), (row('not there', 'not there', 'weaker', 'not there', 'same', 'same'), 'not settled'), (true['mends'], 'made by mends')):
        assert step_of(a, letters)[0] == w, (a, step_of(a, letters))
        print('steps:', w)


SENSE = {'blocks': ('more', 'other colour'), 'ribs': ('more', 'other colour'), 'streak': ('more', 'other colour'), 'spot': ('more', 'other colour'), 'thread': ('missing', 'other colour')}


def reach(a, box):
    """Px from what a reader named, in tenths of the square, to the box; 0 inside it."""
    x, y = 12 * float(a['x']), 12 * float(a['y'])
    return ((max(box[0] - x, x - box[0] - box[2], 0)) ** 2 + (max(box[1] - y, y - box[1] - box[3], 0)) ** 2) ** .5


def see_check(key, said):
    for k in key:
        for a in said[k['card']]:
            if a['is'] not in ('more', 'missing', 'other colour') or not (0 <= float(a['x']) <= 10 and 0 <= float(a['y']) <= 10):
                sys.exit(f"card {k['card']}: no such answer: {a}")


def see_one(key, said, dropped=()):
    """One reader: which of the made faults and of the five he names, within 12 px and in the right sense; at how many calm cards he names anything."""
    hit = {k['what']: [a for a in said[k['card']] if reach(a, k['box']) <= 12 and a['is'] in k['sense']] for k in key if k['kind'] != 'calm'}
    strong, weak = (sum(bool(hit[k['what']]) for k in key if k['kind'] == kind) for kind in ('strong', 'weak'))
    calm = sum(bool(said[k['card']]) for k in key if k['kind'] == 'calm' and k['what'] not in dropped)
    return hit, {'strong ones named, of 3': strong, 'weak ones named, of 3': weak, 'calm cards with something': calm, 'counts': strong == 3 and weak >= 2 and calm <= 1}


def see_both(keys, saids):
    """The calm cards where both name a thing within 12 px of each other leave the count and go to question 3."""
    at = [{k['what']: k['card'] for k in key} for key in keys]
    near = lambda a, b: ((float(a['x']) - float(b['x'])) ** 2 + (float(a['y']) - float(b['y'])) ** 2) ** .5 <= 1
    return [n for n in at[0] if n.startswith('calm') and any(a['is'] == b['is'] and near(a, b) for a in saids[0][at[0][n]] for b in saids[1][at[1][n]])]


def see(keys, first, second):
    keys = [key_of(keys, h) for h in (1, 2)]
    saids = [said_in(p, k) for p, k in zip((first, second), keys)]
    for key, said in zip(keys, saids):
        see_check(key, said)
    dropped = see_both(keys, saids)
    got = [see_one(key, said, dropped) for key, said in zip(keys, saids)]
    print('calm cards that leave the count', dropped)
    for hand, (key, said, (hit, bars)) in enumerate(zip(keys, saids, got), 1):
        print('hand', hand, bars)
        for k in key:
            if k['kind'] != 'five':
                print('   ', k['what'], k['kind'], k.get('steps high'), '| named' if hit.get(k['what']) else '|', said[k['card']])
    if not all(b['counts'] for _, b in got):
        return print('the five are not told: two readers who count are needed')
    for n in FIVE:
        both = [bool(h[n]) for h, _ in got]
        print(n, '|', 'it is there' if all(both) else 'seen by one of two' if any(both) else 'not seen by a fresh eye', '|', [h[n] for h, _ in got])


def try_see():
    key = [dict(card=n + 1, what=w, kind='five', box=[40, 60, 20, 10], sense=SENSE[w]) for n, w in enumerate(FIVE)]
    key += [dict(card=n + 6, what=f'made {n}', kind='strong' if n < 3 else 'weak', box=[30, 30, 10, 10], sense=('more', 'other colour')) for n in range(6)] + [dict(card=n + 12, what=f'calm {n}', kind='calm', box=[50, 50, 10, 10], sense=()) for n in range(6)]
    on, off = {'x': 3, 'y': 3, 'is': 'more'}, {'x': 9, 'y': 9, 'is': 'more'}
    for name, f, counts in (('honest', lambda k: [on] if k['kind'] in ('strong', 'weak') else [], True), ('nothing everywhere', lambda k: [], False), ('something everywhere', lambda k: [on, {'x': 5, 'y': 5, 'is': 'more'}], False),
                            ('one strong one missed', lambda k: [on] if k['kind'] in ('strong', 'weak') and k['card'] != 6 else [], False), ('the wrong place', lambda k: [off] if k['kind'] in ('strong', 'weak') else [], False),
                            ('the wrong sense', lambda k: [on | {'is': 'missing'}] if k['kind'] in ('strong', 'weak') else [], False), ('one weak one missed and one calm card', lambda k: [on] if k['kind'] in ('strong', 'weak') and k['card'] != 11 or k['card'] == 12 else [], True)):
        assert see_one(key, {k['card']: f(k) for k in key})[1]['counts'] is counts, name
        print('see:', name, counts)
    said = {k['card']: [on] if k['kind'] in ('strong', 'weak') or k['card'] in (12, 13) else [] for k in key}
    assert see_both([key, key], [said, said]) == ['calm 0', 'calm 1'] and see_one(key, said, ['calm 0', 'calm 1'])[1]['counts'] and not see_one(key, said)[1]['counts']
    assert reach({'x': 4, 'y': 5.5}, [40, 60, 20, 10]) == 0 and reach({'x': 5.8, 'y': 5.5}, [40, 60, 20, 10]) <= 12 < reach({'x': 6.2, 'y': 5.5}, [40, 60, 20, 10])
    print('see: two calm cards that both name leave the count')


LIKE = ('olive', 'line', 'stain', 'smooth', 'block', 'else')


def same_spots(a, b):
    """The things that both hands name within 12 px of each other, the nearest first, each answer once: [(i, j)]."""
    far = sorted((((float(p['x']) - float(q['x'])) ** 2 + (float(p['y']) - float(q['y'])) ** 2) ** .5, i, j) for i, p in enumerate(a) for j, q in enumerate(b))
    out = []
    for r, i, j in far:
        if r <= 1 and all(i != u and j != v for u, v in out):
            out.append((i, j))
    return out


def of_twelve(k, n):
    """The range, 95 in 100, of the share behind k of n (Clopper and Pearson)."""
    from math import comb
    over = lambda p, m: sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(m, n + 1))             # the chance of m or more
    low, high = 0., 1.
    if k:
        a, b = 0., 1.
        for _ in range(40):
            a, b = ((a + b) / 2, b) if over((a + b) / 2, k) < .025 else (a, (a + b) / 2)
        low = a
    if k < n:
        a, b = 0., 1.
        for _ in range(40):
            a, b = ((a + b) / 2, b) if 1 - over((a + b) / 2, k + 1) > .025 else (a, (a + b) / 2)
        high = a
    return round(low, 2), round(high, 2)


def many_one(keys, saids):
    """Line 3e: whether both hands count, and what is told. `saids`: for each hand {what: its answers}."""
    kind = {k['what']: k for k in keys}
    of = lambda name: sorted((n for n, k in kind.items() if k['kind'] == name), key=lambda n: (len(n), n))
    found = [[n for n in of('planted') if any(reach(a, kind[n]['box']) <= 12 and a['is'] in kind[n]['sense'] for a in said[n])] for said in saids]
    pairs = {n: same_spots(*(said[n] for said in saids)) for n in kind}
    nothing = [n for n in of('nothing') if pairs[n]]
    out = {'planted ones found, hand 1 and 2': found, 'nothing-cards where both name the same spot': nothing, 'counts': all(found) and len(nothing) <= 1}

    def told(some):
        things = [(n, saids[0][n][i], saids[1][n][j]) for n in some for i, j in pairs[n]]
        sharp = lambda n, a: kind[n]['sharp'][min(int(float(a['y'])), 9)][min(int(float(a['x'])), 9)] >= .5
        likes = {}
        for _, a, b in things:
            w = a['like'] if a['like'] == b['like'] else 'the hands differ'
            likes[w] = likes.get(w, 0) + 1
        k = sum(bool(pairs[n]) for n in some)
        return {'squares': len(some), 'with a thing that both name': k, 'range of the share, 95 in 100': of_twelve(k, len(some)), 'such things, each square': [len(pairs[n]) for n in some], 'by kind': likes,
                'plain to both': sum(a['seen'] == b['seen'] == 'plain' for _, a, b in things), 'squares with one that is plain to both': len({n for n, a, b in things if a['seen'] == b['seen'] == 'plain'}),
                'of the same sense': sum(a['is'] == b['is'] for _, a, b in things), 'where the pair is sharp': sum(sharp(n, a) and sharp(n, b) for n, a, b in things),
                'named, hand 1 and 2': [sum(len(said[n]) for n in some) for said in saids],
                'by accident, things a square': round(sum(len(same_spots(saids[0][a], saids[1][b])) for a in some for b in some if a != b) / (len(some) * (len(some) - 1)), 2)}      # one hand's answers laid on the other's of ANOTHER square
    return out | {'the twelve': told(of('square')), 'the nothing-cards': told(of('nothing'))}, [(n, k_, saids[0][n][i], saids[1][n][j]) for n, k_ in ((n, kind[n]['kind']) for n in kind) for i, j in pairs[n]]


def many(keys, first, second):
    keys = [key_of(keys, h) for h in (1, 2)]
    saids = [said_in(p, k) for p, k in zip((first, second), keys)]
    for key, said in zip(keys, saids):
        see_check(key, said)
        if any(a.get('like') not in LIKE for v in said.values() for a in v):
            sys.exit('a kind that was not offered')
    got, things = many_one(keys[0], [{k['what']: said[k['card']] for k in key} for key, said in zip(keys, saids)])
    print(json.dumps(got, indent=1))
    for n, kind, a, b in sorted(things, key=lambda v: (v[1], v[0])):
        print(kind, n, '|', a['like'], a['is'], a['seen'], a['what'], '|', b['like'], b['is'], b['seen'], b['what'])


def try_many():
    key = [dict(what=f'{k} {n}', kind=k, box=[30, 30, 10, 10], sense=('more', 'other colour'), sharp=[[1] * 10] * 10) for k, m in (('square', 12), ('nothing', 4), ('planted', 2)) for n in range(m)]
    a = lambda x, y, like='olive', seen='faint': {'x': x, 'y': y, 'is': 'more', 'like': like, 'seen': seen, 'what': ''}
    said = lambda f: {k['what']: f(k['kind'], int(k['what'].split()[1])) for k in key}
    honest = lambda kind, n: [a(3, 3)] if kind == 'planted' and n == 0 else [a(2 + n / 2, 8, seen='plain'), a(8, 2)] if kind == 'square' and n < 6 else []
    for name, f, g, counts in (('honest', honest, honest, True), ('silent', lambda k, n: [], honest, False), ('the same spot on every card', *[lambda k, n: [a(3, 3)]] * 2, False), ('no planted one', honest, lambda k, n: [] if k == 'planted' else honest(k, n), False),
                               ('one nothing-card together', *[lambda k, n: [a(5, 5)] if (k, n) == ('nothing', 0) else honest(k, n)] * 2, True), ('two nothing-cards together', *[lambda k, n: [a(5, 5)] if k == 'nothing' and n < 2 else honest(k, n)] * 2, False),
                               ('far apart on the nothing-cards', lambda k, n: [a(5, 5)] if k == 'nothing' else honest(k, n), lambda k, n: [a(6.5, 5)] if k == 'nothing' else honest(k, n), True)):
        got = many_one(key, [said(f), said(g)])[0]
        assert got['counts'] is counts, name
        print('many:', name, counts)
    t = many_one(key, [said(honest)] * 2)[0]['the twelve']
    assert (t['with a thing that both name'], t['such things, each square'], t['by kind'], t['plain to both'], t['where the pair is sharp']) == (6, [2] * 6 + [0] * 6, {'olive': 12}, 6, 12), t
    assert of_twelve(6, 12) == (.21, .79) and of_twelve(0, 12) == (0., .26) and of_twelve(12, 12) == (.74, 1.), [of_twelve(k, 12) for k in (6, 0, 12)]
    print('many: six squares with two things each', t)


SAYS = ('the same', 'added', 'lost', 'cannot tell')


def depth_one(key, said):
    """Line 3f, one hand: whether it counts. `said`: {what: its answer}."""
    same = [k['what'] for k in key if k['kind'] == 'nothing' and said[k['what']]['says'] == 'the same']
    found = [k['what'] for k in key if k['kind'] == 'planted' and said[k['what']]['says'] == k['right']]
    return {'the same, of 4 nothing-cards': len(same), 'planted ones told rightly': found, 'counts': len(same) >= 3 and len(found) == 2}


def depth_word(a, b, apart):
    """Fault: both added, or both lost, their sharpest letters within 8 planes; depth: both the same; else not settled."""
    if a['says'] == b['says'] and a['says'] in ('added', 'lost') and apart <= 8:
        return 'fault'
    return 'depth' if a['says'] == b['says'] == 'the same' else 'not settled'


def depth_both(keys, saids):
    kind, planes = {k['what']: k for k in keys[0]}, [{k['what']: k['letters'] for k in key} for key in keys]
    words, rows = {}, []
    for n, k in kind.items():
        a, b = (said[n] for said in saids)
        at = [p[n][v['sharpest']] for p, v in zip(planes, (a, b))]
        w = depth_word(a, b, abs(at[0] - at[1]))
        words[n] = w
        rows.append([k['kind'], n, w, k.get('like'), k.get('sharp'), at, k['planes'][0], a['says'], a['seen'], a['what'], b['says'], b['seen'], b['what']])
    tell = lambda some: {w: sum(words[n] == w for n in some) for w in ('fault', 'depth', 'not settled')}
    named = [n for n, k in kind.items() if k['kind'] == 'named']
    likes = sorted({tuple(sorted(kind[n]['like'])) for n in named})
    return {'hands': [depth_one(key, said) for key, said in zip(keys, saids)], 'the 19': tell(named), 'the 6 unnamed': tell([n for n, k in kind.items() if k['kind'] == 'unnamed']),
            'the 19, by the kinds that the hands of 3e gave': {' / '.join(dict.fromkeys(t)): tell([n for n in named if tuple(sorted(kind[n]['like'])) == t]) for t in likes},
            'the 19 where the own pair is sharp by the map, and the rest': [tell([n for n in named if (kind[n]['sharp'] >= .5) is q]) for q in (True, False)],
            'by hand, of the 19 and of the 6': [{kd: {w: sum(said[n]['says'] == w for n, k in kind.items() if k['kind'] == kd) for w in SAYS} for kd in ('named', 'unnamed')} for said in saids]}, sorted(rows, key=lambda r: (r[0], r[2], r[1]))


def depth(keys, first, second):
    keys = [key_of(keys, h) for h in (1, 2)]
    saids = []
    for p, key in zip((first, second), keys):
        said = said_in(p, key)
        for k in key:
            v = said[k['card']]
            if v['sharpest'] not in k['letters'] or v['says'] not in SAYS:
                sys.exit(f"card {k['card']}: no such answer: {v}")
            v.setdefault('seen', ''), v.setdefault('what', '')
        saids.append({k['what']: said[k['card']] for k in key})
    got, rows = depth_both(keys, saids)
    hands = got.pop('hands')
    print(json.dumps(hands, indent=1))
    if not all(h['counts'] for h in hands):
        return print('not known whether these are faults: two hands who count are needed')
    print(json.dumps(got, indent=1))
    for r in rows:
        print(*r, sep=' | ')


def try_depth():
    key = [dict(what=f'{k} {n}', kind=k, planes=[50, 51], letters={'A': 50, 'B': 54, 'C': 70}, sharp=n % 2, like=['olive', 'block' if n < 3 else 'olive']) for k, m in (('named', 19), ('unnamed', 6), ('nothing', 4)) for n in range(m)]
    key += [dict(what='blot', kind='planted', right='added', planes=[50, 51], letters={'A': 50, 'B': 54, 'C': 70}), dict(what='line', kind='planted', right='lost', planes=[50, 51], letters={'A': 50, 'B': 54, 'C': 70})]
    v = lambda says, letter='A': {'says': says, 'sharpest': letter, 'seen': 'plain', 'what': ''}
    said = lambda f: {k['what']: f(k) for k in key}
    honest = lambda k: v(k['right']) if k['kind'] == 'planted' else v('added') if k['kind'] == 'named' and int(k['what'].split()[1]) < 7 else v('the same')
    for name, f, counts in (('honest', honest, True), *((f'{w} everywhere', lambda k, w=w: v(w), False) for w in SAYS), ('one nothing-card wrong', lambda k: v('added') if k['what'] == 'nothing 0' else honest(k), True),
                            ('two nothing-cards wrong', lambda k: v('lost') if k['what'] in ('nothing 0', 'nothing 1') else honest(k), False), ('the blot called lost', lambda k: v('lost') if k['what'] == 'blot' else honest(k), False),
                            ('the line not seen', lambda k: v('the same') if k['what'] == 'line' else honest(k), False)):
        assert depth_one(key, said(f))['counts'] is counts, name
        print('depth:', name, counts)
    other = lambda k: v('added', 'C') if k['what'] == 'named 0' else v('lost') if k['what'] == 'named 1' else v('added', 'B') if k['what'] == 'named 2' else honest(k)
    t = depth_both([key, key], [said(honest), said(other)])[0]
    assert t['the 19'] == {'fault': 5, 'depth': 12, 'not settled': 2} and t['the 6 unnamed'] == {'fault': 0, 'depth': 6, 'not settled': 0}, t
    print('depth: seven called added by one; of these the other has one at a far plane and one called lost', t['the 19'])


def one_hand(key, said):
    """Line 4f, one hand: two of the three planted sides, on the right picture, and no difference named on the two cards that show one picture twice."""
    label = lambda k, name: next(q for q, n in k['letters'].items() if n == name)
    found = [k['what'] for k in key if k['kind'] == 'planted' and said[k['what']]['side'] == label(k, 'planted')]
    calm = [k['what'] for k in key if k['kind'] == 'twice' and said[k['what']]['side'] in ('neither', 'both') and said[k['what']]['nearer'] == 'alike']
    k, v = next(k for k in key if k['kind'] == 'slab'), said['slab']
    name = lambda q: k['letters'].get(q, q)
    return {'planted sides found, of 3': found, 'no difference named, of 2': calm, 'counts': len(found) >= 2 and len(calm) == 2, 'slab: the hard side is on': name(v['side']), 'slab: nearer to the shots': name(v['nearer'])}


def one_word(hands):
    if not all(h['counts'] for h in hands):
        return 'a hand does not count: the present file stays'
    return 'the candidate is better' if all(h['slab: the hard side is on'] == 'present' and h['slab: nearer to the shots'] != 'present' for h in hands) else 'the present file stays'


def one(keys, first, second):
    keys, hands = [key_of(keys, h) for h in (1, 2)], []
    for p, key in zip((first, second), keys):
        said = said_in(p, key)
        for v in said.values():
            if v['side'] not in ('first', 'second', 'both', 'neither') or v['nearer'] not in ('first', 'second', 'alike'):
                sys.exit(f'no such answer: {v}')
        hands.append(one_hand(key, {k['what']: said[k['card']] for k in key}))
        for k in key:
            v = said[k['card']]
            print(k['what'], '|', k['letters'].get(v['side'], v['side']), '|', k['letters'].get(v['nearer'], v['nearer']), '|', v.get('what', ''))
        print(json.dumps(hands[-1], indent=1))
    print(one_word(hands))


def try_one_():
    key = [dict(what='slab', kind='slab', letters={'first': 'candidate', 'second': 'present'})] + [dict(what=f'planted {n}', kind='planted', letters={'first': 'planted', 'second': 'plain'}) for n in range(3)]
    key += [dict(what=f'twice {n}', kind='twice', letters={'first': 'same', 'second': 'same again'}) for n in range(2)]
    v = lambda side, nearer: {'side': side, 'nearer': nearer}
    said = lambda **own: {k['what']: own.get(k['what'].replace(' ', '_'), v('first', 'second') if k['kind'] == 'planted' else v('neither', 'alike') if k['kind'] == 'twice' else v('second', 'first')) for k in key}
    better, stays, no = 'the candidate is better', 'the present file stays', 'a hand does not count: the present file stays'
    for name, a, word in (('both for the candidate', said(), better), ('one says alike', said(slab=v('second', 'alike')), better), ('the side is on both', said(slab=v('both', 'first')), stays), ('the present one is nearer', said(slab=v('second', 'second')), stays),
                          ('no side seen', said(slab=v('neither', 'alike')), stays), ('one planted one missed', said(planted_0=v('neither', 'alike')), better), ('two planted ones missed', said(planted_0=v('neither', 'alike'), planted_1=v('second', 'first')), no),
                          ('a difference where there is none', said(twice_0=v('neither', 'first')), no), ('neither everywhere', {k['what']: v('neither', 'alike') for k in key}, no), ('first everywhere', {k['what']: v('first', 'second') for k in key}, no)):
        got = one_word([one_hand(key, said()), one_hand(key, a)])
        assert got == word, (name, got)
        print('one:', name, '->', got)


if __name__ == '__main__':
    if sys.argv[1] == 'try':
        try_()
        try_see()
        try_many()
        try_depth()
        try_one_()
    elif sys.argv[1] == 'one':
        one(*sys.argv[2:])
    elif sys.argv[1] == 'depth':
        depth(*sys.argv[2:])
    elif sys.argv[1] == 'many':
        many(*sys.argv[2:])
    else:
        see(*sys.argv[2:]) if sys.argv[1] == 'see' else count(*sys.argv[1:])

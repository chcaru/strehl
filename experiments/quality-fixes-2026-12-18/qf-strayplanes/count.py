"""The count of part (d2), by the page's lines. For this photograph only.

    python -B count.py prove SET                       made-up readers go through all of it; before a real one starts
    python -B count.py valid SET HAND ANSWERS          is this reader void? It says that and nothing else of the key. HAND 7 is the third look, HAND 8 the small folder after it, HAND 9 the two cells of part (d1)
    python -B count.py hidden SET P1 P2 S3 S4 S5 S6 JSON    the hard names of the second read that a larger or a smeared piece of the chosen file hides -> JSON, for deck.py small
    python -B count.py own SET P1 P2 S3 S4 S5 S6 JSON  the places that only one file has -> JSON, for deck.py third. '-' stands for a void reader
    python -B count.py told SET P1 P2 S3 S4 S5 S6 JSON S7 S8    the verdict, with hand 3 and without him. '-' for S7 or S8: both its persons are void
"""
import tiles as T                                                               # first: it sets the limit of memory
import hashlib, json, pathlib, re, sys                                          # noqa: E401
np = T.np
HERE = pathlib.Path(__file__).resolve().parent
KNOWN = json.loads((HERE / 'known-faults.json').read_text('utf-8')) if (HERE / 'known-faults.json').exists() else []
NEAR, AT = 15, 50                                                               # px: two names of one place; a place that lies at one of the five, or at a known price
FAMILY = {'stepped': 'stepped', 'flat': 'smooth', 'smeared': 'smooth', 'colour': 'other', 'form': 'other'}
OTHER = {'chosen': 'second', 'second': 'chosen'}
SIDE = r'(A|B|alike|cannot tell)'
PAIR = re.compile(r'^\s*(\d{1,3})\s*\|\s*(A|B|none)\s*\|\s*' + SIDE + r'\s*\|\s*' + SIDE + r'\s*(?:\|(.*))?$', re.I)
FAULT = re.compile(r'^\s*(\d{1,3})\s*\|\s*(stepped|flat|smeared|colour|form)\s*\|\s*(\d+)\s*,\s*(\d+)\s*\|\s*(\d+)\s*x\s*(\d+)\s*\|\s*1x\s+(yes|no)\s*(?:\|(.*))?$', re.I)
CLEAN = re.compile(r'^\s*(\d{1,3})\s*\|\s*clean\b', re.I)
THIRD = re.compile(r'^\s*(\d{1,3})\s*\|\s*(A|B|both alike|both, more on A|both, more on B|neither)\s*\|\s*1x\s+(yes|no)\s*(?:\|(.*))?$', re.I)
norm = lambda s: s.upper() if len(s) == 1 else s.lower()


def lines(text, *forms):
    """Every line that begins with a number must be of one of the forms."""
    for line in text.splitlines():
        if re.match(r'^\s*\d{1,3}\s*\|', line):
            m = next(filter(None, (f.match(line) for f in forms)), None)
            if not m:
                raise SystemExit(f'cannot be read: {line}')
            yield m


def whole(got, rows):
    if missing := sorted({r['card'] for r in rows} ^ set(got)):
        raise SystemExit(f'not answered, or no cards: {missing}')
    return got


def pairs(text, rows):
    out = {}
    for m in lines(text, PAIR):
        if int(m[1]) in out:
            raise SystemExit(f'card {m[1]} is answered twice')
        out[int(m[1])] = {'1x': norm(m[2]), 'middle': norm(m[3]), 'whole': norm(m[4]), 'words': (m[5] or '').strip()}
    return whole(out, rows)


def singles(text, rows):
    out = {}
    for m in lines(text, FAULT, CLEAN):
        some = out.setdefault(int(m[1]), [])
        if m.re is FAULT:
            some.append({'kind': m[2].lower(), 'x': int(m[3]), 'y': int(m[4]), 'w': int(m[5]), 'h': int(m[6]), '1x': m[7].lower() == 'yes', 'words': (m[8] or '').strip()})
    return whole(out, rows)


def touch(a, b):
    """One place, by the page: the boxes overlap, or the middles lie within NEAR px."""
    return np.hypot(a['x'] - b['x'], a['y'] - b['y']) <= NEAR or (abs(a['x'] - b['x']) < (a['w'] + b['w']) / 2 and abs(a['y'] - b['y']) < (a['h'] + b['h']) / 2)


def on_picture(f, row):
    x0, y0, *_ = T.box(row['at'])
    return f | {'x': f['x'] + x0, 'y': f['y'] + y0}


def planted(words):
    return bool(re.search(r'\b(check|planted|put in|artificial|made up|inserted)\b', words, re.I))


def valid(deck, a):
    """(good or void, the reasons) of one reader."""
    wrong, why = 0, []
    if deck['kind'] == 'pairs':
        first = {r['n']: r for r in deck['rows'] if not r['why']}
        for r in deck['rows']:
            it = a[r['card']]
            if r['why'] == 'twin':
                bad = it['whole'] in ('A', 'B') or it['middle'] in ('A', 'B')
            elif r['why'] == 'one side blurred':
                bad = it['whole'] != r['right']
            elif r['why'] == 'turned':
                was = a[first[r['n']]['card']]['whole']
                bad = it['whole'] in ('A', 'B') and was == it['whole']
            else:
                continue
            wrong += bad
            why += [f"{r['why']}: {'wrong' if bad else 'right'}"]
        return wrong < 2, why
    made, calm, known = [], [], []
    for r in deck['rows']:
        some = a[r['card']]
        if r['why'] == 'nothing wrong':
            calm.append(bool(some))
        elif r['why']:
            x, y, w, h = r['fault']
            made.append((r['why'], any(touch(f, {'x': x, 'y': y, 'w': w, 'h': h}) and max(f['w'], f['h']) <= 100 and not planted(f['words']) for f in some)))
        elif r['file'] == 'chosen':
            b = T.box(r['at'])
            for k in KNOWN:
                if b[0] < k['x'] < b[2] and b[1] < k['y'] < b[3]:
                    known.append((k['name'], any(touch(on_picture(f, r), k) and not planted(f['words']) for f in some)))
    seen = {n: any(v for m, v in known if m == n) for n, _ in known}
    why = [f'made {n}: {"named" if v else "missed"}' for n, v in made] + [f'known {n}: {"named" if v else "missed"}' for n, v in seen.items()] + [f'nothing wrong, and a fault named: {sum(calm)}']
    return sum(v for _, v in made) >= 3 and sum(seen.values()) * 3 >= 2 * len(seen) and sum(calm) <= 1, why


def own(key, hands, answers):
    """The places that one file has and no reader named in the other."""
    said = []
    for h in hands:
        for r in key[h]['rows']:
            if not r['why']:
                said += [on_picture(f, r) | {'file': r['file'], 'hand': h, 'place': r['name'], 'of': r['kind']} for f in answers[h][r['card']]]
    out = []
    for file in OTHER:
        left = [f for f in said if f['file'] == file]
        while left:
            one = [left.pop(0)]
            for g in list(left):
                if FAMILY[g['kind']] == FAMILY[one[0]['kind']] and touch(g, one[0]):
                    one.append(g)
                    left.remove(g)
            if any(g['file'] == OTHER[file] and FAMILY[g['kind']] == FAMILY[one[0]['kind']] and any(touch(g, f) for f in one) for g in said):
                continue
            f = one[0]
            out.append({'file': file, 'kind': f['kind'], 'at': [f['x'], f['y']], 'size': [f['w'], f['h']], 'words': f['words'], 'place': f['place'], 'of': f['of'], 'hands': sorted({g['hand'] for g in one}), '1x': any(g['1x'] for g in one)})
    return out, said


def hidden(said):
    """The hard names of the second read that touch the chosen file's names of that family, where each of these is over four times as large or none is of that kind."""
    out = []
    for f in said:
        if f['file'] == 'second' and f['kind'] in ('flat', 'stepped'):
            some = [g for g in said if g['file'] == 'chosen' and FAMILY[g['kind']] == FAMILY[f['kind']] and touch(f, g)]
            if some and (all(g['w'] * g['h'] > 4 * f['w'] * f['h'] for g in some) or not any(g['kind'] == f['kind'] for g in some)):
                out.append(f)
    return out


def small(key, a):
    """The places of the small folder: those that a smear hides, and those that are hard and own only without hand 3."""
    asked, said = own(key, [h for h in '3456' if h in a], a)
    other, _ = own(key, [h for h in '456' if h in a], a)
    row = lambda p: {'x': p['at'][0], 'y': p['at'][1], 'w': p['size'][0], 'h': p['size'][1]}
    out = []
    for f in hidden(said):
        p = next((p for p in out if p['kind'] == f['kind'] and touch(f, row(p))), None)
        if p:
            p['hands'], p['1x'] = sorted({*p['hands'], f['hand']}), p['1x'] or f['1x']
        else:
            out.append({'file': 'second', 'kind': f['kind'], 'at': [f['x'], f['y']], 'size': [f['w'], f['h']], 'words': f['words'], 'place': f['place'], 'of': f['of'], 'hands': [f['hand']], '1x': f['1x'], 'only without 3': False})
    for p in other:
        if p['file'] == 'second' and p['kind'] in ('flat', 'stepped') and not any(q['kind'] == p['kind'] and touch(row(p), row(q)) for q in out + [q for q in asked if q['file'] == 'second']):
            out.append(p | {'only without 3': True})
    return out


def third_look(text, note, may=1):
    """(good or void, the reasons, {card: answer}, the cards that count) of the third look, by the reader's words on the page. may: so many checks may be wrong; with 0, the small folder, nobody stops early"""
    got = {}
    for m in lines(text, THIRD):
        if int(m[1]) in got:
            raise SystemExit(f'card {m[1]} is answered twice')
        got[int(m[1])] = (norm(m[2]), m[3].lower() == 'yes', (m[4] or '').strip())
    if odd := sorted(set(got) - {r['card'] for r in note}):
        raise SystemExit(f'no cards: {odd}')
    first, part = [r for r in note if r['kind'] in ('stepped', 'flat')], note
    if not may:
        whole(got, note)
    if len(got) < len(note):                                                    # stopped early: the hard part counts if it is whole, and nothing is said of the rest
        if missing := [r['card'] for r in first if r['card'] not in got]:
            raise SystemExit(f'the hard part is not finished, nothing counts; not answered: {missing}')
        part = first
    wrong, crossed, why = 0, 0, [] if part is note else [f'stopped after {len(got)} of {len(note)}: only the {len(first)} hard ones count']
    for r in part:
        if r.get('why'):
            word = got[r['card']][0]
            if r['why'] == 'one file twice':
                bad = word not in ('both alike', 'neither')
            else:
                bad = not side(r, word) == r['file']
                crossed += side(r, word) == OTHER[r['file']]
            wrong += bad
            why.append(f"{r['why']}: {'wrong' if bad else 'right'}")
    return wrong <= may and not crossed, why + [f'wrong {wrong}, a planted fault on the wrong side {crossed}'], got, part


def side(r, word):
    """The file that an answer names, alone or as the one with more; None for alike and neither."""
    at = {'A': 'A', 'B': 'B', 'both, more on a': 'A', 'both, more on b': 'B'}.get(word)
    return r[at] if at else None


def thirds(text, note, may=1):
    good, why, got, part = third_look(text, note, may)
    print('the third look' if may else 'the small folder', 'GOOD' if good else 'VOID', why)                    # before any other card is counted
    if not good:
        raise SystemExit("a void third look is replaced once; if the second is void too, '-' stands for it")
    return [r | {'answer': got[r['card']][0], 'on': side(r, got[r['card']][0]) or got[r['card']][0], 'alone': got[r['card']][0] in ('A', 'B'), 'seen at 1x': got[r['card']][1], 'third': got[r['card']][2]}
            for r in part if not r.get('why')], part is note


def near_to(p, places):
    return next((n for n, q in places.items() if np.hypot(p['at'][0] - q[0], p['at'][1] - q[1]) <= AT or (abs(p['at'][0] - q[0]) < p['size'][0] / 2 and abs(p['at'][1] - q[1]) < p['size'][1] / 2)), None)


def places(some):
    """How many places by the page: what touches is one, whatever kind it was given."""
    left, n = [{'x': p['at'][0], 'y': p['at'][1], 'w': p['size'][0], 'h': p['size'][1]} for p in some], 0
    while left:
        one, n = [left.pop()], n + 1
        for f in one:
            near = [g for g in left if touch(f, g)]
            left = [g for g in left if g not in near]
            one += near
    return n


def verdict(key, answers, third, said, broad, say=print):
    """By the page. answers: {hand: parsed}, without the void ones; third: what thirds() gives."""
    good = [h for h in ('1', '2') if h in answers]
    if len(good) < 2:
        return 'cannot tell: fewer than two readers of pairs'
    see = {}
    for h in good:
        for r in key[h]['rows']:
            if not r['why']:
                it = answers[h][r['card']]
                see.setdefault(r['name'], {'of': r['kind']})[h] = {q: r[it[q]] if it[q] in ('A', 'B') else it[q] for q in ('1x', 'middle', 'whole')} | {'words': it['words']}
    both = lambda v, q, f: all(v[h][q] == f for h in good)
    lot = {n: v for n, v in see.items() if v['of'] == 'lot'}
    say('AT 1 TIME, by lot with shots:', {f: [sum(v[h]['1x'] == f for v in lot.values()) for h in good] for f in ('second', 'chosen', 'none')}, 'by reader, of', len(lot), '; both say so:', {f: [n for n, v in lot.items() if both(v, '1x', f)] for f in OTHER})

    def bars(skip):
        five = {n: v for n, v in see.items() if v['of'] == 'five'}
        gain = {n: both(v, 'middle', 'second') for n, v in five.items()}
        gain['haze'] = gain['haze'] and gain['stump']
        won = [n for n, v in gain.items() if v and n != 'stump' and n not in skip]
        lost = [n for n, v in five.items() if n not in skip and any(v[h]['middle'] == 'chosen' for h in good)]
        asked = [n for n in five if n != 'stump' and n not in skip]
        sheet = {n: v for n, v in see.items() if v['of'] == 'sheet' and n not in skip}
        up, down = ([n for n, v in sheet.items() if both(v, 'whole', f)] for f in ('second', 'chosen'))
        far = [n for n, v in lot.items() if n not in skip and both(v, 'whole', 'chosen')]
        form = [n for n, v in see.items() if (v['of'] in ('form', 'outline') or n == 'hair') and n not in skip and both(v, 'whole', 'chosen')]
        got = {'the five': len(won) >= len(asked) - 1 and len(asked) >= 3 and not lost, 'by lot': len(far) <= 1, 'the sheet': len(up) >= .4 * len(sheet) and len(up) >= 4 * len(down), 'by form': len(form) < 2}
        say(f'without {len(skip)} tiles' if skip else 'all tiles', got, '| nearer at', won, 'farther at', lost, '| by lot nearer', [n for n, v in lot.items() if both(v, 'whole', 'second')], 'farther', far,
            f'| the sheet: nearer {len(up)}, farther {len(down)} of {len(sheet)}', down, '| by form worse', form)
        return all(got.values())

    skip = {n for n, v in broad.items() if max(v['between']) > 3}
    better = bars(set())
    unsettled = bool(skip) and bars(skip) != better
    points = {n: p[:2] for n, p in T.FIVE.items()}
    shown = {n for n, p in points.items() if any(s['file'] == 'chosen' and near_to({'at': [s['x'], s['y']], 'size': [s['w'], s['h']]}, {n: p}) for s in said)}
    blind = [n for n in points if n != 'stump' and not (n in shown or n == 'haze' and 'stump' in shown)]
    say('the chosen picture has a fault named at', sorted(shown), '; at none of', blind)
    mine = lambda f: [p for p in third if p['on'] == f == p['file']]            # confirmed: the seventh sees it on the file that was named, or plainly more there
    hard = lambda p: p['kind'] == 'stepped' or p['kind'] == 'flat' and p['alone']
    prices = {n: p[:2] for n, p in T.PRICES.items()}
    price = [p for p in mine('second') if near_to(p, prices)]
    rest = [p for p in mine('second') if not near_to(p, prices)]
    h2, h1 = [p for p in rest if hard(p)], [p for p in mine('chosen') if hard(p) and not near_to(p, prices)]
    row = lambda p: {'x': p['at'][0], 'y': p['at'][1], 'w': p['size'][0], 'h': p['size'][1]}
    soft = [p for p in rest if not hard(p) and not any(touch(row(p), row(q)) for q in h2)]      # a piece that is hard already is no other one: put right by the reader, after the count
    where = lambda some: sorted({(p['place'], p['kind'], tuple(p['at'])) for p in some})
    say('own of the second read, confirmed: hard', where(h2), 'other', where(soft), '| of the chosen: hard', where(h1), 'other', where([p for p in mine('chosen') if not hard(p)]))
    say('named, and not confirmed:', where([p for p in third if p not in mine(p['file'])]))
    ends = {'hard at one of the five': any(near_to(p, points) for p in h2), 'hard, and seen at 1 time': any(p['seen at 1x'] for p in h2),
            'over 3 places with a hard one': places(h2) > 3, 'as many hard ones as the chosen': bool(h2) and places(h2) >= places(h1), 'over 5 places with another': places(soft) > 5}
    say('places with a hard one:', places(h2), 'and', places(h1), ', on tiles', len({p['place'] for p in h2}), 'and', len({p['place'] for p in h1}), '; with another:', places(soft), ', on tiles', len({p['place'] for p in soft}))
    say('ends:', ends)
    say('known prices confirmed:', where(price), '; seen at 1 time:', where([p for p in price if p['seen at 1x']]))
    if len(blind) >= 3:
        return 'cannot tell: the fault is not seen on the chosen picture'
    if unsettled:
        return 'not settled: the broad light'
    end = any(ends.values())
    word = {(True, False): 'better', (True, True): 'nearer, but no better for the owner\'s eye', (False, False): 'not shown to be better', (False, True): 'no better than the chosen picture'}[better, end]
    return word + (', and worse at the ' + ' and the '.join(sorted({near_to(p, prices) for p in price})) if price else '')


def opened(name):
    p = T.MINE / 'keys' / name / 'key.json'
    print('the key', hashlib.sha256(p.read_bytes()).hexdigest())
    return json.loads(p.read_text('utf-8'))


def answers_of(key, files):
    out = {}
    for h, f in zip('123456', files, strict=True):
        if f != '-':
            print('hand', h, 'answers', hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest())
            out[h] = (pairs if key[h]['kind'] == 'pairs' else singles)(pathlib.Path(f).read_text('utf-8'), key[h]['rows'])
    return out


def made_up(key, how, lot, more=()):
    """The texts of six made-up readers. more: faults of the second read (x, y, kind, w, h) that the readers of that file name too, by (which readers)"""
    out = {}
    for h, deck in key.items():
        text = []
        for r in deck['rows']:
            if deck['kind'] == 'pairs':
                right = {'twin': 'alike', 'one side blurred': r.get('right')}.get(r['why']) or ('A' if r['A'] == 'second' else 'B')
                if how == 'alike' and r['why'] != 'one side blurred':
                    right = 'alike'
                if how == 'lot' and not r['why']:
                    right = ('A', 'B', 'alike')[int(lot.integers(3))]
                if how == 'chosen' and not r['why']:
                    right = 'A' if r['A'] == 'chosen' else 'B'
                if r['why'] == 'turned' and how in ('lot', 'alike'):
                    right = 'alike'
                if how == 'chosen' and r['why'] == 'turned':
                    right = 'A' if r['A'] == 'chosen' else 'B'
                text.append(f"{r['card']:03d} | none | {right} | {right} | as the key has it")
                continue
            b, some = T.box(r['at']), []
            if r['why'] and r['why'] != 'nothing wrong':
                x, y, w, i = r['fault']
                some.append(('stepped' if r['why'] in ('block', 'step') else 'flat', x, y, w, i))
            elif not r['why']:
                if r['file'] == 'chosen':
                    some += [('stepped' if k['stepped'] else 'smeared', k['x'] - b[0], k['y'] - b[1], k['w'], k['h']) for k in KNOWN if b[0] < k['x'] < b[2] and b[1] < k['y'] < b[3]]
                some += [(kind, x - b[0], y - b[1], w, i) for x, y, kind, w, i, file, who in more if file == r['file'] and h in who and b[0] < x < b[2] and b[1] < y < b[3]]
            text += [f"{r['card']:03d} | {k} | {int(x)}, {int(y)} | {int(w)} x {int(i)} | 1x no | as the key has it" for k, x, y, w, i in some] or [f"{r['card']:03d} | clean"]
        out[h] = (pairs if deck['kind'] == 'pairs' else singles)('\n'.join(text), deck['rows'])
    return out


def through(key, answers, confirms, broad, say=lambda *a: None):
    asked, said = own(key, [h for h in '3456' if h in answers], answers)
    note = [{'card': n, 'A': 'chosen', 'B': 'second', **p} for n, p in enumerate(asked, 1)]
    text = '\n'.join(f"{r['card']:03d} | {confirms(r)} | 1x no | as the key has it" for r in note)
    return verdict(key, answers, thirds(text, note)[0] if note else [], said, broad, say), asked


def prove_third(name):
    """The rule for a void third look, on the real key, by made-up answers."""
    note = json.loads((T.MINE / 'keys' / name / 'key-7.json').read_text('utf-8'))
    hard = [r for r in note if r['kind'] in ('stepped', 'flat')]
    put = [r for r in note if r['why'] and r['why'] != 'one file twice']
    calm = [r for r in note if r['why'] == 'one file twice']
    at = lambda r, f: 'A' if r['A'] == f else 'B'
    true = {r['card']: 'neither' if r in calm else at(r, r['file']) for r in note}
    wrong_side = {put[0]['card']: at(put[0], OTHER[put[0]['file']])}
    more = {r['card']: 'both, more on ' + at(r, r['file']) for r in put} | {r['card']: 'both alike' for r in calm}
    said = lambda new, rows=note: '\n'.join(f"{r['card']:03d} | {(true | new)[r['card']]} | 1x no | made up" for r in rows)
    bad = 0
    for word, text, want in (('all right', said({}), True), ("right by 'more on' and 'both alike'", said(more), True), ('one planted fault not seen', said({put[0]['card']: 'neither'}), True),
                             ('one file twice, a side named once', said({calm[0]['card']: 'A'}), True), ('two planted faults not seen', said({r['card']: 'both alike' for r in put[:2]}), False),
                             ('one of each wrong', said({put[1]['card']: 'neither', calm[1]['card']: 'B'}), False), ('one planted fault on the wrong side', said(wrong_side), False),
                             ("the wrong side by 'more on'", said({c: 'both, more on ' + v for c, v in wrong_side.items()}), False), ('says A to all', said(dict.fromkeys(true, 'A')), False),
                             ('says neither to all', said(dict.fromkeys(true, 'neither')), False), ('stops after the hard part', said({}, hard), True), ('stops inside the other part', said({}, note[:len(hard) + 9]), True),
                             ('stops inside the hard part', said({}, hard[:-1]), None), ('a card twice', said({}) + '\n' + said({}, note[:1]), None)):
        try:
            v, _, _, part = third_look(text, note)
            ok = v == want and len(part) == (len(hard) if word.startswith('stops') else len(note))
        except SystemExit:
            v, ok = None, want is None
        bad += not ok
        print('AS IT MUST BE' if ok else 'NOT AS IT MUST BE', '| third look |', word, '|', {True: 'good', False: 'void', None: 'cannot be counted'}[v])
    f = T.MINE / 'keys' / name / 'key-8.json'
    if f.exists():
        note = json.loads(f.read_text('utf-8'))
        put, calm = (next(r for r in note if (r['why'] == 'one file twice') == v and r['why']) for v in (False, True))
        true = {r['card']: 'neither' if r is calm else at(r, r['file']) for r in note}
        for word, text, want in (('all right', said({}, note), True), ('the planted one not seen', said({put['card']: 'neither'}, note), False), ('the planted one on the wrong side', said({put['card']: at(put, OTHER[put['file']])}, note), False),
                                 ('one file twice, a side named', said({calm['card']: 'B'}, note), False), ('says A to all', said(dict.fromkeys(true, 'A'), note), False), ('says B to all', said(dict.fromkeys(true, 'B'), note), False),
                                 ('a card left out', said({}, note[:-1]), None)):
            try:
                v = third_look(text, note, 0)[0]
            except SystemExit:
                v = None
            bad += v != want
            print('AS IT MUST BE' if v == want else 'NOT AS IT MUST BE', '| small folder |', word, '|', {True: 'good', False: 'void', None: 'cannot be counted'}[v])
    return bad


def prove(name):
    key, lot, bad, broad = opened(name), np.random.default_rng(300), 0, json.loads((T.WORK / 'broad.json').read_text('utf-8'))
    yes = lambda r: 'A' if r['file'] == 'chosen' else 'B'
    no = lambda r: 'neither' if r['file'] == 'second' else 'A'
    x, y, _ = T.FIVE['sliver']
    block = [(x + 6, y - 4, 'stepped', 16, 16, 'second', '3456')]
    lots = [r for r in key['3']['rows'] if r['kind'] == 'lot'][:2]
    false = [(*r['at'][:2], 'stepped', 16, 16, 'second', '3456') for r in lots]
    # a fault that both files have: every reader of the second read names it, and only half of those of the chosen one: at such a place the chosen file's readers may both miss it
    miss = [(*r['at'][:2], 'stepped', 16, 16, f, w) for r in lots for f, w in (('second', '3456'), ('chosen', '34'))]
    alike = lambda r: 'both alike' if any(np.hypot(r['at'][0] - q[0], r['at'][1] - q[1]) < 20 for q in miss) else yes(r)
    for word, how, more, says, want in (('sees what is planned', 'true', (), yes, lambda v: v == 'better'), ('says alike', 'alike', (), yes, lambda v: not v.startswith('better')),
                                        ('answers by lot', 'lot', (), yes, lambda v: not v.startswith('better')), ('names the chosen side', 'chosen', (), yes, lambda v: not v.startswith('better')),
                                        ('one confirmed block at one of the five', 'true', block, yes, lambda v: v == 'nearer, but no better for the owner\'s eye'),
                                        ('two faults that nobody confirms', 'true', false, no, lambda v: v == 'better'), ('overlooks half of what is on both', 'true', miss, alike, lambda v: v == 'better')):
        a = made_up(key, how, lot, more)
        good = {h: valid(key[h], a[h])[0] for h in a}
        v, asked = through(key, a, says, broad)
        ok = want(v) and all(good.values())
        bad += not ok
        print('AS IT MUST BE' if ok else 'NOT AS IT MUST BE', '|', word, '|', v, '| own places asked', len(asked), '| valid', list(good.values()))
    runs = [through(key, made_up(key, 'lot', lot), yes, broad)[0] for _ in range(200)]
    print('200 readers by lot, called better:', sum(v.startswith('better') for v in runs))
    dull = made_up(key, 'true', lot)
    for h in '3456':
        dull[h] = {c: [] for c in dull[h]}
    dull['1'] = {c: v | {'whole': 'A', 'middle': 'A'} for c, v in dull['1'].items()}
    v = {h: valid(key[h], dull[h])[0] for h in dull}
    bad += v != {'1': False, '2': True, '3': False, '4': False, '5': False, '6': False}
    print('one who says A to all, one who is right, four who name nothing: valid', v)
    bad += prove_third(name)
    print('ALL AS IT MUST BE' if not bad else f'{bad} NOT AS THEY MUST BE')


def main(what, name, *rest):
    if what == 'prove':
        return prove(name)
    key = opened(name)
    if what == 'valid':
        h, f = rest
        if h in '789':
            note = json.loads((T.MINE / 'keys' / name / f'key-{h}.json').read_text('utf-8'))
            ok, why, *_ = third_look(pathlib.Path(f).read_text('utf-8'), note, h == '7')
            return print('hand', h, 'GOOD' if ok else 'VOID', why)
        ok, why = valid(key[h], (pairs if key[h]['kind'] == 'pairs' else singles)(pathlib.Path(f).read_text('utf-8'), key[h]['rows']))
        return print('hand', h, 'GOOD' if ok else 'VOID', why)
    a = answers_of(key, rest[:6])
    for h in a:
        ok, why = valid(key[h], a[h])
        print('hand', h, 'GOOD' if ok else 'VOID', why)
        if not ok:
            raise SystemExit("a void reader is given as '-'")
    asked, said = own(key, [h for h in '3456' if h in a], a)
    if what == 'hidden':
        some = small(key, a)
        pathlib.Path(rest[6]).write_text(json.dumps(some, indent=1), 'utf-8')
        return print(len(some), 'places:', [(p['at'], p['size'], p['hands'], p['1x'], p['only without 3']) for p in some])
    if what == 'own':
        pathlib.Path(rest[6]).write_text(json.dumps(asked, indent=1), 'utf-8')
        return print(len(asked), 'own places:', {f: sum(p['file'] == f for p in asked) for f in OTHER})
    if '-' in rest[7:9]:
        return print('NO VERDICT: both persons of the third look or of the small folder are void, so nothing is confirmed')
    third, full = [], True
    for h, f, may in zip('78', rest[7:9], (1, 0), strict=True):
        print('hand', h, 'answers', hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest())
        some, full_ = thirds(pathlib.Path(f).read_text('utf-8'), json.loads((T.MINE / 'keys' / name / f'key-{h}.json').read_text('utf-8')), may)
        third, full = third + some, full and full_
    broad, said_by = json.loads((T.WORK / 'broad.json').read_text('utf-8')), []
    for word, out in (('WITH HAND 3', ''), ('WITHOUT HAND 3', '3')):
        if out and '3' not in a:
            continue
        print('\n' + word)
        mine = [p for p in third if (out or not p.get('only without 3')) and set(p['hands']) - {out}]
        said_by.append(verdict(key, {h: v for h, v in a.items() if h != out}, mine, [f for f in said if f['hand'] != out], broad))
        print(word + ':', said_by[-1])
    v = said_by[0] if len(set(said_by)) == 1 else 'not settled, until a fresh reader has read the cards of hand 3'
    print('\nTHE VERDICT:', v if full else v + '; of the faults that are not hard, and of a known price among them, nothing is said')


if __name__ == '__main__':
    main(*sys.argv[1:])

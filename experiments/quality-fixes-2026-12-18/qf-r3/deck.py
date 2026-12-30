"""The deck for questions 1, 2 and 4: one square of 100 px in five states, under five letters.

    python -B deck.py lot                 the places of all cards by lot (seeds 503, 516, 518, 514, 519): deck.json, and
                                          cards.json for right.py and agree.py
    python -B deck.py controls            line 1.1: two planes 30 off the pair, at every square that has a speck on it
    python -B deck.py author TO           the fourteen made cards for the author's look, one page each, and their table
    python -B deck.py write DECK KEYS N   the pages of hand N with a READ-ME; the key sealed into KEYS. After count.py is
                                          committed.

A speck is made to vanish and a mark is laid in in the light BEFORE the look. All else on a card is as it was."""
import json
import sys

import specks as k_
import states as t
from specks import at, couples, heights, tops
from states import cv2, np, s

LOT, STATES = t.LOCAL / 'deck.json', ['shot 1', 'shot 2', 'bare', 'restored', 'file']
N, Z, SPECK, MID = 100, 4, 14, s.OFF - t.BOX                                    # px of a square, how large it is shown, the ticks round a speck, where a picture begins in the light
PALE, OLIVE = 'a small pale light', 'an olive patch'
# The marks: the middle of the closed lane's box in the file, and its larger side
MARKS = {'place 1': ((4063, 4799), 21, 'one', (143, 144)), 'place 2': ((4108, 4590), 18, 'one', (141, 142)), 'place 3': ((2230, 2998), 28, 'two', (124, 125)),
         'line 2.1': ((4463, 4194), 24, 'one', (130, 131))}
blur = lambda v, r: cv2.GaussianBlur(np.float32(v), (0, 0), r)
root = lambda v: np.cbrt(np.maximum(v, 0))


def light(c):
    """The five states of a card before the look, the file's by all that was laid under it."""
    box = t.around(*c['at'])
    q = s.square(box)
    v = {'shot 1': s.plane(c['window'], box, c['pair'][0]), 'shot 2': s.plane(c['window'], box, c['pair'][1]), 'bare': t.bare(c['window'], box), 'restored': t.restored(box)}
    v['file'] = s.lay(s.lay(s.up[q], q, s.grid), q, s.mends)
    return box, v


def pictures(box, v, edited=()):
    """After the look, 16 bits. The file is the file itself where nothing was laid into it."""
    return {n: s.shown(box) if n == 'file' and n not in edited else t.look(a, box) for n, a in v.items()}


steps = lambda a: np.float32(a) / 257


def mark_height(a, near, half):
    """Line 2.1: the finished light less the near pair, a blur of 6 px taken off, a blur of 1 px, the most in the box grown by 3 px, in the strongest colour."""
    d = a - near
    d = np.abs(blur(d - blur(d, 6), 1)).max(-1)
    r = half + 3
    return float(d[N // 2 - r:N // 2 + r, N // 2 - r:N // 2 + r].max())


def soft(shape, r, rim, at_=None):
    i, j = np.indices(shape, np.float32)
    a, b = at_ or (shape[0] / 2 - .5, shape[1] / 2 - .5)
    return blur(np.float32(np.hypot(i - a, j - b) <= r), rim)[..., None]


def fit(stands, goal, high=1., most=64):
    """The strength at which `stands` comes to the goal; it rises with it."""
    low = 0.
    while stands(high) < goal:
        high *= 2
        if high > most:
            return None
    for _ in range(12):
        half = (low + high) / 2
        low, high = (half, high) if stands(half) < goal else (low, half)
    return high


def vanish(c, v, box):
    """The speck in the middle of the square is laid over with the median of the ring round it, from c['from'] on, so far that the share c['keeps'] of its height is left."""
    edited, h = STATES[STATES.index(c['from']):], {}
    q = N // 2 + MID
    for n in edited:
        L, goal = v[n], -c['keeps'] * min(c['shots'])
        for r in (3.5, 4.5, 5.5):                                               # as small a piece as takes the speck away
            w = soft(L.shape[:2], r, 1.2, (q, q))
            beside = np.median(np.stack([L[q + i, q + j] for i, j in k_.RING - 7]), 0)          # the ring that a height is reckoned from
            make = lambda a: L + a * w * (beside - L)
            stands = lambda a: -at(heights(steps(t.look(np.float32(make(a)), box))), N // 2, N // 2, c['colour'])
            if stands(1.) >= goal:
                break
        a = 1. if stands(1.) < goal else fit(stands, goal)
        v[n] = np.float32(make(a))
        h[n] = round(-stands(a), 1)
    return edited, h


def lay_mark(c, v, box):
    """The difference between the file and its near pair at a true mark, in the root of the light, cut with a soft rim, laid in from c['from'] on."""
    src = MARKS[c['mark']]
    own = dict(at=src[0], window=src[2], pair=src[3])
    b, L = light(own)
    p = pictures(b, L)
    near = (steps(p['shot 1']) + steps(p['shot 2'])) / 2
    want = mark_height(steps(p['file']), near, src[1] // 2)
    D = root(L['file']) - root((L['shot 1'] + L['shot 2']) / 2)
    D = blur(D, .8) - blur(D, 8)
    D = D * soft(D.shape[:2], src[1] / 2 + 1, 2)
    edited, h = STATES[STATES.index(c['from']):], {}
    first = pictures(box, v)
    near = (steps(first['shot 1']) + steps(first['shot 2'])) / 2
    make = lambda n, a: np.float32(np.maximum(root(v[n]) + a * D, 0) ** 3)
    a = fit(lambda a: mark_height(steps(t.look(make('restored', a), box)), near, src[1] // 2), want)
    if a is None:
        return None, None
    for n in edited:
        v[n] = make(n, a)
        h[n] = round(mark_height(steps(t.look(v[n], box)), near, src[1] // 2), 1)
    c['strength'], c['its source stands at'] = round(a, 2), round(want, 1)
    return edited, h


def alone(c):
    """The reader's rule, for each shot: every other light of 20 steps within 14 px, of any width and colour, and how far the ring 4 to 7 px off spreads, 10th to 90th in 100, in the speck's strongest colour. (whether it stands alone, what was measured)"""
    box, m, told = t.around(*c['at']), N // 2, []
    for k in c['pair']:
        v = steps(t.look(s.plane(c['window'], box, k), box))
        h = heights(v)
        q = int(h[m - 1:m + 2, m - 1:m + 2].max((0, 1)).argmax())
        others = [p for p in tops(h, 20, -1e9, wide=True) if 1.5 < np.hypot(p[0] - m, p[1] - m) <= 14]
        ring = np.array([blur(v, .7)[m + i, m + j, q] for i, j in k_.RING - 7])
        told.append((len(others), round(float(np.subtract(*np.percentile(ring, [90, 10]))), 1)))
    return all(n == 0 and wide <= 15 for n, wide in told), told


def built(c):
    """The pictures of a card and what it is told by."""
    box, v = light(c)
    edited, h = (vanish if c['kind'] == 'speck' else lay_mark)(c, v, box) if c.get('from') else ((), {})
    p = pictures(box, v, edited or ())
    c['same'] = bool((p['restored'] == p['file']).all())
    c['heights of what was laid'] = h
    return p


def lot():
    every = [p for n in s.windows for p in json.loads((t.LOCAL / f'specks-{n}.json').read_text('utf-8'))['specks']]
    ok = lambda p: max(p['beside, before'], p['beside, after']) >= min(p['shots']) / 2 and t.reaches(p['window'], t.around(*p['at']))
    every = [p for p in every if ok(p)]
    part = lambda p, n: p[n] / min(p['shots'])
    cards, told = [], {}
    apart = lambda a, r=120: all(np.hypot(a[0] - c['at'][0], a[1] - c['at'][1]) >= r for c in cards)

    def add(what, group, kind, asked, p, half, truth=None, **more):
        cards.append({'what': what, 'group': group, 'kind': kind, 'asked': asked, 'at': [int(q) for q in p['at']], 'window': p['window'], 'pair': list(p['pair']), 'half': half, 'truth': truth, **more})

    for what, (x, y), w, pair in (('place 4', (2211, 3076), 'two', (124, 125)), ('place 6', (4405, 4192), 'one', (130, 131))):      # the reader's two, 4 px higher than he read them off the sheets
        add(what, 'asked', 'speck', PALE, dict(at=(x, y), window=w, pair=pair), SPECK // 2)
    for what, (at_, size, w, pair) in MARKS.items():
        add(what, 'asked', 'mark', OLIVE, dict(at=at_, window=w, pair=pair), size // 2)
    add('patch', 'asked', 'patch', 'a violet patch', dict(at=t.PATCH, window='one', pair=t.PAIR[1]), 14)
    add('side', 'asked', 'side', 'a straight side', dict(at=t.CORNER, window='two', pair=t.PAIR[4]), 14)

    def draw(some, seed, n, what, r=120, take=None):
        got, rng = 0, np.random.default_rng(seed)
        told[what] = len(some)
        for k in rng.permutation(len(some)):
            if got == n:
                break
            if apart(some[k]['at'], r) and (take is None or take(some[k], got)):
                got += 1
                yield some[k]
        if got < n:
            print('TOO FEW', what, got, 'of', n)

    twelve = list(draw([p for p in every if part(p, 'file') < .25], 503, 12, 'lost in the file, under a quarter left'))
    for n, p in enumerate(twelve):
        add(f'lot {n + 1}', 'asked', 'speck', PALE, p, SPECK // 2, shots=p['shots'], left={q: p[q] for q in STATES[2:]})
    run = [p for n in s.windows for p in json.loads((t.LOCAL / f'specks-wide-{n}.json').read_text('utf-8')) if t.reaches(p['window'], t.around(*p['at']))]
    for n, p in enumerate(draw(run, 516, 4, 'the same, but it runs into other drawing')):
        add(f'joined {n + 1}', 'asked', 'speck', PALE, p, SPECK // 2, shots=p['shots'], left={'file': p['file']})
    high = [min(p['shots']) for p in twelve] + [35, 60]
    held = [p for p in every if all(part(p, q) >= .8 for q in STATES[2:])]
    like = [p for p in held if any(abs(min(p['shots']) / q - 1) <= 1 / 3 for q in high)]
    keeps = np.random.default_rng([511, 1]).permutation([max(p['file'], 0) / min(p['shots']) for p in twelve])
    first = ['bare'] * 2 + ['restored'] * 3 + ['file'] * 3
    asked = [0, 0]

    def lone(p, _):
        asked[0] += 1
        return alone(p)[0]

    for n, p in enumerate(draw(like, 518, 12, 'held in all, high as one of the fourteen, and alone', take=lone)):      # the held ones first, then the ones to vanish
        if n < 4:
            add(f'held {n + 1}', 'unchanging', 'speck', PALE, p, SPECK // 2, (1,) * 5, shots=p['shots'])
            continue
        n -= 4
        add(f'vanish {n + 1}', 'changing', 'speck', PALE, p, SPECK // 2, tuple(int(q < STATES.index(first[n])) for q in range(5)), colour=p['colour'], shots=p['shots'], keeps=float(keeps[n]), **{'from': first[n]})

    import lots
    calm = []
    for name, g in lots.grounds.items():                                        # calm skin: a pair, no hand's work, no glint near, no light of its own in the middle
        x0, y0 = g['corner']
        for k, x, y in k_.in_order(name):
            i, j = y + 20 - y0, x + 20 - x0
            c = dict(window=name, at=[x + 20 + t.X, y + 20 + t.Y], pair=[s.windows[name].numbers[k], s.windows[name].numbers[k + 1]], light=float(g['light'][i - 14:i + 14, j - 14:j + 14].mean()))
            if g['busy'][i, j] > 75 and g['glint'][i, j] > 25 and t.reaches(name, t.around(*c['at'])):
                calm.append(c)

    why = {}

    def bare_skin(p, _, lights=True):
        """lights=False, for a mark that is laid in: the last of these alone. In the box of the ticks and 2 px round it no light of 20 steps in both shots or in a later state, of any width; and no state with half the height of the weakest true mark."""
        box, v = light(p)
        q = {n: steps(a) for n, a in pictures(box, v).items()}
        near, h = (q['shot 1'] + q['shot 2']) / 2, {n: heights(a) for n, a in q.items()}
        inside = lambda a: max(abs(a[0] - N // 2), abs(a[1] - N // 2)) <= SPECK // 2 + 2
        seen = lambda n: tops(h[n], 20, 5, wide=True) if lights else []
        word = 'a light in both shots' if any(inside(a) for a, _ in couples(seen('shot 1'), seen('shot 2'))) else 'a light in a later state' if any(inside(a) for n in STATES[2:] for a in seen(n)) else \
            'half a mark' if max(mark_height(q[n], near, 11) for n in STATES[2:]) >= 17.8 else 'taken'
        why[word] = why.get(word, 0) + 1
        return word == 'taken'

    for n, p in enumerate(draw(calm, 514, 4, 'bare skin', take=bare_skin)):
        add(f'bare skin {n + 1}', 'unchanging', 'speck' if n < 2 else 'mark', PALE if n < 2 else OLIVE, p, SPECK // 2 if n < 2 else 11, (0,) * 5)
    names = list(MARKS)[:3] * 2
    skin = lambda c: s.plane(c['window'], t.around(*c['at']), c['pair'][0])[MID + 36:MID + 64, MID + 36:MID + 64].mean((0, 1))
    own = {m: skin(dict(at=v[0], window=v[2], pair=v[3])) for m, v in MARKS.items()}

    def alike(p, got):
        """Each of the three colours within a third of the skin at the mark's source."""
        asked[1] += 1
        if np.abs(skin(p) / own[names[got]] - 1).max() > 1 / 3 or not bare_skin(p, got, lights=False):
            return False
        c = dict(p, mark=names[got], **{'from': 'bare'})
        box, v = light(c)
        return lay_mark(c, v, box)[0] is not None

    first = ['shot 1'] * 2 + ['bare'] * 2 + ['restored'] * 2
    for n, p in enumerate(draw(calm, 519, 6, 'bare skin of the colour at the mark that is laid in', take=alike)):
        add(f'mark {n + 1}', 'unchanging' if n < 2 else 'changing', 'mark', OLIVE, p, MARKS[names[n]][1] // 2, tuple(int(q >= STATES.index(first[n])) for q in range(5)), mark=names[n], **{'from': first[n]})
    for c in cards:
        if c['group'] == 'asked' and c['kind'] == 'speck':
            c['alone'], c['others and ring, each shot'] = alone(c)
    print('asked before 12 specks stood alone', asked[0], '| before 6 marks had their skin', asked[1])
    print('ALONE of the twelve', sum(c.get('alone', False) for c in cards if c['what'].startswith('lot')), '| of all asked', [(c['what'], c['alone'], c['others and ring, each shot']) for c in cards if 'alone' in c])
    LOT.write_text(json.dumps({'to choose from': told, 'cards': cards}, indent=1), 'utf-8')
    (t.LOCAL / 'cards.json').write_text(json.dumps([{'what': c['what'], 'at': c['at'], 'window': c['window']} for c in cards]), 'utf-8')
    print('bare skin, asked and why refused', why)
    print('cards', len(cards), told)
    for c in cards:
        if c['group'] == 'asked':
            print('  ', c['what'], c['at'], c['window'], c['pair'], c.get('shots'), c.get('left'))


def controls():
    """Two neighbouring planes 30 off the pair, on the side where the skin is softer: specks for each true one, over the squares that have a speck on a card."""
    true = false = 0
    for c in json.loads(LOT.read_text('utf-8'))['cards']:
        if c['kind'] != 'speck' or c['group'] == 'unchanging' and c['truth'][0] == 0:
            continue
        box, n = t.around(*c['at']), s.windows[c['window']].numbers
        k = n.index(c['pair'][0])
        see = lambda q: heights(steps(t.look(s.plane(c['window'], box, n[q]), box)))
        found = len(couples(tops(see(k)), tops(see(k + 1))))
        sides = []
        for o in (-30, 30):
            if 0 <= k + o and k + o + 1 < len(n):
                a, b = see(k + o), see(k + o + 1)
                sides.append((float((a ** 2).mean() + (b ** 2).mean()), len(couples(tops(a), tops(b))), o))
        soft_ = min(sides)
        true, false = true + found, false + soft_[1]
        print(c['what'], c['at'], 'true', found, '| 30 off', soft_[2], 'planes:', soft_[1], '' if soft_[1] <= found / 10 else 'OVER ONE IN TEN', flush=True)
    print('all squares: true', true, '30 off', false, 'share', round(false / max(true, 1), 3), 'bar .1')


def cell(v, half, letter):
    v = cv2.copyMakeBorder(cv2.resize(np.uint8(v >> 8), None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST), 26, 14, 5, 5, cv2.BORDER_CONSTANT, value=(40, 40, 40))
    a, b, H, W = Z * (N // 2 - half), Z * (N // 2 + half), v.shape[0], v.shape[1]
    for q in (a, b):
        for p0, p1 in (((5 + q, 16), (5 + q, 25)), ((5 + q, H - 13), (5 + q, H - 4)), ((0, 26 + q), (4, 26 + q)), ((W - 5, 26 + q), (W - 1, 26 + q))):
            cv2.line(v, p0, p1, (255, 255, 255), 2)
    return cv2.putText(v, letter, (8, 19), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 230, 120), 2, cv2.LINE_AA)


def page(c, p, letters):
    """letters: {letter: state} in the order in which they stand."""
    cells = [cell(p[state], c['half'], letter) for letter, state in letters.items()]
    text = np.full_like(cells[0], 40)
    for i, line in enumerate(('Is there', c['asked'], 'between the ticks?')):
        cv2.putText(text, line, (24, 150 + 44 * i), cv2.FONT_HERSHEY_SIMPLEX, .9, (255, 255, 255), 2, cv2.LINE_AA)
    return np.vstack([np.hstack(cells[:3]), np.hstack([text, *cells[3:]])])


README = """{n} cards, card-1 to card-{n}. Each shows one small piece of the back of a beetle in five pictures, A to E, at 4 times. The five are of the same place, but were not made in the same way.
Each picture has small white ticks at its rim. They stand round one small box in the middle of the picture. Beside the pictures a question names one thing: "a small pale light", "an olive patch", "a violet patch" or "a straight side".

Is that thing there, between the ticks? For each letter say one of:
"there"        it is there
"weaker"       it is there, but weaker than in another picture of this card
"not there"    it is not there
"cannot tell"  only if you truly cannot say

Some pictures have more grain than others. A single bright px of grain is not the thing. All five may have it, and none may have it. Look at every card by eye, at full size. Judge each card by itself.
Write the answers to a file, nothing else in it:
{{"1": {{"A": "there", "B": "weaker", "C": "not there", "D": "cannot tell", "E": "there"}}, "2": {{...}}, ...}}
"""


def author(to):
    to = t.pathlib.Path(to)
    to.mkdir(parents=True, exist_ok=True)
    for c in json.loads(LOT.read_text('utf-8'))['cards']:
        if c.get('from') or c['what'].startswith('held'):
            p = built(c)
            cv2.imwrite(str(to / f"{c['what'].replace(' ', '-')}.png"), page(c, p, {n: n for n in STATES})[..., ::-1])
            print(c['what'], c['at'], 'from', c.get('from'),'| pattern', c['truth'], '|', {q: c[q] for q in ('shots', 'keeps', 'mark', 'strength', 'its source stands at') if q in c}, '| after', c['heights of what was laid'], flush=True)


def write(deck, keys, hand):
    was = s.OFF
    import cards as old                                                         # the closed lane's writer of decks; it sets another rim for the light
    s.OFF, some = was, []
    agrees = json.loads((t.LOCAL / 'agrees.json').read_text('utf-8'))           # line 1.0b, by agree.py
    for c in json.loads(LOT.read_text('utf-8'))['cards']:
        p = built(c)
        some.append({'under': [(n, None) for n in STATES], 'p': p, 'c': c, 'key': {q: c[q] for q in ('what', 'group', 'kind', 'at', 'truth', 'same')} | {'agrees': agrees[c['what']], 'alone': c.get('alone')}})
    letters = lambda lot, n: [str(q) for q in lot.permutation(list('ABCDE'))]   # letters[i] is the letter of state i
    pages = lambda c, labels, lot: [page(c['c'], c['p'], {q: STATES[labels.index(q)] for q in 'ABCDE'})]
    old.write(deck, keys, int(hand), pages, some, letters, README.format(n=len(some)), 'states')


if __name__ == '__main__':
    {'lot': lot, 'controls': controls, 'author': author, 'write': write}[sys.argv[1]](*sys.argv[2:])

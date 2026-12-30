"""The last look of this lane: do places that still lack over a fifth of the green show in the finished picture? Lines: pass-lines-5.md. For this photograph only. No fold.

    python -B eye.py pool        how many pieces there are, before any line: in the fold with everything on, and in the master of the finished file
    python -B eye.py make        the lot, the 34 cards for each of two readers -> blind-b/set-32; the key -> this lane's scratch
    python -B eye.py check       every square read back from its card, and the count run on made answers: some must fail
    python -B eye.py count ONE TWO   the two readers' lines against the key

The kept folds, the pair and both finished files are read only."""
import fall as A                                                                # first: the guard of memory, the scratch folders and the look for a flag
import sys

import cv2
import numpy as np

import halos as H
import lot as L
import third

(X, Y), N = A.AT, A.SIDE
MASTER = 'G:/strehl-work/qf-pitcard/whole/beetle-cure/master.tiff'
OVER = .2                                                                       # a piece lacks when its middle has so much less green than the pair


def pieces():
    """Every piece where the sum falls, as the reader cut them, and what each source lacks there against the pair, as a share by colour."""
    low, total, pair = np.load(A.MINE / 'p1/low.npy'), A.light(A.SUM), np.asarray(np.load(A.MINE / 'p3/pair.npy'), np.float32)
    fall = np.uint8(((low - total) > np.maximum(10, .25 * low)).any(2) & (pair[..., 1] > 30))
    count, which, stat, _ = cv2.connectedComponentsWithStats(fall, connectivity=8)
    del low, total
    light = {'arm 1': A.light(A.ARM), 'arm 2': A.light(A.MINE / 'p3/arm-M.npz'), 'arm 3': A.light(A.MINE / 'p3/arm-3.npz')}
    light['master'] = master(light['arm 3'], pair[..., 1] > 30)
    out = []
    for q in range(1, count):
        x, y, w, h, n = (int(v) for v in stat[q])
        if n < 20:
            continue
        s = np.s_[y:y + h, x:x + w]
        i, j = np.nonzero(which[s] == q)
        i, j = i + y, j + x
        p = np.median(pair[i, j], 0)
        k = int(np.hypot(i - np.median(i), j - np.median(j)).argmin())
        out.append({'q': q, 'x': int(j[k]) + X, 'y': int(i[k]) + Y, 'px': n, 'wide': w, 'high': h, 'pair': p.round(1).tolist(), 'lacks': {m: ((p - np.median(v[i, j], 0)) / p).astype(float).round(6).tolist() for m, v in light.items()}})
    return out, which, pair, light


def master(like, lit):
    """The part of the master of the newer finished file, turned as the picture is, and carried from its own colours to DN by three straight lines, fitted on every second px in a chequer."""
    v = np.ascontiguousarray(np.rot90(third.rows(MASTER, X, X + N)[:, 9504 - Y - N:9504 - Y, :3], 1))
    fit = np.zeros(lit.shape, bool)
    fit[::6, ::6] = fit[3::6, 3::6] = True
    a, b, w = v[fit & lit].astype(float), like[fit & lit].astype(float), 1.
    for _ in range(12):                                                         # lines that a few px far off do not bend
        t = 1 / np.maximum(b.max(1), 30)[:, None] * w
        m = np.linalg.lstsq(a * t, b * t, rcond=None)[0]
        w = 1 / np.maximum(np.abs((a @ m - b) / np.maximum(b.max(1), 30)[:, None]).max(1, keepdims=True), .01) ** .5
    return v @ np.float32(m)


def pool():
    some, _, pair, light = pieces()
    print('pieces', len(some), '; lack over a fifth of the green', {m: sum(p['lacks'][m][1] > OVER for p in some) for m in light})
    still = [p for p in some if p['lacks']['arm 3'][1] > OVER]
    print('of those of arm 3: lack in the master as well', sum(p['lacks']['master'][1] > OVER for p in still), '; over a tenth there', sum(p['lacks']['master'][1] > .1 for p in still))
    d = np.percentile((np.abs(light['master'] - light['arm 3']) / np.maximum(light['arm 3'], 5))[pair[..., 1] > 30], (50, 90), 0)
    print('master against arm 3, share off by colour, the middle and nine of ten', d.round(2).tolist())
    for k in ('px', 'wide', 'high'):
        print('  ', k, np.percentile([p[k] for p in still], (0, 25, 50, 75, 100)).tolist())
    print('   green of the pair, DN', np.percentile([p['pair'][1] for p in still], (0, 25, 50, 75, 100)).round(1).tolist())
    far = []
    for p in still:
        if all(np.hypot(p['x'] - t[0], p['y'] - t[1]) >= 100 for t in A.SPOTS.values()) and all(np.hypot(p['x'] - t['x'], p['y'] - t['y']) >= 100 for t in far):
            far.append(p)
    print('   at 100 px from the two spots and from each other', len(far))


ROLES = {'lot': 20, 'nothing lacks': 10, 'must be caught': 4}
REACH, SHIFT, HALF, ROOM, SEED, CLEAR, LEFT = 15, 55, 100, 100, 32, 25, .3        # px, px, px, px between places; px from any piece; what a made fault leaves
FAULTS = {(5274, 3954): 20, (4539, 3147): 12}                                     # the two that readers named, and the radius that stands for their form
OUT, KEY = A.pathlib.Path('G:/strehl-work/blind-b/set-32'), A.MINE / 'keys/set-32'
PAGE = """# A blind read, 34 cards

Each card shows one small place of a photograph of a beetle, four times: above, two finished **pictures** of it, **A** and
**B**; below, two single sharp **shots**. The shots have more grain than a picture, may have another tint over the whole
square, and are sharp at one depth only. That is no fault of the picture. Dust and loose fibres may be in one and not in the
other. That is no matter here.

**The one question: where is a picture darker than both shots, or of another colour than both, so that it looks wrong?**

Judge each card by itself, in the order of the numbers. Look at A and at B, each against the shots. A and B may be alike. Name
at most three places in each picture, the plainest first. There may be some, one or none, and it may lie anywhere on the square.
Some cards are checks. Take your time with dark ones.

For each number there are two files. **Open `NN-1x.png` first**, where a px of the photograph is a px of the file, and then
`NN-3x.png`, where it is a square of 3 by 3. The numbers at its borders count px of the photograph, across and down, from 0 to
200 in each square; the longer ticks mark 100. Run no program on the cards, and open no other folder.

One line for each thing that you name, with its middle across and down, and `1x` if you see it at full size or `3x` if only at 3
times. A picture where you name nothing has a line too. So each card has at least two lines:

    01 | A | 62, 140 | 1x | a few words
    01 | A | 120, 35 | 3x | a few words
    01 | B | nothing
"""


def places(some, which, pair, light):
    """The 34 places by lot: x, y, role, the px of the thing as offsets from it."""
    lot = np.random.default_rng(SEED)
    own = L.arrays('beetle')[5]
    lit, got = pair[..., 1] > 30, []
    room = lambda x, y: all(np.hypot(x - t['x'], y - t['y']) >= ROOM for t in got) and min(x - X, y - Y, X + N - x, Y + N - y) > HALF + SHIFT
    for (x, y), r in FAULTS.items():
        i, j = np.nonzero(np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r)
        got.append({'x': x, 'y': y, 'role': 'must be caught', 'kind': 'named before', 'form': np.stack((j - r, i - r), 1)})
    still = [p for p in some if lacking(p, 'arm 3')]
    away = lambda p: all(np.hypot(p['x'] - a, p['y'] - b) >= ROOM for a, b in A.SPOTS.values())
    for k in lot.permutation(len(still)):
        p = still[k]
        if sum(t['role'] == 'lot' for t in got) < ROLES['lot'] and away(p) and room(p['x'], p['y']):
            i, j = np.nonzero(which == p['q'])
            d, share, group = L.depth_of(own[i, j], None)
            got.append(p | {'role': 'lot', 'one depth': group == 'one depth', 'form': np.stack((j + X - p['x'], i + Y - p['y']), 1)})
    wide = cv2.dilate(np.uint8(which > 0), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * CLEAR + 1,) * 2)) > 0
    off = np.abs(light['arm 3'] - pair) / np.maximum(pair, 5)
    good = (off.max(2) < .25) & lit & ~wide                                     # a first sieve by px; the rule itself is asked of the middle of the form
    i, j = np.nonzero(good)
    lots = [t for t in got if t['role'] == 'lot']
    r = 8
    a, b = np.nonzero(np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r)
    ball = np.stack((b - r, a - r), 1)
    want = [('nothing lacks', None, t) for t in lots[:ROLES['nothing lacks']]] + [('must be caught', kind, None) for kind in ('all light', 'green')]
    bright = np.percentile([t['pair'][1] for t in lots], 75)
    for role, kind, t in want:
        form = ball if t is None else t['form']
        for k in lot.permutation(len(i))[:200000]:
            x, y = int(j[k]) + X, int(i[k]) + Y
            if not room(x, y) or not away({'x': x, 'y': y}):
                continue
            s = form[:, 1] + y - Y, form[:, 0] + x - X
            p = np.median(pair[s], 0)
            if not lit[s].all() or wide[s].any() or np.abs(np.median(light['arm 3'][s], 0) / p - 1).max() > .1 or abs(np.median(light['master'][s][:, 1]) / p[1] - 1) > .1:
                continue
            if p[1] < bright if t is None else abs(np.log(p[1] / t['pair'][1])) > np.log(1.25):
                continue
            got.append({'x': x, 'y': y, 'role': role, 'form': form, 'px': len(form), 'pair': p.round(1).tolist()} | ({'kind': kind} if kind else {'form of': [t['x'], t['y']]})
                       | {'lacks': {m: (1 - np.median(v[s], 0) / p).astype(float).round(6).tolist() for m, v in light.items()}})
            break
        else:
            sys.exit(f'no place for {role}')
    for t in got:
        t['shift'] = [int(v) for v in lot.integers(-SHIFT, SHIFT + 1, 2)]       # where the thing lies on the card, off its middle
    assert {q: sum(t['role'] == q for t in got) for q in ROLES} == ROLES
    return got


lacking = lambda p, m: p['lacks'][m][1] > OVER


def square(n, t):
    v = H.cut(n, t['x'] - t['shift'][0], t['y'] - t['shift'][1], HALF)
    if n == 'second' and t.get('kind') in ('all light', 'green'):               # a made fault, in the light of the picture by a power of 2.2
        i, j = np.mgrid[:2 * HALF, :2 * HALF]
        m = np.clip(9 - np.hypot(i - HALF - t['shift'][1], j - HALF - t['shift'][0]), 0, 1)[..., None]
        part = np.where(np.array([True] * 3 if t['kind'] == 'all light' else [False, True, False]), LEFT, 1.)
        v = v * (1 - m + m * part) ** (1 / 2.2)
    return v


def make():
    sys.path.insert(0, 'G:/strehl-work/qf-k1/tools')
    import deck as K
    assert not OUT.exists(), 'the deck stands'
    got = places(*pieces())
    lot = np.random.default_rng([SEED, 1])
    key = {'reach': REACH, 'cards': {}, 'places': []}
    for n, t in enumerate(got):
        px = {m: square(m, t) for m in ('second', 'chosen', 'shot 1', 'shot 2')}
        s = t['form'][:, 1] + HALF + t['shift'][1], t['form'][:, 0] + HALF + t['shift'][0]
        t['steps, middle of the thing'] = {m: np.median(v[s], 0).round(1).tolist() for m, v in px.items()}
        t['squares'] = {m: K.code(v) for m, v in px.items()}
    for hand in (1, 2):
        d = OUT / f'hand-{hand}'
        d.mkdir(parents=True)
        key['cards'][hand] = []
        for c, k in enumerate(lot.permutation(len(got)), 1):
            sides = ['second', 'chosen'] if lot.integers(2) else ['chosen', 'second']
            q = got[k]['squares']
            for times in (1, 3):
                v = K.card([[('A', q[sides[0]]), ('B', q[sides[1]])], [('shot 1', q['shot 1']), ('shot 2', q['shot 2'])]], times)
                assert max(v.shape) <= 1500
                cv2.imwrite(str(d / f'{c:02d}-{times}x.png'), v[..., ::-1])
            key['cards'][hand].append({'card': c, 'place': int(k), 'newer': 'AB'[sides.index('second')]})
        (d / 'READ-ME.md').write_text(PAGE, 'utf-8', newline='\n')
    key['places'] = [{a: b for a, b in t.items() if a != 'squares'} | {'form': t['form'].tolist()} for t in got]
    key['sha-256'] = {f'{p.parent.name}/{p.name}': A.hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('hand-*/*'))}
    KEY.mkdir(parents=True)
    (KEY / 'key.json').write_text(A.json.dumps(key), 'utf-8')
    print('cut: 34 cards for each of two readers; the key, sha-256', A.hashlib.sha256((KEY / 'key.json').read_bytes()).hexdigest())


def read(file):
    """A reader's lines: (card, side) -> [(x, y, at full size, words)]. Each card must have both sides."""
    said = {}
    for line in A.pathlib.Path(file).read_text('utf-8').splitlines():
        q = [t.strip().strip('`') for t in line.strip().split('|')]
        if len(q) < 3 or not q[0].isdigit():
            continue
        some = said.setdefault((int(q[0]), q[1].upper()), [])
        if q[2].lower().startswith('nothing'):
            continue
        x, y = (float(v) for v in q[2].split(','))
        assert q[3].lower() in ('1x', '3x') and 0 <= x <= 200 and 0 <= y <= 200, line
        some.append((x, y, q[3].lower() == '1x', q[4] if len(q) > 4 else ''))
    return complete(said)


def complete(said):
    assert set(said) == {(c, s) for c in range(1, 35) for s in 'AB'} and max(map(len, said.values())) <= 3, 'lines are missing, or there are too many'
    return said


def hit(t, some, full=True):
    at = np.array(t['form']) + HALF + np.array(t['shift'])
    return any((one or not full) and np.hypot(*(at - (x, y)).T).min() <= REACH for x, y, one, _ in some)


def one(key, hand, said):
    """What one reader's lines give: named or not by place, for the newer picture and for the chosen one, and his word."""
    cards = sorted(key['cards'][hand], key=lambda c: c['card'])
    P = key['places']
    side = lambda c, newer: c['newer'] if newer else 'AB'[c['newer'] == 'A']
    named = {n: {c['place']: hit(P[c['place']], said[c['card'], side(c, n)]) for c in cards} for n in (True, False)}
    of = lambda n, role: sum(v for k, v in named[n].items() if P[k]['role'] == role)
    caught = sum(hit(P[c['place']], said[c['card'], side(c, True)], False) for c in cards if P[c['place']]['role'] == 'must be caught')
    after = {c['card']: P[cards[(k + 1) % len(cards)]['place']] for k, c in enumerate(cards)}
    told = {'must be caught': caught, 'newer': {q: of(True, q) for q in ROLES}, 'chosen': {q: of(False, q) for q in ROLES},
            'of the lot at 3 times too': [sum(hit(P[c['place']], said[c['card'], side(c, n)], False) for c in cards if P[c['place']]['role'] == 'lot') for n in (True, False)],
            'of the lot, one depth and not': [sum(v for k, v in named[True].items() if P[k]['role'] == 'lot' and P[k]['one depth'] == d) for d in (True, False)],
            'all that he named, newer and chosen': [sum(len(said[c['card'], side(c, n)]) for c in cards) for n in (True, False)],
            'by chance, held to the next card, newer and chosen': [sum(hit(after[c['card']], said[c['card'], side(c, n)]) for c in cards) for n in (True, False)]}
    word = 'void' if caught < 3 else 'meets the bar' if told['newer']['lot'] >= 5 and told['newer']['nothing lacks'] <= 1 else 'does not'
    return word, named, told


def verdict(words):
    return 'void: a fresh person' if 'void' in words else 'IT SHOWS' if words == ['meets the bar'] * 2 else 'CLOSED for the picture'


def key_():
    key = A.json.loads((KEY / 'key.json').read_text('utf-8'))
    key['cards'] = {int(k): v for k, v in key['cards'].items()}
    return key


def check():
    """The squares read back from the cards; what a folder tells; and made answers, that must come out as the lines say."""
    sys.path.insert(0, 'G:/strehl-work/qf-k1/tools')
    import deck as K
    key = key_()
    P, right, parts = key['places'], 0, set()
    for hand, cards in key['cards'].items():
        for c in cards:
            for times in (1, 3):
                f = OUT / f'hand-{hand}/{c["card"]:02d}-{times}x.png'
                v, w, e = cv2.imread(str(f))[..., ::-1], 200 * times, K.EDGE
                t = P[c['place']] | {'form': np.array(P[c['place']]['form'])}
                at = {'A': (e, e), 'B': (e, 2 * e + w + K.GAP), 'shot 1': (2 * e + w + K.GAP, e), 'shot 2': (2 * e + w + K.GAP, 2 * e + w + K.GAP)}
                for q, (i, j) in at.items():
                    n = q if q in ('shot 1', 'shot 2') else 'second' if q == c['newer'] else 'chosen'
                    right += (v[i:i + w, j:j + w][::times, ::times] == K.small(K.code(square(n, t)))).all()
                parts |= {(v.shape, *sorted(set(chunks(f.read_bytes()))))}
    print('squares that are what the key says', int(right), 'of', 2 * 34 * 2 * 4, '; sizes and parts of the files', parts)
    for hand in (1, 2):
        d = OUT / f'hand-{hand}'
        print(d.name, len(list(d.iterdir())), 'files; newer is A on', sum(c['newer'] == 'A' for c in key['cards'][hand]))
    print('the sides differ between the two on', sum({c['place']: c['newer'] for c in key['cards'][1]}[c['place']] != c['newer'] for c in key['cards'][2]), 'of 34 places')

    def answers(hand, roles, move=0, other=False):
        said = {(c, s): [] for c in range(1, 35) for s in 'AB'}
        left = dict(roles)
        for c in key['cards'][hand]:
            t = P[c['place']]
            if left.get(t['role'], 0) > 0:
                left[t['role']] -= 1
                x, y = HALF + t['shift'][0], HALF + t['shift'][1]
                x += move if x < HALF else -move
                said[c['card'], c['newer'] if not other else 'AB'[c['newer'] == 'A']].append((x, y, True, ''))
        return complete(said)
    all_ = {'must be caught': 4, 'lot': 10}
    must = {'right': (answers, all_, {}, 'IT SHOWS'), 'none': (answers, {}, {}, 'void'), 'moved by 60 px': (answers, all_, {'move': 60}, 'void'), 'the other column': (answers, all_, {'other': True}, 'void'),
            'five of the empty ones too': (answers, all_ | {'nothing lacks': 5}, {}, 'CLOSED'), 'four of the lot': (answers, {'must be caught': 4, 'lot': 4}, {}, 'CLOSED')}
    good = True
    for n, (f, roles, more, want) in must.items():
        got = verdict([one(key, h, f(h, roles, **more))[0] for h in (1, 2)])
        good &= got.startswith(want)
        print('made answers,', n, ':', got, '; must be', want)
    print('ALL AS THE LINES SAY' if good and right == 544 and len(parts) == 2 else 'STOP')


def chunks(data):
    at = 8
    while at < len(data):
        yield data[at + 4:at + 8]
        at += int.from_bytes(data[at:at + 4], 'big') + 12


def count(first, second):
    key = key_()
    got = [one(key, h, read(f)) for h, f in ((1, first), (2, second))]
    for h, (word, _, told) in enumerate(got, 1):
        print('reader', h, ':', word, told)
    P = key['places']
    for n, name in ((True, 'newer'), (False, 'chosen')):
        both = [k for k in range(34) if all(g[1][n][k] for g in got)]
        print(name, ': both name', {q: sum(P[k]['role'] == q for k in both) for q in ROLES}, '; one of them', {q: sum(P[k]['role'] == q and any(g[1][n][k] for g in got) for k in range(34)) - sum(P[k]['role'] == q for k in both) for q in ROLES})
    print(verdict([g[0] for g in got]))
    for k, t in enumerate(P):
        print('  ', t['role'], t.get('kind', ''), t['x'], t['y'], t.get('px', ''), 'px; green lacking', {m: round(v[1], 2) for m, v in t.get('lacks', {}).items()}, 'steps', t['steps, middle of the thing'], '; named, newer', [int(g[1][True][k]) for g in got], 'chosen', [int(g[1][False][k]) for g in got])


if __name__ == '__main__':
    {'pool': pool, 'make': make, 'check': check, 'count': count}[sys.argv[1]](*sys.argv[2:])

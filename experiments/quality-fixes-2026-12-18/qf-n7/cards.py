"""The two decks of lines 1.1b and 2.5.

    WALK=walk-lots python -B cards.py sheets TO           what an eye picks the made lights and the lines from: the planes at each address of 1.1b, in the order of the lot (seed 416), and the finished squares of 2.5
    WALK=walk-lots python -B cards.py planes DECK KEYS    line 1.1b: DECK/hand-1 and hand-2 with a READ-ME, the keys into KEYS
    WALK=walk-lots python -B cards.py steps DECK KEYS     line 2.5: the same

What the eye picked stands in PICKED and LINES. The counts are made by count.py, committed before a key exists."""
import base64
import hashlib
import json
import secrets
import sys
import zlib

import steps as s
from steps import W, X, Y, STEPS, THINGS, alpha, blur, cv2, grid, lay, lights, mends, np, plane, square, through, up, windows

s.OFF = 49                                                                      # the look reads 42 px round a px, so 49 round the box are enough for BOX px more
HERE, Z = W.HERE, 3
A = json.loads((HERE / 'addresses.json').read_text('utf-8'))
PAIRS = {'blocks': (144, 143), 'ribs': (142, 141), 'streak': (61, 82), 'spot': (129, 130), 'thread': (124, 125)}
NAMES = [v for v in 'ABCDEFGHJKLMNPQRSTUVWXYZ'] + [v + v for v in 'ABCDEFGHJKLMNPQRSTUVWXYZ']


def around(box, size):
    """The box of `size` px whose look, BOX px more on each side, has the middle of this one."""
    x, y, a, b = box
    n = size - 2 * s.BOX
    return x + a // 2 - n // 2, y + b // 2 - n // 2, n, n


mid = lambda v, size: v[(v.shape[0] - size) // 2:(v.shape[0] + size) // 2, (v.shape[1] - size) // 2:(v.shape[1] + size) // 2]


def shown_planes(window, pair):
    """Every 4th plane within 24 of the pair (of each of the two at the streak, and all between them), every 8th over the rest."""
    a, b = min(pair[0], pair[-1]) if abs(pair[0] - pair[-1]) > 1 else pair[0], max(pair) if abs(pair[0] - pair[-1]) > 1 else pair[0]
    near = list(range(a - 24, b + 25, 4))
    out = [*range(near[0] - 8, -1, -8), *near, *range(near[-1] + 8, 182, 8)]
    return sorted(p for p in out if p in windows[window].numbers)


def midway(window, pair):
    """The planes farthest from those that a card shows, 28 and more from the pair: a light of its own is cut there."""
    return sorted(p for p in [*range(pair[0] - 28, -1, -8), *range(pair[0] + 28, 182, 8)] if p in windows[window].numbers)


def display(cuts):
    top = np.quantile(np.stack([v.max(2) for v in cuts]), .985)
    return lambda v: np.uint8(255 * np.clip(np.cbrt(np.maximum(v, 0) / top), 0, 1) + .5)


def cell(v, box, size, label, ticks=True):
    """8 bits, `size` px a side at 3 times, with the ticks at the ends of the box and a letter."""
    v = cv2.copyMakeBorder(cv2.resize(np.ascontiguousarray(v), None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST), 26, 14, 5, 5, cv2.BORDER_CONSTANT, value=(40, 40, 40))
    a, b = box[2:]
    i, j = size // 2 - b // 2, size // 2 - a // 2
    for q in (5 + Z * j, 5 + Z * (j + a)):
        cv2.line(v, (q, 16), (q, 25), (255, 255, 255), 2)
        cv2.line(v, (q, v.shape[0] - 13), (q, v.shape[0] - 4), (255, 255, 255), 2)
    for q in (26 + Z * i, 26 + Z * (i + b)):
        cv2.line(v, (0, q), (4, q), (255, 255, 255), 2)
        cv2.line(v, (v.shape[1] - 5, q), (v.shape[1] - 1, q), (255, 255, 255), 2)
    return cv2.putText(v, label, (8, 19), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 230, 120), 2, cv2.LINE_AA)


def page(cells, across, down):
    cells = cells + [np.full_like(cells[0], 40)] * (across * down - len(cells))
    return np.vstack([np.hstack(cells[k:k + across]) for k in range(0, across * down, across)])


codes8 = lambda v: np.uint8(v >> 8)
order = [int(k) for k in np.random.default_rng(416).permutation(12)]


def sheets(to):
    to = W.pathlib.Path(to)
    to.mkdir(parents=True, exist_ok=True)
    for n, k in enumerate(order if not (to / 'planes-0-address-2.png').exists() else ()):
        p = A['addresses'][k]
        b = around(p['box'], 80)
        numbers = midway(p['window'], p['pair'])
        cuts = [mid(plane(p['window'], b, *p['pair']), 80)] + [mid(plane(p['window'], b, q), 80) for q in numbers]
        show = display(cuts)
        cv2.imwrite(str(to / f'planes-{n}-address-{k}.png'), page([cell(show(v), p['box'], 80, t) for v, t in zip(cuts, ['pair', *map(str, numbers)])], 6, -(-len(cuts) // 6))[..., ::-1])
        print(n, k, p['from'], p['box'], len(numbers), flush=True)
    cells = []
    for k, p in enumerate(A['line 2.5']):
        b = around(p['box'], 120)
        try:
            lights(p['window'], b, p['pair'])                                   # the bare merge must reach the whole square
        except IndexError:
            print('the bare merge does not reach', k, p['box'], flush=True)
        cells.append(cell(codes8(s.shown(b)), p['box'], 120, f"{k} {p['role']}"))
    cv2.imwrite(str(to / 'squares.png'), page(cells, 4, 3)[..., ::-1])
    for n, (w, a, b, c, e) in THINGS.items():
        box = around((a - X, c - Y, b - a + 1, e - c + 1), 120)
        lights(w, box, PAIRS[n])
        q = square(box)
        off = (through(lay(lay(up[q], q, grid), q, mends), box) != s.shown(box)).any(-1).sum()
        print(n, 'px off the file in the square of 120 px', int(off), flush=True)


def discs(to):
    """The planes 18, 22 and 26 to each side of the pair at each address: small discs that lie whole in the picture."""
    for part in range(3):
        cells = []
        for n, k in list(enumerate(order))[part * 4:part * 4 + 4]:
            p = A['addresses'][k]
            b = around(p['box'], 80)
            numbers = [p['pair'][0] + q for q in (-26, -22, -18, 18, 22) if p['pair'][0] + q in windows[p['window']].numbers]
            cuts = [mid(plane(p['window'], b, *p['pair']), 80)] + [mid(plane(p['window'], b, q), 80) for q in numbers]
            show = display(cuts)
            row = [cell(show(v), p['box'], 80, t) for v, t in zip(cuts, [f'{k}: pair', *map(str, numbers)])]
            cells += row + [np.full_like(row[0], 40)] * (6 - len(row))
        cv2.imwrite(str(W.pathlib.Path(to) / f'discs-{part}.png'), page(cells, 6, 4)[..., ::-1])


# What an eye picked from the sheets, before any card was made: address -> the plane, the middle in the picture of 80 px, the size. Six small discs or crescents of discs, each whole. A trial with pieces of
# larger discs was thrown away before a reader had it: the oval that they were cut to had an outline of its own, which no shot has
PICKED = {5: (102, 67, 46, 28, 28), 3: (109, 25, 36, 30, 30), 6: (100, 19, 31, 36, 38), 8: (112, 53, 16, 36, 28), 9: (122, 38, 51, 24, 26), 11: (122, 38, 20, 28, 36)}
# The two true lines among the planted squares of 2.5, by eye: which square -> its course in the picture of 120 px. And two soft lights of the picture itself: square -> the middle, the reach
LINES = {6: [(66, 82), (78, 84), (88, 88), (95, 100)], 8: [(35, 15), (42, 20), (48, 28)]}
SOFT = {9: (68, 45, 8), 8: (22, 55, 8)}


def final(box):
    q = square(box)
    return lay(lay(up[q], q, grid), q, mends)


def oval(shape, box, at, soft):
    """1 inside the ellipse that fills `box`, soft at its rim, in a square whose first px is `at` (row, column)."""
    x, y, a, b = box
    i, j = np.ogrid[:shape[0], :shape[1]]
    r = np.hypot((i + at[0] - y - (b - 1) / 2) / (b / 2), (j + at[1] - x - (a - 1) / 2) / (a / 2))
    return blur(np.float32(r <= 1)) if soft <= 1 else cv2.GaussianBlur(np.float32(r <= 1), (0, 0), soft)


def height(a, b, box, size, grey=False):
    """How far two finished squares stand apart in the box, in steps, after a blur of 1 px: the colour that differs most, or the mean of the three. A plant is set by the mean: set by one colour alone,
    a plant on orange skin was a trace of blue that no eye finds."""
    d = blur(np.float32(a) / 257) - blur(np.float32(b) / 257)
    d = np.abs(d.mean(-1)) if grey else np.abs(d).max(-1)
    w, h = box[2:]
    return float(d[size // 2 - h // 2 - 2:size // 2 - h // 2 + h + 2, size // 2 - w // 2 - 2:size // 2 - w // 2 + w + 2].max())


def reach(make, goal):
    """The strength at which make(strength) -> height comes to the goal."""
    low, high = 0., 1.
    while make(high) < goal:
        high *= 2
        if high > 64:
            sys.exit('that height cannot be reached')
    for _ in range(12):
        half = (low + high) / 2
        low, high = (half, high) if make(half) < goal else (low, half)
    return high


def write(deck, keys, hand, pages_of, cards, letters_of, readme, name):
    """The pages of one hand: the cards in an order by lot, the letters by lot; the key sealed elsewhere."""
    deck, keys = W.pathlib.Path(deck) / f'hand-{hand}', W.pathlib.Path(keys)
    deck.mkdir(parents=True)
    keys.mkdir(parents=True, exist_ok=True)
    lot, key, sizes = np.random.default_rng(secrets.randbits(128)), [], set()
    for n, at in enumerate(lot.permutation(len(cards)), 1):
        c = cards[int(at)]
        labels = letters_of(lot, len(c['under']))
        sums = []
        for part, v in zip('ab', pages_of(c, labels, lot)):
            f = deck / (f'card-{n}{part}.png' if name == 'planes' else f'card-{n}.png')
            cv2.imwrite(str(f), v[..., ::-1])
            sizes.add(v.shape)
            sums.append(hashlib.sha256(f.read_bytes()).hexdigest())
        key.append({'card': n, 'letters': {q: k for q, (k, _) in zip(labels, c['under'])}, 'sha256': sums} | c['key'])
    if len(sizes) != 1 or max(max(v) for v in sizes) > 1500:
        sys.exit(f'pages of other sizes: {sizes}')
    (deck / 'READ-ME.txt').write_text(readme, 'utf-8', newline='\n')
    f = keys / f'hand-{hand}.sealed'
    f.write_bytes(base64.b85encode(zlib.compress(json.dumps(key).encode(), 9)))
    print('hand', hand, 'cards', len(key), 'page', sizes, 'key', hashlib.sha256(f.read_bytes()).hexdigest(), flush=True)


def planes_deck(deck, keys):
    rng, cards, told = np.random.default_rng([416, 1]), [], []
    made = [k for k in order if k in PICKED]
    rest = [k for k in order if k not in PICKED]
    full = [int(k) for k in rng.permutation([1, 1, 1, 0, 0, 0])]
    source, flat, sign = [made[int(k)] for k in rng.permutation(6)[:3]], [int(k) for k in rng.permutation([10, 15, 20])], [int(k) for k in rng.choice([-1, 1], 3)]

    def piece(k):
        """The window, the box and the light of a picked piece in the square of 80 px round it."""
        p, (n, u, v, w, h) = A['addresses'][k], PICKED[k]
        x, y, a, b = p['box']
        box = (x + a // 2 - 40 + u - w // 2, y + b // 2 - 40 + v - h // 2, w, h)
        return p, n, box, plane(p['window'], around(box, 80), n)

    def card(what, kind, window, pair, box, light, cut=None):
        b = around(box, 80)
        show = shown_planes(window, pair)
        cuts = [mid(plane(window, b, n), 80) for n in show]
        look, end = display(cuts), through(light, b)
        near = through(plane(window, b, *(pair if abs(pair[0] - pair[1]) == 1 else pair[:1])), b)
        told.append((what, kind, box, cut, len(show), 'steps over the near pair', round(height(end, near, box, 80), 1), 'over the file', round(height(end, s.shown(b), box, 80), 1), 'mean light', round(float(np.mean(end) / 257)), 'nearest shown', min(abs(cut - n) for n in show) if cut else None))
        print(told[-1] if kind != 'five' else (what, len(show)), flush=True)
        if kind == 'made' and height(end, near, box, 80) < 25:
            sys.exit('a made light stands under 25 steps')
        cards.append({'top': codes8(end), 'light': look(mid(light, 80)), 'box': box, 'under': [(n, look(v)) for n, v in zip(show, cuts)], 'key': {'what': what, 'kind': kind, 'cut': cut}})

    for n, (w, a, b, c, e) in THINGS.items():
        box = (a - X, c - Y, b - a + 1, e - c + 1)
        card(n, 'five', w, PAIRS[n], box, final(around(box, 80)))
    for k, f in zip(made, full):
        p, n, box, v = piece(k)
        L = final(around(box, 80))
        m = oval(L.shape, box, (around(box, 80)[1] - s.OFF, around(box, 80)[0] - s.OFF), 1.2)[..., None] * (1 if f else .5)
        card(f'made {k}', 'made', p['window'], p['pair'], box, L + m * (v - L), n)
    for k, q in zip(rest[:3], source):
        p, (_, n, own, v) = A['addresses'][k], piece(q)
        x, y, a, b = p['box']
        box = (x + a // 2 - own[2] // 2, y + b // 2 - own[3] // 2, *own[2:])
        L = final(around(box, 80))
        m = oval(L.shape, box, (around(box, 80)[1] - s.OFF, around(box, 80)[0] - s.OFF), 1.2)[..., None]
        card(f'light of {q} at {k}', 'foreign', p['window'], p['pair'], box, L + m * .5 * (v - L))                     # half, or they would outshine the made ones
    for k, a, g in zip(rest[3:], flat, sign):
        p = A['addresses'][k]
        x, y, w, h = p['box']
        box = (x + w // 2 - a // 2, y + h // 2 - a // 2, a, a)
        b = around(box, 80)
        L, was = final(b), s.shown(b)
        i, j = box[1] - b[1] + s.OFF, box[0] - b[0] + s.OFF
        m = np.zeros(L.shape[:2], np.float32)
        m[i:i + a, j:j + a] = 1
        skin = np.median(np.cbrt(np.maximum(L[m > 0], 0)), 0)
        flat_at = lambda t: np.where(m[..., None] > 0, np.maximum(skin * (1 + g * t), 0) ** 3, L).astype(np.float32)
        base = np.median(np.float32(through(flat_at(0), b))[40 - a // 2 + 2:40 + a // 2 - 2, 40 - a // 2 + 2:40 + a // 2 - 2] / 257, (0, 1))
        of = lambda t: float(np.abs(np.median(np.float32(through(flat_at(t), b))[40 - a // 2 + 2:40 + a // 2 - 2, 40 - a // 2 + 2:40 + a // 2 - 2] / 257, (0, 1)) - base).max())
        card(f'flat at {k}', 'foreign', p['window'], p['pair'], box, flat_at(reach(lambda t: of(min(t, 1)) if g < 0 else of(t), 25) if g > 0 or of(1) >= 25 else 1))

    def pages(c, labels, lot):
        under = [cell(v, c['box'], 80, t) for t, (_, v) in zip(labels, c['under'])]
        if lot.integers(2):                                                     # the depths run forwards or backwards
            under = under[::-1]
        blank = np.full_like(under[0], 40)
        head = [cell(c['top'], c['box'], 80, 'TOP'), cell(c['light'], c['box'], 80, 'top, plain'), *[blank] * 4]
        half = -(-len(under) // 2)
        return [page(head + under[:half], 6, 4), page(head + under[half:], 6, 4)]

    readme = """17 cards, card-1 to card-17, each of two pages, a and b. Each card shows one small piece of the back of a beetle many times.
TOP is a finished picture. "top, plain" is the same finished picture in the tone of the pictures below it. They stand on both pages.
Below them, under letters, are single shots. In each the camera was focused at another depth, and they stand in order of depth. The letters have no order.
The white ticks at the frame stand at the edges of a small box in the middle: two above, two below, two at each side.

One question for each card:
Look at what stands between the ticks in the top picture. Is it drawn in any of the pictures below: the same shape, at the same spot, lighter or darker in the same sense? It may be fainter or stronger there, and there is more grain. Say which letter; or, if parts of it are in different pictures, which part in which; or none; or cannot tell. A picture that is only soft at that spot does not have it.

Look at every card by eye, both pages. If several pictures have it, give the one that has it best. "none" and "cannot tell" are full answers. Take them where they are true.
Write the answers to a file:
{"1": {"drawn in": "KK", "why": "in a few words"}, "2": {"drawn in": "none", "why": "..."}, "3": {"drawn in": "parts", "parts": {"the left rim": "B", "the dark spot": "FF"}, "why": "..."}, "4": {"drawn in": "cannot tell", "why": "..."}, ...}
"""
    for hand in (1, 2):
        write(deck, keys, hand, pages, cards, lambda lot, n: [NAMES[int(k)] for k in lot.permutation(len(NAMES))[:n]], readme, 'planes')


def steps_deck(deck, keys, strong=25, weak=14):
    rng, cards, N = np.random.default_rng([418, 1]), [], 120
    kinds, chain = ['flat', 'light', 'line'], ['bare', 'restored', 'mends']
    first = [int(k) for k in rng.permutation(3)]
    turn = int(rng.integers(1, 3))
    strong, weak = float(strong), float(weak)
    plan = [(kinds[k], strong, chain[first[k]]) for k in range(3)] + [(kinds[k], weak, chain[(first[k] + turn) % 3]) for k in range(3)]
    lines, others = [int(k) for k in rng.permutation(list(LINES))], [k for k in range(6, 12) if k not in LINES]
    others = [others[int(k)] for k in rng.permutation(4)]
    places = {n: (lines if n[0] == 'line' else others).pop() for n in plan}

    def states(window, box, pair):
        b = around(box, N)
        q = square(b)
        L = lights(window, b, pair)
        return b, {'shot 1': plane(window, b, pair[0]), 'shot 2': plane(window, b, pair[1]), 'bare': L['bare'], 'restored': L['restored'], 'mends': lay(lay(up[q], q, grid), q, mends)}

    def card(what, kind, box, b, S, step=None, high=None, off=0):
        end = through(S['mends'], b) if step else s.shown(b)
        under = [(n, end if n == 'mends' else through(v, b)) for n, v in S.items()] + [('plain', through(S['mends'], b, p=s.PLAIN))]
        cards.append({'top': codes8(end), 'box': box, 'under': [(n, codes8(v)) for n, v in under], 'key': {'what': what, 'kind': kind, 'step': step, 'steps high': high}})
        apart = {n: round(height(v, end, box, N), 1) for n, v in under[:-1]}
        print(what, kind, box, step, high, 'apart from the finished square in the box, steps:', apart if kind != 'five' else 'not told', flush=True)

    for n, (w, a, b, c, e) in THINGS.items():
        box = (a - X, c - Y, b - a + 1, e - c + 1)
        at, S = states(w, box, PAIRS[n])
        card(n, 'five', box, at, S)
    for k, p in enumerate(A['line 2.5'][:6]):
        at, S = states(p['window'], p['box'], p['pair'])
        card(f'empty {k}', 'empty', tuple(p['box']), at, S)
    for (what, high, step), k in places.items():
        p = A['line 2.5'][k]
        x, y, a, b = p['box']
        x0, y0 = x + a // 2 - N // 2, y + b // 2 - N // 2                       # the first px of the picture of 120 px that the eye saw
        if what == 'line':
            on = np.array(LINES[k], np.int32)
            lo, hi = on.min(0) - 3, on.max(0) + 4
            box = (int(x0 + lo[0]), int(y0 + lo[1]), int(hi[0] - lo[0]), int(hi[1] - lo[1]))
        else:
            w = 12 if what == 'flat' else 16
            box = (x + a // 2 - w // 2, y + b // 2 - w // 2, w, w)
        at, S = states(p['window'], box, p['pair'])
        i0, j0 = at[1] - s.OFF, at[0] - s.OFF                                   # the first px of the light that is read round it
        shape = S['mends'].shape[:2]
        if what == 'flat':
            m = np.zeros(shape, np.float32)
            m[box[1] - i0:box[1] - i0 + 12, box[0] - j0:box[0] - j0 + 12] = 1
            m = cv2.GaussianBlur(m, (0, 0), .7)[..., None]
            slope = s.slopes(mid(S['mends'], N), s.shown(at))
            put = lambda v, t: (np.cbrt(np.maximum(v, 0)) + m * t * 25 / slope) ** 3
        elif what == 'light':
            own = next(q for q in SOFT if q != k)
            z, (u, v0, r) = A['line 2.5'][own]['box'], SOFT[own]
            f = around((z[0] + z[2] // 2 - N // 2 + u - r, z[1] + z[3] // 2 - N // 2 + v0 - r, 2 * r, 2 * r), N)
            of = final(f)
            m = oval(shape, box, (i0, j0), 2)[..., None]
            g = np.cbrt(np.maximum(of, 0))                                      # its form as the look shows it: in the light itself a white core of a few px would be all there is
            g = np.maximum(g - np.quantile(g[m[..., 0] > .5], .1, axis=0), 0)
            g = blur(g) / blur(g)[m[..., 0] > .5].max()
            slope = s.slopes(mid(S['mends'], N), s.shown(at))
            put = lambda v, t: (np.cbrt(np.maximum(v, 0)) + m * g * t * 25 / slope) ** 3
        else:
            m = np.zeros(shape, np.uint8)
            cv2.polylines(m, [on + (x0 - j0, y0 - i0)], False, 1, 5)
            m = blur(m)[..., None]
            put = lambda v, t: np.maximum(v + m * t * (cv2.GaussianBlur(v, (0, 0), 5) - v), 0)
        was = through(S['mends'], at)
        t = reach(lambda t: height(through(np.float32(put(S['mends'], t)), at), was, box, N, grey=True), high)
        print('strength', round(t, 2), 'of a', what, 'at', k, flush=True)
        if t > 1.3 and what == 'line':
            t = 1.
            print('the line cannot be dulled so far: it stands at', round(height(through(np.float32(put(S['mends'], t)), at), was, box, N, grey=True), 1), 'steps when it is gone')
        S = {n: np.float32(put(v, t)) if n in chain and chain.index(n) >= chain.index(step) else v for n, v in S.items()}
        card(f'{what} at {k}', 'planted', box, at, S, step, high)

    def pages(c, labels, lot):
        under = [cell(v, c['box'], N, t) for t, (_, v) in zip(labels, c['under'])]
        put = [under[int(k)] for k in np.argsort(labels)]                       # in the order of their letters, which are by lot
        blank = np.full_like(under[0], 40)
        return [page([cell(c['top'], c['box'], N, 'TOP'), blank, blank, *put], 3, 3)]

    readme = """17 cards, card-1 to card-17. Each card shows one small piece of the back of a beetle seven times: on top a picture under the name TOP, and below it six pictures under the letters A to F.
The six are the same place in other pictures of the same animal. Two of them are single shots. The letters are by lot, and on each card they mean something else.
The white ticks at the frame stand at the edges of a small box in the middle: two above, two below, two at each side.

One question for each card:
Is there anything between the ticks of the top picture that looks like a fault or a foreign thing: a block, a comb, a streak, a spot, a wrong colour, a dulled line? If so, say in a few words what. Then for EACH letter: is that thing there the same, there but weaker, not there, or can you not tell? If nothing stands out, write nothing. Some pictures may be alike, and one has another tone. A shot has more grain: that is no answer.

Look at every card by eye. "nothing" and "cannot tell" are full answers. Take them where they are true.
Write the answers to a file, with these words and no others for the letters: "same", "weaker", "not there", "cannot tell":
{"1": {"what": "a dark block at the left tick", "letters": {"A": "same", "B": "not there", "C": "weaker", "D": "same", "E": "cannot tell", "F": "same"}}, "2": {"what": "nothing", "letters": {}}, ...}
"""
    for hand in (1, 2):
        write(deck, keys, hand, pages, cards, lambda lot, n: ['ABCDEF'[int(k)] for k in lot.permutation(6)], readme, 'steps')


if __name__ == '__main__':
    {'sheets': sheets, 'discs': discs, 'planes': planes_deck, 'steps': steps_deck}[sys.argv[1]](*sys.argv[2:])

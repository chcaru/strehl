"""The six readers' folders of part (d2). For this photograph only; it needs what tiles.py cut.

    python -B deck.py clean            how far each place for a check agrees with the shots, in both files
    python -B deck.py make SET         MINE/decks/SET/hand-1..6: 1 and 2 have pairs, 3 to 6 single pictures; the key goes to MINE/keys/SET
    python -B deck.py check SET        each square read back from its card; cut one px off none may be right; which figures tell a check, or a file
    python -B deck.py third SET JSON FOLDER    the seventh folder, from the list that count.py wrote
    python -B deck.py small SET JSON FOLDER    the small folder after it: the places that count.py hidden wrote, and two checks
    python -B deck.py cells SET FOLDER    the two cells of new light of part (d1), arm 1 (called chosen) against arm 2 (called second), and two checks

Made faults have the outline of real pieces of the lead's record, turned and bent. The page of a folder says that some cards are checks."""
import tiles as T                                                               # first: it sets the limit of memory
import ast, hashlib, json, pathlib, pickle, re, subprocess, sys                     # noqa: E401
np, cv2 = T.np, T.cv2
HERE = pathlib.Path(__file__).resolve().parent
TIMES, EDGE, GAP, GREY = 3, 26, 10, 40
PAIRS, SINGLES = (1, 2), (3, 4, 5, 6)
# The known faults of the chosen picture, listed before a card was made: name, x, y, wide, high, stepped or not. Eyes named them, the lead's readers or the author on the picture beside the shot.
KNOWN = json.loads((HERE / 'known-faults.json').read_text('utf-8')) if (HERE / 'known-faults.json').exists() else []
CLEAN = json.loads((HERE / 'clean-places.json').read_text('utf-8')) if (HERE / 'clean-places.json').exists() else []
MADE = 'block', 'step', 'flat', 'sliver'
OTHER = {'chosen': 'second', 'second': 'chosen'}

HEAD = """# A blind read

The pictures show places of one photograph of a beetle. Beside them stand two single sharp **shots** of the same place, where
there are any. A shot has more grain than a picture, may have another tint, and is sharp at one depth only. That is no fault of the picture, and
its grain is no drawing. Dust and loose fibres were taken out of the photograph on purpose: a thing that the shots have and a picture
has not is no fault, if the ground that stands there now looks sound. The numbers at the borders count px of the photograph, across and down. The longer ticks mark the middle.

Look at every card yourself, one after the other, in the order of the numbers. Run no program on them, and open no other folder.
For each number there are two files. **Open `NNN-1x.png` first**, where a px of the photograph is a px of the file, and then
`NNN-3x.png`, where it is a square of 3 by 3. Some cards are checks. Take your time with dark ones.

"""
PAGE = {'pairs': HEAD + """Each card has two pictures of the place, **A** and **B**. Answer three things:

1. **At 1 time**: do you see a difference between A and B, and which is better? `A`, `B` or `none`.
2. **The middle**, some 60 px across, at 3 times: which is nearer to the shots in its **drawing**, the fine lines and edges?
   `A`, `B`, `alike` or `cannot tell`. Leave tint, brightness and grain out of it.
3. **The whole**: the same for the whole picture.

Where a card has no shots, say for 2 and 3 which one is better drawn.

One line for each card, in this form, and nothing left out:

    001 | none | alike | alike | a few words why
    002 | A | A | cannot tell | a few words why
""", 'singles': HEAD + """Each card has one **picture** of the place. Name every place on it where something is wrong with the picture:

- **stepped**: the light jumps from one px to the next along the edges of px: a square, stairs, a straight cut, px that are
  missing or stand alone, and the shots have not that there;
- **flat**: a flat piece with an edge or an end of its own, where the shots have grain or drawing;
- **smeared**: soft or washed out, where the shots have drawing;
- **colour**: a colour that is wrong there, a blot, a fringe;
- **form**: a line that is doubled, broken or lost, a thing that the shots have not.

For each say where its middle is, across and down, how large it is, and whether you see it at 1 time. A small thing beside a large
one counts by itself. A card may have several faults, one or none. `examples.png` shows one made fault of each kind, on made ground that is
of no animal.

One line for each fault, in this form. A card with several has several lines, a card with none has one:

    001 | clean
    002 | stepped | 62, 140 | 20 x 8 | 1x no | a few words
    002 | smeared | 110, 40 | 50 x 30 | 1x yes | a few words
""", 'third': HEAD + """Each card has two pictures of one small place, **A** and **B**, and words that somebody used for something near the
middle. Is that thing on A, on B, on both? And do you see it at 1 time?

One line for each card, in this form, and nothing left out. The second word is one of `A`, `B`, `both alike`, `both, more on A`,
`both, more on B`, `neither`:

    001 | both, more on A | 1x no | a few words
    002 | neither | 1x no | a few words
"""}


small = lambda v: np.uint8((np.asarray(v, np.uint32) + 128) // 257)
code = lambda v: np.uint16(np.rint(np.clip(v, 0, 255) * 257))
real = lambda v: np.asarray(v, np.float32) / 257
blur = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)


def panel(v, word, times):
    """One picture with its ticks and its word. The px begin at EDGE, EDGE."""
    v = small(v).repeat(times, 0).repeat(times, 1)
    out = np.full((v.shape[0] + EDGE, v.shape[1] + EDGE, 3), GREY, np.uint8)
    out[EDGE:, EDGE:] = v
    many = v.shape[0] // times
    put = lambda t, x, y, s=.36: cv2.putText(out, t, (x, y), cv2.FONT_HERSHEY_SIMPLEX, s, (235, 235, 235), 1, cv2.LINE_AA)
    if times > 1:
        for q in range(0, many + 1, 10):
            p, long = min(EDGE + q * times, EDGE + v.shape[0] - 1), 12 if q == many // 2 else 6 if q % 50 == 0 else 3
            out[EDGE - long:EDGE, p] = out[p, EDGE - long:EDGE] = 235
            if q % 50 == 0 and 0 < q < many:
                put(str(q), p + 3, 12)
                put(str(q), 0, p - 3, .32)
    put(word, 2, 12, .45)
    return out


def card(rows, times):
    """rows: lists of (word, px)."""
    lines = []
    for r in rows:
        some = [panel(v, w, times) for w, v in r]
        lines.append(np.hstack([np.pad(p, ((0, 0), (GAP * (n > 0), 0), (0, 0)), constant_values=GREY) for n, p in enumerate(some)]))
    wide = max(p.shape[1] for p in lines)
    out = np.vstack([np.pad(p, ((GAP * (n > 0), 0), (0, wide - p.shape[1]), (0, 0)), constant_values=GREY) for n, p in enumerate(lines)])
    if max(out.shape) > 1900:
        raise SystemExit(f'a card of {out.shape}')
    return out


def rows_of(kind, sides, shots, size, times):
    pics = list(zip(('A', 'B') if kind != 'singles' else ('picture',), sides))
    more = list(zip(('shot 1', 'shot 2'), shots))
    if times == 1 or (kind == 'singles' and size == 200):
        return [pics + more]
    if kind == 'singles':
        return [pics + more[:1], more[1:]] if more else [pics]
    return [pics, more] if more else [pics]


def outlines():
    z = pickle.loads((T.G / 'qf-mends2/edges-122b/whole-cells.pkl').read_bytes())
    out = []
    for p in z['pieces']:
        g = np.asarray(p['ground']) > 0
        i, j = np.nonzero(g)
        m = g[i.min():i.max() + 1, j.min():j.max() + 1]
        if min(m.shape) >= 20:
            out.append(m)
    return out


def shape(some, lot, wide):
    """A real outline, turned, mirrored, bent, and brought to some `wide` px on its longer side."""
    m = np.rot90(some[int(lot.integers(len(some)))], int(lot.integers(4))).astype(np.float32)
    s = wide / max(m.shape)
    m = np.pad(cv2.resize(m.copy(), None, fx=s, fy=s, interpolation=cv2.INTER_AREA), 10)
    push = [blur(lot.normal(0, 1, m.shape).astype(np.float32), 9) for _ in range(2)]
    i, j = np.mgrid[:m.shape[0], :m.shape[1]].astype(np.float32)
    m = cv2.remap(m, j + push[0] / push[0].std() * 2, i + push[1] / push[1].std() * 2, cv2.INTER_LINEAR) > .5
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    m = lab == 1 + int(np.argmax(st[1:, 4]))
    i, j = np.nonzero(m)
    return m[i.min():i.max() + 1, j.min():j.max() + 1]


def faulty(kind, v, some, lot):
    """(the picture with one made fault, its box on the tile: middle across, down, wide, high)"""
    v = real(v)
    light = blur(v, 6).max(-1)
    for turn in range(3000):
        if kind == 'sliver':
            m = np.zeros((26, 26), np.uint8)
            cv2.fillConvexPoly(m, np.int32(cv2.boxPoints(((13., 13.), (8., 17.), float(lot.uniform(0, 180))))), 1)
            m = m > 0
        else:
            m = shape(some, lot, int(lot.integers(38, 58)))
        if kind == 'block':                                                     # to squares of 4 px: stairs
            h, w = (-(-q // 4) * 4 for q in m.shape)
            m = cv2.resize(np.pad(m, ((0, h - m.shape[0]), (0, w - m.shape[1]))).astype(np.float32), (w // 4, h // 4), interpolation=cv2.INTER_AREA) > .5
            m = m.repeat(4, 0).repeat(4, 1)
        h, w = m.shape
        y, x = int(lot.integers(12, 188 - h)), int(lot.integers(12, 188 - w))
        on = np.zeros(v.shape[:2], bool)
        on[y:y + h, x:x + w] = m
        rough = float((v - blur(v, 4)).max(-1)[on].std()) if on.any() else 0
        if not on.any() or not 45 < light[on].mean() < 190 or rough < (11 if kind == 'sliver' else 4):       # something to lose there, and light enough to be seen
            continue
        if kind == 'step':                                                      # the light jumps at one straight side of px and fades away from it
            d = np.arange(200)[None] - (x + w // 2) if lot.integers(2) else np.arange(200)[:, None] - (y + h // 2)
            add = np.where(d >= 0, np.exp(-d / 14.), 0) * np.clip(cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) / 5, 0, 1)
            i, j = np.nonzero(add > .3)
            if not len(i) or max(np.ptp(i), np.ptp(j)) < 26 or light[add > .3].mean() < 55:
                continue
        break
    else:
        raise SystemExit(f'no ground for a {kind}')
    sign = 1 if light[on].mean() < 110 else -1
    if kind == 'step':
        out = v * (1 + sign * (1.1 if sign > 0 else .6) * add[..., None])
        h, w, y, x = int(np.ptp(i)) + 1, int(np.ptp(j)) + 1, int(i.min()), int(j.min())
    else:
        soft = {'block': on.astype(np.float32), 'sliver': blur(on.astype(np.float32), .8)}.get(kind)
        if soft is None:                                                        # soft over 9 px, and at an end that is cut 2 px
            a = float(lot.uniform(0, 2 * np.pi))
            i, j = np.mgrid[:200, :200].astype(np.float32)
            far = np.cos(a) * j + np.sin(a) * i
            end = np.clip((np.quantile(far[on], .6) - far) / 2 + .5, 0, 1)
            soft = np.clip(cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) / 9, 0, 1) * end
        low = blur(v, 12 if kind != 'sliver' else 7) * (1 + sign * {'block': .22, 'flat': .15, 'sliver': 0.}[kind])
        g = blur(lot.normal(0, 1, v.shape).astype(np.float32), .7)
        out = v + soft[..., None] * (low + g / g.std() * .5 - v)
    return code(out), (x + w / 2, y + h / 2, w, h)


def examples(file):
    """One made fault of each kind on made ground, twice: as it should be, and with the fault."""
    lot = np.random.default_rng(12)
    some = []
    for n, kind in enumerate(('stepped', 'flat', 'smeared', 'colour', 'form')):
        big = blur(lot.normal(0, 1, (90, 90)).astype(np.float32), 5)
        i, j = np.mgrid[:90, :90].astype(np.float32)
        lines = np.sin((j * np.cos(n) + i * np.sin(n)) / 2.2 + big / big.std() * 1.2)
        v = (80 + 22 * big / big.std() + 26 * lines + lot.normal(0, 4, (90, 90)))[..., None] * np.float32((.95, 1, 1.05))
        v = np.clip(v, 5, 250).astype(np.float32)
        bad, soft = v.copy(), blur(v, 6)
        disc = np.hypot(j - 48, i - 42) < 18
        if kind == 'stepped':
            bad[28:44, 30:58] = soft[28:44, 30:58] * 1.35
            bad[44:52, 30:44] = soft[44:52, 30:44] * 1.35
        elif kind == 'flat':
            m = disc & (j < 54)
            bad[m] = soft[m]
        elif kind == 'smeared':
            m = np.exp(-np.hypot(j - 45, i - 45) ** 2 / 500)[..., None]
            bad = v * (1 - m) + blur(v, 2.5) * m
        elif kind == 'colour':
            m = blur(disc.astype(np.float32), 3)[..., None]
            bad = v * (1 - m) + v * np.float32((1.5, .75, 1.35)) * m
        else:
            hair = blur((np.abs(i - 45 - 8 * np.sin(j / 14)) < 1.6).astype(np.float32), .7)[..., None]
            ground, v, twice = v, v * (1 - hair) + 225 * hair, np.clip((j - 52) / 3, 0, 1)[..., None]
            gone = ((j > 24) & (j < 40))[..., None]
            two = np.clip(np.roll(hair, -5, 0) * twice + hair, 0, 1)
            bad = np.where(gone, ground, np.where(j[..., None] > 40, ground * (1 - two) + 225 * two, v))
        pair = np.vstack([np.uint8(np.clip(q, 0, 255)).repeat(4, 0).repeat(4, 1) for q in (v, bad)])
        pair = np.pad(pair, ((22, 0), (0, 8), (0, 0)), constant_values=GREY)
        cv2.putText(pair, f'above: sound   below: {kind}', (4, 15), cv2.FONT_HERSHEY_SIMPLEX, .45, (235, 235, 235), 1, cv2.LINE_AA)
        some.append(pair)
    cv2.imwrite(str(file), np.hstack(some)[..., ::-1])


def flat(v):
    """Where a picture is flat, as the lead's checks.py has it."""
    fine = v - blur(v, 1.5)
    moves = np.sqrt(np.maximum(blur(fine * fine, 2), 0)).max(-1)
    m = ((moves < .45 + .012 * blur(v, 2).max(-1)) & (blur(v, 2).max(-1) > 8)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    return np.isin(lab, np.flatnonzero(st[:, 4] >= 40)[1:]), moves


def figures(v):
    m, moves = flat(real(v))
    h = len(m)
    calm = blur(moves, 8)[12:-12, 12:-12]
    i, j = np.unravel_index(int(np.argmin(calm)), calm.shape)
    return {'size': h, 'share of flat px': float(m.mean()), 'flattest, across': (j + 12) / h, 'flattest, down': (i + 12) / h, 'flattest, from the middle': float(np.hypot((i + 12) / h - .5, (j + 12) / h - .5))}


def apart(a, b, lot):
    """each figure: (the share of pairs that it puts in one order, how often names by lot do as much)"""
    out = {}
    for n in a[0]:
        v, k = np.array([r[n] for r in a + b], float), len(a)
        rank = np.array([(v < x).sum() + .5 * ((v == x).sum() + 1) for x in v])
        share = lambda r: (r[:k].sum() - k * (k + 1) / 2) / (k * len(b))
        one = share(rank)
        by = np.array([abs(share(lot.permutation(rank)) - .5) for _ in range(2000)])
        out[n] = round(float(one), 2), round(float((by >= abs(one - .5) - 1e-9).mean()), 3), bool(.35 <= one <= .65 or (by >= abs(one - .5) - 1e-9).mean() > .05)
    return out


def data():
    return json.loads((T.WORK / 'places.json').read_text('utf-8')), np.load(T.WORK / 'cut.npz')


def measure():
    """`asked` of the lead's rim.py at 17c26a9f6, its own words, and its constants."""
    text = subprocess.run(['git', '-C', str(HERE), 'show', '17c26a9f6:experiments/quality-fixes-2026-12-18/qf-mends2/rim.py'], capture_output=True, text=True, encoding='utf-8', check=True).stdout
    want = {'WIDE', 'TELL', 'KEEP', 'AGREES', 'asked'}
    names = lambda n: {n.name} if isinstance(n, ast.FunctionDef) else {q.id for t in getattr(n, 'targets', []) for q in ast.walk(t) if isinstance(q, ast.Name)}
    space = {}
    exec(compile(ast.Module([n for n in ast.parse(text).body if names(n) & want], []), 'rim.py', 'exec'), space)
    return space


def clean():
    some, z = data()
    m = measure()
    for n, t in enumerate(some):
        if t['kind'] == 'check':
            one, two = (real(z[f'{n} {k}']) for k in ('one', 'two'))
            for f in T.FILES:
                said, keep, *_ = m['asked'](np, cv2, real(z[f'{n} {f}']), one, two, np.ones(one.shape[:2], bool))
                print(t['name'], f, 'agrees', round(float((said == 0).mean()), 3), 'not', round(float((said == 1).mean()), 3), 'cannot tell', round(float((said == 2).mean()), 3), 'kept', round(float(np.nanmedian(keep)), 2))


def dealt(some, lot):
    """For each place the two of the four readers who see the chosen file: tiles that share ground go together."""
    from itertools import combinations
    two = list(combinations(SINGLES, 2))
    groups = sorted({t[GROUP] for t in some if t['kind'] != 'check'})
    for turn in range(100000):
        deal = {g: two[int(lot.integers(6))] for g in groups}
        ok = True
        for r in SINGLES:
            mine = [t for t in some if t['kind'] != 'check' and r in deal[t[GROUP]]]
            boxes = [T.box(t['at']) for t in mine]
            on = [k for k in KNOWN if any(b[0] < k['x'] < b[2] and b[1] < k['y'] < b[3] for b in boxes)]
            ok &= 28 <= len(mine) <= 33 and len(on) >= 3 and any(k['stepped'] for k in on)
        if ok:
            return deal
    raise SystemExit('no deal')


GROUP = 'group 4000'


def make(name):
    some, z = data()
    out, key = T.MINE / 'decks' / name, T.MINE / 'keys' / name
    if out.exists() or key.exists():
        raise SystemExit('that set stands already')
    if not KNOWN or len(CLEAN) < 3:
        raise SystemExit('the known faults and the clean places are listed first')
    shots = lambda n: [z[f'{n} {k}'] for k in ('one', 'two')] if some[n]['shots'] else []
    for turn in range(200):                                                     # dealt anew until no simple figure tells a check
        decks, lot = dealt_decks(some, z, 293 + 1000 * turn)
        told = tells([row | {'figures': figures(row['sides'][0])} for r in SINGLES for row in decks[r][1]])
        if all(v[2] for t in told.values() for v in t.values()):
            print('the lots of turn', turn, ':', told)
            break
    else:
        raise SystemExit('every deal is told by a figure')
    secret, sums = {}, []
    for r, (kind, rows) in decks.items():
        to, note = out / f'hand-{r}', []
        to.mkdir(parents=True)
        (to / 'READ-ME.md').write_text(PAGE[kind], 'utf-8', newline='\n')
        if kind == 'singles':
            examples(to / 'examples.png')
        order = lot.permutation(len(rows))
        for number, p in enumerate(order, 1):
            row = rows[int(p)]
            sides, t = row.pop('sides'), some[row['n']]
            for times in (3, 1):
                v = card(rows_of(kind, sides, shots(row['n']), t['at'][2], times), times)
                cv2.imwrite(str(to / f'{number:03d}-{times}x.png'), v[..., ::-1])
            note.append({'card': number, 'kind': t['kind'], 'name': t['name'], 'at': t['at'], 'shots': t['shots'], **row})
        secret[str(r)] = {'kind': kind, 'rows': note}
        sums += [f'{hashlib.sha256(f.read_bytes()).hexdigest()}  hand-{r}/{f.name}' for f in sorted(to.iterdir())]
        print('hand', r, kind, len(rows), 'cards')
    key.mkdir(parents=True)
    (key / 'key.json').write_text(json.dumps(secret, indent=1), 'utf-8')
    (HERE / f'{name}.sha256').write_text('\n'.join(sums) + '\n', 'utf-8', newline='\n')
    print('the key', hashlib.sha256((key / 'key.json').read_bytes()).hexdigest())


def tells(rows):
    f, lot = (lambda ok: [r['figures'] for r in rows if ok(r)]), np.random.default_rng(5)
    real_ = f(lambda r: not r['why'])
    return {w: apart(f(ok), real_, lot) for w, ok in (('made', lambda r: r['why'] in MADE), ('nothing wrong', lambda r: r['why'] == 'nothing wrong'), ('every check', lambda r: r['why']))}


def dealt_decks(some, z, seed):
    real_ = [n for n, t in enumerate(some) if t['kind'] != 'check']
    spare = [n for n, t in enumerate(some) if t['kind'] == 'check']
    lot, forms, turned, decks = np.random.default_rng(seed), outlines(), {}, {}
    deal = dealt(some, np.random.default_rng(seed + 5))
    for r in PAIRS:
        rows = []
        for n in real_:
            left = ('chosen', 'second')[int(lot.integers(2))]
            turned[r, n] = left
            other = 'second' if left == 'chosen' else 'chosen'
            rows.append({'n': n, 'A': left, 'B': other, 'why': '', 'sides': (z[f'{n} {left}'], z[f'{n} {other}'])})
        free = [int(v) for v in lot.permutation(spare)[:4]]
        for q, n in enumerate(free):
            f = ('chosen', 'second')[(q + int(lot.integers(2))) % 2] if q % 2 == 0 else ('second' if rows[-1]['base'] == 'chosen' else 'chosen')
            v = z[f'{n} {f}']
            if q < 2:
                rows.append({'n': n, 'base': f, 'A': f, 'B': f, 'why': 'twin', 'sides': (v, v)})
            else:
                soft, sharp = code(blur(real(v), 2)), int(lot.integers(2))
                rows.append({'n': n, 'base': f, 'A': f, 'B': f, 'why': 'one side blurred', 'right': 'AB'[sharp], 'sides': (soft, v) if sharp else (v, soft)})
        for n in lot.permutation([n for n in real_ if some[n]['kind'] == 'sheet' and some[n]['at'][2] == 200])[:2]:
            n = int(n)
            a, b = turned[r, n], 'second' if turned[r, n] == 'chosen' else 'chosen'
            rows.append({'n': n, 'A': b, 'B': a, 'why': 'turned', 'sides': (z[f'{n} {b}'], z[f'{n} {a}'])})
        decks[r] = 'pairs', rows
    for r in SINGLES:
        rows = [{'n': n, 'file': f, 'why': '', 'sides': (z[f'{n} {f}'],)} for n in real_ for f in ['chosen' if r in deal[some[n][GROUP]] else 'second']]
        good = [n for n in spare if list(some[n]['at'][:2]) in [c[:2] for c in CLEAN]]
        calm = [int(v) for v in lot.permutation(good)[:3]]
        for n in calm:
            f = ('chosen', 'second')[int(lot.integers(2))]
            rows.append({'n': n, 'file': f, 'why': 'nothing wrong', 'sides': (z[f'{n} {f}'],)})
        left = [int(v) for v in lot.permutation([n for n in spare if n not in calm])]
        base = [str(f) for f in lot.permutation(['chosen', 'chosen', 'second', 'second'])]
        for kind, n, f in zip(MADE, left, base, strict=False):
            v, at = faulty(kind, z[f'{n} {f}'], forms, lot)
            rows.append({'n': n, 'file': f, 'why': kind, 'fault': at, 'sides': (v,)})
        decks[r] = 'singles', rows
    return decks, lot


def squares(r, number, size, times, many, kind):
    """The px of a card, read back from its file."""
    v = cv2.imread(str(r / f'{number:03d}-{times}x.png'))[..., ::-1]
    step, out = size * times + EDGE + GAP, []
    form = rows_of(kind, [0] * (2 if kind != 'singles' else 1), [0] * many, size, times)
    for i, row in enumerate(form):
        for j in range(len(row)):
            y, x = EDGE + i * step, EDGE + j * step
            out.append(v[y:y + size * times, x:x + size * times])
    return out


def check(name):
    some, z = data()
    key, right, off, wide, told = json.loads((T.MINE / 'keys' / name / 'key.json').read_text('utf-8')), 0, 0, 0, []
    for h, deck in key.items():
        for row in deck['rows']:
            to, n, size = T.MINE / 'decks' / name / f'hand-{h}', row['n'], row['at'][2]
            want = [row['A'], row['B']] if deck['kind'] == 'pairs' else [row['file']]
            made = [row['why'] == 'one side blurred' and s != row['right'] for s in 'AB'] if deck['kind'] == 'pairs' else [row['why'] in MADE]
            for times in (3, 1):
                got = squares(to, row['card'], size, times, 2 * row['shots'], deck['kind'])
                wide = max(wide, *cv2.imread(str(to / f"{row['card']:03d}-{times}x.png")).shape)
                for v, f, m in zip(got, want + ['one', 'two'][:2 * row['shots']], (made + [False] * 2)[:len(got)], strict=True):
                    if m:
                        continue
                    a = small(z[f'{n} {f}'])
                    right += int(np.array_equal(v, a.repeat(times, 0).repeat(times, 1)))
                    off += int(np.array_equal(v[:, times:], a.repeat(times, 0).repeat(times, 1)[:, :-times]))
                    told.append(1)
            if deck['kind'] == 'singles':
                v = squares(to, row['card'], size, 1, 2 * row['shots'], 'singles')[0]
                row['figures'] = figures(np.uint16(v) * 257)
    print(f'squares {len(told)}, right {right}, right when cut one px off {off}; the longest side of a file {wide}')
    lot, every = np.random.default_rng(5), [r for h, d in key.items() if d['kind'] == 'singles' for r in d['rows']]
    one = [n for n, t in enumerate(some) if t['kind'] != 'check']
    figs = {k: [figures(z[f'{n} {k}']) for n in one] for k in T.FILES}
    for word, v in tells(every).items():
        print(word, 'against real', v)
    print('chosen against second, the 61 places', apart(figs['chosen'], figs['second'], lot))
    broad = {}
    for n in one:
        a, b = (real(z[f'{n} {k}']) for k in T.FILES)
        broad[some[n]['name']] = {'between': np.abs(blur(a, 12) - blur(b, 12)).mean((0, 1)).round(2).tolist()}
        if some[n]['shots']:
            s = (real(z[f'{n} one']) + real(z[f'{n} two'])) / 2
            broad[some[n]['name']] |= {k: (blur(v, 12) - blur(s, 12)).mean((0, 1)).round(2).tolist() for k, v in (('chosen', a), ('second', b))}
    (T.WORK / 'broad.json').write_text(json.dumps(broad, indent=1), 'utf-8')
    print('places whose broad light differs by over 3 steps:', [k for k, v in broad.items() if max(v['between']) > 3])


def third(name, file, folder):
    """One card for each own place that count.py listed: 100 px, both files, sides by lot, both shots, and the words. The hard ones first, each part in an order by lot.
    Eight checks are among them: four sound places with one file on both sides and words that somebody used elsewhere, and four made faults beside the same place without."""
    asked, out, keys = json.loads(pathlib.Path(file).read_text('utf-8')), pathlib.Path(folder), T.MINE / 'keys' / name
    if out.exists() or (keys / 'key-7.json').exists():
        raise SystemExit('hand 7 stands already')
    lot, rows, deck = np.random.default_rng(299), [], json.loads((keys / 'key.json').read_text('utf-8'))
    some, z = data()
    files = {k: T.opened(k)[0] for k in T.FILES}
    kept = [np.load(T.KEPT / f'rim-shot-{k}.npy', mmap_mode='r') for k in ('one', 'two')]
    for q in asked:
        b = T.box((*(int(round(v)) for v in q['at']), 100))
        cut = lambda a, x0=0, y0=0: np.array(a[b[1] - y0:b[3] - y0, b[0] - x0:b[2] - x0])
        rows.append((q, {k: cut(files[k]) for k in files}, [cut(a, *T.PART[:2]) for a in kept] if T.held(b) else []))
    said = [q for q in asked if q['of'] in ('five', 'sheet') and max(q['size']) <= 40]
    borrowed = [said[int(p)] for p in lot.permutation(len(said))[:4]]
    calm = [n for n, t in enumerate(some) if list(t['at'][:2]) in CLEAN]
    for q, n in zip(borrowed, lot.permutation(calm)[:4], strict=True):
        f, part = ('chosen', 'second')[int(lot.integers(2))], np.s_[50:150, 50:150]
        rows.append(({'why': 'one file twice', 'kind': q['kind'], 'words': q['words'], 'size': q['size'], 'file': f, 'at': some[n]['at'][:2]}, {'chosen': z[f'{n} {f}'][part], 'second': z[f'{n} {f}'][part]}, [z[f'{n} {k}'][part] for k in ('one', 'two')]))
    plain = {'block': 'flat piece with hard edges', 'step': 'straight cut in the light', 'flat': 'flat piece, drawing lost', 'sliver': 'small smooth piece, grains lost'}
    for kind in MADE:
        can = [(h, t) for h in map(str, SINGLES) for t in deck[h]['rows'] if t['why'] == kind and all(45 <= v <= 155 for v in t['fault'][:2])]
        h, t = can[int(lot.integers(len(can)))]
        x, y = (int(np.clip(round(v), 50, 150)) for v in t['fault'][:2])
        part = np.s_[y - 50:y + 50, x - 50:x + 50]
        bad = np.uint16(squares(T.MINE / 'decks' / name / f'hand-{h}', t['card'], 200, 1, 2, 'singles')[0]) * 257
        side = OTHER[t['file']]
        rows.append(({'why': kind, 'kind': 'stepped' if kind in ('block', 'step') else 'flat', 'words': plain[kind], 'size': [round(v) for v in t['fault'][2:]], 'file': t['file'], 'at': t['at'][:2]},
                     {t['file']: bad[part], side: z[f"{t['n']} {t['file']}"][part]}, [z[f"{t['n']} {k}"][part] for k in ('one', 'two')]))
    order = [int(p) for p in lot.permutation(len(rows))]
    order = [p for p in order if rows[p][0]['kind'] in ('stepped', 'flat')] + [p for p in order if rows[p][0]['kind'] not in ('stepped', 'flat')]
    third_folder(name, out, 'key-7.json', 'set-22.sha256', rows, order, lot)


def small_folder(name, file, folder):
    """One card for each place that a smear hides, in the form of the seventh folder, and two checks that it has not: a planted flat piece, and one file twice."""
    asked, out, keys = json.loads(pathlib.Path(file).read_text('utf-8')), pathlib.Path(folder), T.MINE / 'keys' / name
    if out.exists() or (keys / 'key-8.json').exists():
        raise SystemExit('hand 8 stands already')
    lot, rows, deck = np.random.default_rng(302), [], json.loads((keys / 'key.json').read_text('utf-8'))
    some, z = data()
    files = {k: T.opened(k)[0] for k in T.FILES}
    kept = [np.load(T.KEPT / f'rim-shot-{k}.npy', mmap_mode='r') for k in ('one', 'two')]
    was = [r['at'] for r in json.loads((keys / 'key-7.json').read_text('utf-8')) if r['why']]
    for q in asked:
        b = T.box((*q['at'], 100))
        rows.append((q, {k: np.array(files[k][b[1]:b[3], b[0]:b[2]]) for k in files}, [np.array(a[b[1] - T.PART[1]:b[3] - T.PART[1], b[0] - T.PART[0]:b[2] - T.PART[0]]) for a in kept] if T.held(b) else []))
    part = np.s_[50:150, 50:150]
    calm = [n for n, t in enumerate(some) if list(t['at'][:2]) in CLEAN and list(t['at'][:2]) not in was]
    n, f = calm[int(lot.integers(len(calm)))], ('chosen', 'second')[int(lot.integers(2))]
    said = [q for q in json.loads((T.MINE / 'out/own-21.json').read_text('utf-8')) if q['kind'] == 'flat' and max(q['size']) <= 40 and 'shots' not in q['words']]      # words about shots would not fit another place
    q = said[int(lot.integers(len(said)))]
    rows.append(({'why': 'one file twice', 'kind': q['kind'], 'words': q['words'], 'size': q['size'], 'file': f, 'at': some[n]['at'][:2]}, {k: z[f'{n} {f}'][part] for k in OTHER}, [z[f'{n} {k}'][part] for k in ('one', 'two')]))
    can = [(h, t) for h in map(str, SINGLES) for t in deck[h]['rows'] if t['why'] == 'flat' and list(t['at'][:2]) not in was and t['n'] != n]
    h, t = can[int(lot.integers(len(can)))]
    x, y = (int(np.clip(round(v), 50, 150)) for v in t['fault'][:2])
    part = np.s_[y - 50:y + 50, x - 50:x + 50]
    bad = np.uint16(squares(T.MINE / 'decks' / name / f'hand-{h}', t['card'], 200, 1, 2, 'singles')[0]) * 257
    side = OTHER[t['file']]
    rows.append(({'why': 'flat', 'kind': 'flat', 'words': 'smooth flat piece', 'size': [round(v) for v in t['fault'][2:]], 'file': t['file'], 'at': t['at'][:2]},
                 {t['file']: bad[part], side: z[f"{t['n']} {t['file']}"][part]}, [z[f"{t['n']} {k}"][part] for k in ('one', 'two')]))
    third_folder(name, out, 'key-8.json', 'set-23.sha256', rows, [int(p) for p in lot.permutation(len(rows))], lot)


def cells(name, folder):
    """The two cells that the finer rule of line 4 names, both arms finished alike, and two checks: one arm twice, and a smooth lighter piece planted on one side."""
    out, lot, rows = pathlib.Path(folder), np.random.default_rng(303), []
    if out.exists() or (T.MINE / 'keys' / name / 'key-9.json').exists():
        raise SystemExit('hand 9 stands already')
    arms = {'chosen': T.MINE / 'd1/free-1.npy', 'second': T.MINE / 'd1/free-2.npy'} | {k: T.KEPT / f'rim-shot-{k}.npy' for k in ('one', 'two')}
    arms = {k: np.load(f, mmap_mode='r') for k, f in arms.items()}
    cut = lambda k, at: np.array(arms[k][at[1] - 50 - T.PART[1]:at[1] + 50 - T.PART[1], at[0] - 50 - T.PART[0]:at[0] + 50 - T.PART[0]])
    row = lambda at, why, file, sides: ({'why': why, 'kind': 'flat', 'words': 'smooth piece, lighter than in the shots', 'size': [40, 40], 'file': file, 'at': list(at)}, sides, [cut(k, at) for k in ('one', 'two')])
    for at in ((5068, 4396), (4708, 4516)):
        rows.append(row(at, '', 'second', {k: cut(k, at) for k in OTHER}))
    free = [c[:2] for c in CLEAN]
    twice, bad = (free[int(p)] for p in lot.permutation(len(free))[:2])
    f, g = (('chosen', 'second')[int(lot.integers(2))] for _ in range(2))
    rows.append(row(twice, 'one file twice', f, {k: cut(f, twice) for k in OTHER}))
    v = real(cut(f, bad))
    i, j = np.mgrid[:100, :100] - 49.5
    m = np.float32(np.clip((20 - np.hypot(i, j)) / 12 + .5, 0, 1))[..., None]
    rows.append(row(bad, 'light', g, {g: code(v * (1 - .6 * m) + (blur(v, 4) * 1.15 + 3) * .6 * m), OTHER[g]: cut(f, bad)}))
    third_folder(name, out, 'key-9.json', 'set-24.sha256', rows, [int(p) for p in lot.permutation(len(rows))], lot)


def third_folder(name, out, key, sums, rows, order, lot):
    keys = T.MINE / 'keys' / name
    out.mkdir(parents=True)
    note, words = [], ['card | how large | the words']
    for number, p in enumerate(order, 1):
        q, its, shots = rows[p]
        left = ('chosen', 'second')[int(lot.integers(2))]
        for times in (3, 1):
            cv2.imwrite(str(out / f'{number:03d}-{times}x.png'), card(rows_of('third', [its[left], its[OTHER[left]]], shots, 100, times), times)[..., ::-1])
        clean_ = re.sub(r'\s+', ' ', re.sub(r'[,;]?\s*(a second one )?\b(at|near|by|from|to)?\s*\d+\s*,\s*\d+', '', q['words'])).strip()      # a place on another card would mislead here
        words.append(f"{number:03d} | {q['size'][0]} x {q['size'][1]} | {clean_}")
        note.append({'card': number, 'A': left, 'B': OTHER[left], 'why': '', **q})
    (out / 'READ-ME.md').write_text(PAGE['third'] + '\nHow large the thing is, in px, and the words, for each card:\n\n' + '\n'.join('    ' + w for w in words) + '\n', 'utf-8', newline='\n')
    (keys / key).write_text(json.dumps(note, indent=1), 'utf-8')
    (HERE / sums).write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {out.name}/{p.name}\n' for p in sorted(out.iterdir())), 'utf-8', newline='\n')
    print(len(note), 'cards, of them checks', sum(bool(r['why']) for r in note), 'and hard', sum(r['kind'] in ('stepped', 'flat') for r in note), '; the key', hashlib.sha256((keys / key).read_bytes()).hexdigest())


if __name__ == '__main__':
    {'clean': clean, 'make': make, 'check': check, 'third': third, 'small': small_folder, 'cells': cells}[sys.argv[1]](*sys.argv[2:])

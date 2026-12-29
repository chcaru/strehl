"""A blind deck over the 65 small lights that main gave back in the scarab's mends: is the old light nearer to its shot, or the mend? Prepared in the fourth round, and NOT RUN.

    python -B deck-65.py rules OUT                       which rule gives which light back, written before any picture is made. OUT: a new folder. No card
    python -B deck-65.py finish OUT                      three merges of each window through the scarab's finish: nine turns on the graphics card, each under the lock
    python -B deck-65.py make OUT DECK KEYS              the cards. DECK, KEYS: two new folders, and KEYS lies outside DECK
    python -B deck-65.py count DECK KEYS ANSWERS.json    {"1": "left: words", "2": "alike", ...}: counted once, by the lines of lines-4.md

A card: above, the sharp shot of the light's own plane, the left side, the right side, all three through the same finish; below, the same 2 stops brighter. One side is the mend, one the mend with the
old light given back. A light whose two sides differ nowhere by over 2 steps within 5 px is told and not drawn. 16 cards are checks: 4 the same twice, 6 where one side is wiped, 6 asked again the
other way round. Read: the kept windows, the picture lane's merges, and the 65 of lines-4.py, seen, with main's bench."""
import base64
import hashlib
import importlib.util
import json
import pathlib
import secrets
import sys
import zlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('lines4', HERE / 'lines-4.py')
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)                                                      # the guard comes first in there
np, cv2, COL, R = L.np, L.cv2, L.COL, L.R
spec = importlib.util.spec_from_file_location('second', HERE.parents[1] / 'quality-fixes-2026-12-18' / 'qf-mends2' / 'second-deck.py')
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)
HALF, ROUND, BACK, SEEN = D.HALF, 40, 5, 2.
SIDES = {'old': 'mend', 'mend': 'old', 'whole': 'wiped', 'wiped': 'whole'}
RULES = 'steps', 'root', 'main', 'none'                                         # C in steps by the fit, C in the root at .87, main's, none
sha = lambda data: hashlib.sha256(data).hexdigest()


def merges(which):
    w, v, o, _ = L.load(which)
    with np.load(L.IN / f'mends-{which}-chosen.npz') as z:
        return w, v, z['light'], z['laid'], o


def rules(out):
    from bench import _finished, near, points
    out = pathlib.Path(out)
    out.mkdir(parents=True)
    known, rows = json.loads((L.OUT / 'the-65.json').read_text()), []
    for which in known:
        w, v, new, laid, o = merges(which)
        x0, y0 = w.where(0, 0)
        whole = {n: near._took(w, v, new, laid, *more)[0] for n, more in (('root', ()), ('steps', (_finished(w, (o, (x0, y0))),)))}
        at = [(y - y0, x - x0, COL.index(c)) for x, y, c, *_ in known[which]]
        for (x, y, c, *_), told in zip(known[which], points.asked(w, at, L.root(v))):
            same = lambda s: np.hypot(s.x - x, s.y - y) <= 2 and s.colour == c
            rows.append({'window': which, 'x': x, 'y': y, 'colour': c, 'plane': int(w.numbers[told[0]]), 'rules': ['main', *(n for n, some in whole.items() if any(map(same, some)))]})
    (out / 'rules.json').write_text(json.dumps(rows))
    print({n: sum(n in r['rules'] for r in rows) for n in RULES}, 'of', len(rows))


def finish(out):
    """The mend, the mend with every one of its lights given back, and the shot of each light's own plane, ROUND px past it, laid into the mend."""
    import bench
    from bench import render
    case = importlib.import_module('lines-3')
    out = pathlib.Path(out)
    rows, t = json.loads((out / 'rules.json').read_text()), None
    after = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_CONSERVE': '3'}
    t = L.picture()
    for which in dict.fromkeys(r['window'] for r in rows):
        w, v, new, laid, _ = merges(which)
        (x0, y0), mine = w.where(0, 0), [r for r in rows if r['window'] == which]
        back, shot, deep = new.copy(), new.copy(), np.full(w.shape, np.inf, np.float32)
        for r in mine:
            i, j = np.ogrid[:w.shape[0], :w.shape[1]]
            r['far'] = np.hypot(i + y0 - r['y'], j + x0 - r['x']).astype(np.float32)
            m = np.clip((BACK - r['far']) / 2 + .5, 0, 1)[..., None]
            back += m * (v - back)
        for r in mine:                                                          # between two lights a px is of the nearer one
            m = (r['far'] < deep) & (r['far'] < ROUND)
            shot[m] = w.planes[w.numbers.index(r['plane'])][m]
            deep = np.minimum(deep, r.pop('far'))
        for name, light in (('mend', new), ('old', back), ('shot', shot)):
            case.room()
            with render.held('the deck of 65', need=14):
                f = bench.finish(w, after, light=light, measured=L.base.KEPT / L.base.NAMES[which] / 'finish.json', filled_by=w.build)
            got = t.lay((w, f, laid if name == 'mend' else np.float32((laid > 0) | (deep < ROUND))), freed=name == 'shot')      # nothing held in the reference
            for r in mine:
                x, y = r['x'] - got.corner[0], r['y'] - got.corner[1]
                np.save(out / f'{name}-{r["x"]}-{r["y"]}-{r["colour"]}.npy', np.float32(got.codes[y - HALF:y + HALF + 1, x - HALF:x + HALF + 1]) / 257)


def make(out, deck, keys):
    out, deck, keys = map(pathlib.Path, (out, deck, keys))
    if deck.resolve() in (keys.resolve(), *keys.resolve().parents):
        sys.exit('the key lies outside the folder of the deck')
    rows = json.loads((out / 'rules.json').read_text())
    near, some = np.hypot(*np.mgrid[-HALF:HALF + 1, -HALF:HALF + 1]) <= 5, []
    for r in rows:
        p = [np.load(out / f'{n}-{r["x"]}-{r["y"]}-{r["colour"]}.npy') for n in ('shot', 'old', 'mend')]
        r['apart'] = float(np.abs(p[1] - p[2])[near].max())
        if r['apart'] > SEEN:
            some.append(r | {'pictures': p})
    lot, cards = np.random.default_rng(secrets.randbits(128)), []
    pick = lambda n, of=None: [int(q) for q in lot.permutation(of if of is not None else len(some))[:n]]
    side = lambda a: (a, SIDES[a])[int(lot.integers(2))]
    cards += [{'kind': 'asked', 'of': q, 'left': side('old')} for q in range(len(some))]
    cards += [{'kind': 'same', 'of': q, 'left': 'old', 'file': side('old')} for q in pick(4)]
    high = [q for q, r in enumerate(some) if L.tall(r['pictures'][0], HALF, HALF, COL.index(r['colour'])) >= 20]
    cards += [{'kind': 'wiped', 'of': q, 'left': side('whole')} for q in pick(6, high)]
    cards += [{'kind': 'again', 'of': q, 'left': SIDES[cards[q]['left']]} for q in pick(6)]
    if len(cards) != len(some) + 16:
        sys.exit('too few lights for sixteen checks')
    cards = [cards[q] for q in lot.permutation(len(cards))]
    deck.mkdir(parents=True), keys.mkdir(parents=True)
    for n, c in enumerate(cards, 1):
        shot, *two = some[c['of']]['pictures']
        sides = dict(zip(('old', 'mend'), two))
        if c['kind'] == 'same':
            sides = dict.fromkeys(sides, sides[c['file']])
        elif c['kind'] == 'wiped':                                              # of the shot itself, so that the whole side is right whatever the mend did
            v, m = shot.copy(), HALF
            v[m - 4:m + 5, m - 4:m + 5] = np.median(np.concatenate([v[m - 5, m - 5:m + 6], v[m + 5, m - 5:m + 6], v[m - 5:m + 6, m - 5], v[m - 5:m + 6, m + 5]]), 0)
            sides = {'whole': shot, 'wiped': v}
        cv2.imwrite(str(deck / f'card-{n:02d}.png'), D.card(n, (shot, sides[c['left']], sides[SIDES[c['left']]]))[..., ::-1])
    key = {'cards': cards, 'lights': [{k: v for k, v in r.items() if k != 'pictures'} for r in some], 'not drawn': [r for r in rows if r['apart'] <= SEEN],
           'pictures': [sha((deck / f'card-{n:02d}.png').read_bytes()) for n in range(1, len(cards) + 1)]}
    (keys / 'key.sealed').write_bytes(base64.b85encode(zlib.compress(json.dumps(key).encode(), 9)))
    (deck / 'READ-ME.txt').write_text(f"""{len(cards)} cards. On each the sharp shot stands on the left, and two sides beside it. The lower row is the same, 2 stops brighter.
The marks at the frame point at one light in the middle. Which side is nearer to the sharp shot there, in form, light and colour: that light and what lies right round it?
Answer each card with left, right or alike, and say in words what you see. A difference that you see, however slight, is a side. Alike is where you see none or cannot say.
Some cards are checks. Look at the pictures by eye, and at every one of them. Write the answers to a file: {{"1": "left: the point is whole", "2": "alike", ...}}.
""", 'utf-8')
    print({'cards': len(cards), 'lights': len(some), 'no difference to see': len(rows) - len(some), 'the key': sha((keys / 'key.sealed').read_bytes())})


def count(deck, keys, answers):
    key = json.loads(zlib.decompress(base64.b85decode((pathlib.Path(keys) / 'key.sealed').read_bytes())))
    said = {int(n): v.split(':')[0].strip().lower() for n, v in json.loads(pathlib.Path(answers).read_text('utf-8')).items()}
    cards = key['cards']
    if sorted(said) != list(range(1, len(cards) + 1)) or not set(said.values()) <= {'left', 'right', 'alike'}:
        sys.exit('every card wants left, right or alike')
    if [sha((pathlib.Path(deck) / f'card-{n:02d}.png').read_bytes()) for n in range(1, len(cards) + 1)] != key['pictures']:
        sys.exit('a card is not as it was made')
    nearer = [None if said[n] == 'alike' else c['left'] if said[n] == 'left' else SIDES[c['left']] for n, c in enumerate(cards, 1)]
    first = {c['of']: v for c, v in zip(cards, nearer) if c['kind'] == 'asked'}
    of = lambda kind: [(c, v) for c, v in zip(cards, nearer) if c['kind'] == kind]
    slips = {'same': sum(v is not None for _, v in of('same')), 'wiped': sum(v != 'whole' for _, v in of('wiped')), 'again': sum({v, first[c['of']]} == {'old', 'mend'} for c, v in of('again'))}
    if max(slips.values()) > 1:
        print({'slips': slips, 'counted': 'no: too many slips'})
        return
    does = lambda rule, q: 'old' if rule in key['lights'][q]['rules'] else 'mend'
    wrong = {r: sum(v is not None and v != does(r, q) for q, v in first.items()) for r in RULES}
    gives = {r: sum(does(r, q) == 'old' for q in first) for r in RULES}
    kept = [q for q in first if does('steps', q) == 'mend']
    missed = [q for q in kept if first[q] == 'old']
    print({'slips': slips, **{str(k): sum(v == k for v in first.values()) for k in ('old', None, 'mend')}, 'where what a rule does is farther': wrong, 'gives back': gives,
           'the rule that stands': min(RULES, key=lambda r: (wrong[r], gives[r])), 'the old light nearer where C gives none': f'{len(missed)} of {len(first)} cards', 'so C is the whole rule': len(missed) <= .1 * len(first),
           'at': [[key['lights'][q][k] for k in ('x', 'y', 'colour')] for q in missed]})


if __name__ == '__main__':
    {'rules': rules, 'finish': finish, 'make': make, 'count': count}[sys.argv[1]](*sys.argv[2:])

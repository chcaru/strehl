"""The count of the clean run's blind deck: slips first, by reader, then every kind of card. It changes nothing: the sealed key is only read, and the bench's own rule counts.

    python -B clean-count.py ANSWERS CLEAN OUT        ANSWERS: the merged answers. CLEAN: the folder of the clean run, with deck and deck-key. OUT: a new text file

Three readers shared the cards: 1 to 73, 74 to 146, 147 to 219. A mend belongs to a card as in mends.py, `owner`: the one whose rim the card's place lies deepest in."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import hashlib, json, pathlib                                                   # noqa: E401,E402
import numpy as np                                                              # noqa: E402
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
sys.dont_write_bytecode = True
from bench import judge as _                                                    # noqa: E402,F401
judge = sys.modules['bench.judge']
READERS = {'first reader, cards 1 to 73': (1, 73), 'second reader, cards 74 to 146': (74, 146), 'third reader, cards 147 to 219': (147, 219)}
ANSWERS, KEY, REACH = 'd8a333754bd925b8117b0ca82ca48fda751106472d62820b20ce5c04812d9db9', '58be6e855bd224dd1cd13eaeb9931ea6814e5530507793e48b57c8efa12f6bd3', 36 + 16
answers, clean, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
if out.exists():
    sys.exit(f'{out.name} is there already')
sealed, said = clean / 'deck-key/key.sealed', pathlib.Path(answers).read_bytes()
for what, got, want in (('the answers', said, ANSWERS), ('the key', sealed.read_bytes(), KEY)):
    if hashlib.sha256(got).hexdigest() != want:
        sys.exit(f'{what} are not those that were hashed before the count')
key, _cuts = judge._get_key(sealed, json.loads((clean / 'deck/deck.json').read_text('utf-8'))['mark'])
said = {int(n): (v.split(':')[0].strip(), v.partition(':')[2].strip()) for n, v in json.loads(said).items()}
rows, run, lines = key['rows'], json.loads((clean / 'record.json').read_text('utf-8')), []
if sorted(said) != sorted(q['n'] for q in rows if q['n'] is not None) or {v[0] for v in said.values()} - {'A', 'B', 'alike'}:
    sys.exit('the answers are not one for each card, or one is neither A, B nor alike')
by_n, sides = {q['n']: q for q in rows if q['n'] is not None}, {n: v[0] for n, v in said.items()}
reader = lambda n: next(k for k, (a, b) in READERS.items() if a <= n <= b)
new = lambda q: {'alike': 'alike'}.get(sides[q['n']]) or ('nearer' if (q['a'] if sides[q['n']] == 'A' else 1 - q['a']) == 1 else 'farther')
tell = lambda *v: lines.append(' '.join(str(p) for p in v))


def right(q):
    """One check by the bench's own rule: count() is asked with this row alone, and the card that it repeats."""
    some = [q] + ([by_n[q['of']]] if q['check'] == 'again' else [])
    return judge.count(some, sides)[1][q['check']][0] == 1


table, checks, passed = judge.count(rows, sides)
tell('1. SLIPS ON THE HIDDEN CHECKS')
WORDS = {'twin': 'the same picture on both sides', 'again': 'a place shown twice, sides turned or not'}
for name in READERS:
    mine = [q for q in rows if q['check'] and reader(q['n']) == name]
    hard = [q for q in mine if q['check'] != 'grain']                           # the bench's rule: grain voids nothing, it says how to read "nearer"
    tell(f'{name}: {sum(not right(q) for q in hard)} slips on {len(hard)} checks' + (f', and {len(mine) - len(hard)} with grain added, which count as no slip' if len(mine) > len(hard) else ''))
    for q in mine:
        also = f', repeats card {q["of"]}' + ('' if reader(q['of']) == name else f' of the {reader(q["of"])}') + f' ({sides[q["of"]]}, new {new(by_n[q["of"]])}; here new {new(q)})' if q['check'] == 'again' else ''
        tell(f'   card {q["n"]}, {WORDS.get(q["check"], "one side spoilt: " + q["check"])}{also}: said {sides[q["n"]]}{", spoilt side " + q["false"] if q.get("false") else ""}: {"right" if right(q) else "SLIP"}')
tell('all three together, right of how many:', {k: f'{a} of {b}' for k, (a, b) in checks.items()}, '| the bench calls the deck', 'passed' if passed else 'NOT PASSED')

own = {(v[0], v[1]): v[2] for v in run['cards of their own']}
middle = {(m['x'], m['y']) for m in run['mends']}
KINDS = {'line 3': 'the 3 lights of line 3', 'only the ring': "the ring's 60 lights", 'an old light': 'the 2 discs', 'too red': "the glint's rim"}


def kind(q):
    if q['kind'] != 'picked':
        return 'the largest changes'
    at = q['x'], q['y']
    if at in own:
        return next((v for k, v in KINDS.items() if own[at].startswith(k)), 'the 17 patches')
    if at in middle:
        return 'the 115 mends, at their middle'
    sys.exit(f'card {q["n"]} is of no kind')


def owner(x, y):
    far = [np.hypot(m['x'] - x, m['y'] - y) - m['r'] for m in run['mends']]
    q = int(np.argmin(far))
    return q if far[q] <= REACH else None


cards = [q for q in rows if not q['check'] and q['n'] is not None]
tell(f'\n2. THE NEW PICTURE AGAINST THE CHOSEN ONE, {len(cards)} cards')
order = ['the 115 mends, at their middle', *KINDS.values(), 'the 17 patches', 'the largest changes']
for k in order:
    mine = [q for q in cards if kind(q) == k]
    tell(f'{k}: {len(mine)} cards, ' + ', '.join(f'{w} {sum(new(q) == w for q in mine)}' for w in ('nearer', 'alike', 'farther')))
for name in READERS:
    mine = [q for q in cards if reader(q['n']) == name]
    tell(f'{name}: {len(mine)} cards, ' + ', '.join(f'{w} {sum(new(q) == w for q in mine)}' for w in ('nearer', 'alike', 'farther')))
if any(q['n'] is None for q in rows):
    tell('places that were not shown, for the two are alike there by numbers:', sum(q['n'] is None for q in rows))

tell('\n3. EVERY CARD ON WHICH THE NEW PICTURE IS FARTHER')
mends, against = run['mends'], {}
for q in sorted((q for q in cards if new(q) == 'farther'), key=lambda q: q['n']):
    m = owner(q['x'], q['y'])
    against.setdefault(m, []).append(q)
    tell(f'card {q["n"]}, {kind(q)}{" (" + own[(q["x"], q["y"])] + ")" if (q["x"], q["y"]) in own else ""}, at {q["x"]:g}, {q["y"]:g}: {said[q["n"]][1]} | mend',
         'none' if m is None else f'{mends[m]["x"]:g}, {mends[m]["y"]:g} r {mends[m]["r"]:g}')
again = [(q, by_n[q['of']]) for q in rows if q['check'] == 'again']
for q, first in again:
    if new(q) == 'farther' and new(first) != 'farther':
        m = owner(first['x'], first['y'])
        against.setdefault(m, []).append(first)
        tell(f'card {q["n"]}, a check, shows the place of card {first["n"]} again and says farther, where that said {new(first)}: the stricter reading counts. Mend {mends[m]["x"]:g}, {mends[m]["y"]:g}')

tell(f'\n4. THE MENDS THAT GO OUT WHOLE: {len([m for m in against if m is not None])} of {len(mends)}')
for m in sorted(k for k in against if k is not None):
    here = [q for q in cards if owner(q['x'], q['y']) == m]
    tell(f'{mends[m]["x"]:g}, {mends[m]["y"]:g} r {mends[m]["r"]:g}: farther on', ', '.join(f'card {q["n"]}' for q in against[m]), '| all cards in it:',
         ', '.join(f'{q["n"]} {new(q)}' for q in sorted(here, key=lambda q: q['n'])))
both = [m for m in range(len(mends)) if m in against and any(new(q) == 'nearer' for q in cards if owner(q['x'], q['y']) == m)]
tell('of them with a card that says nearer as well:', len(both))
if None in against:
    tell('cards that say farther and lie at no mend:', ', '.join(str(q['n']) for q in against[None]))
text = '\n'.join(lines) + '\n'
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(text)
print(text)

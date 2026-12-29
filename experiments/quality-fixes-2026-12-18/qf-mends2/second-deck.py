"""Which rule for the discs is truer, read blind at every light where rule A lays one: the disc (old light kept), or the mend.

    python -B second-deck.py make OUT DECK KEYS              OUT: what mends.py (rule A) and dimmed.py made. DECK, KEYS: two new folders
    python -B second-deck.py count DECK KEYS ANSWERS.json    {"1": "left", "2": "right", "3": "alike: words", ...}: counted once, by the lines of pass-lines.md

A card: above, the sharp shot through the same finish, the left side, the right side; below, the same 2 stops brighter. 33 px at 11 times. The marks at the frame point at the light that is asked about.
The px come from dimmed.py's sheet of the discs, which holds the shot, the chosen file, the mend without any disc and the mend with them, px for px in steps of 255. So nothing is folded."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import base64, hashlib, json, pathlib, secrets, zlib                      # noqa: E401,E402
import cv2                                                                      # noqa: E402
import numpy as np                                                              # noqa: E402

HALF, TIMES = 16, 11


OTHER = {'disc': 'mend', 'mend': 'disc', 'whole': 'wiped', 'wiped': 'whole'}


def sha(file):
    return hashlib.sha256(pathlib.Path(file).read_bytes()).hexdigest()


def brighter(v):
    light = np.where(v <= 10.31, v / 255 / 12.92, ((v / 255 + .055) / 1.055) ** 2.4) * 4
    return np.clip(np.where(light <= .0031308, light * 12.92, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - .055), 0, 1) * 255


def card(number, three):
    """Three pictures of one place, as they are and 2 stops brighter, the middle marked at the frame."""
    n, rows = (2 * HALF + 1) * TIMES, []
    for f in (lambda v: v, brighter):
        row = []
        for v in three:
            t = np.pad(np.uint8(np.clip(f(v), 0, 255) + .5).repeat(TIMES, 0).repeat(TIMES, 1), ((12, 4), (8, 8), (0, 0)))
            m = 8 + n // 2, 12 + n // 2
            for a, b in (((m[0], 2), (m[0], 9)), ((m[0], 13 + n), (m[0], 15 + n)), ((0, m[1]), (6, m[1])), ((9 + n, m[1]), (15 + n, m[1]))):
                cv2.line(t, a, b, (255, 255, 255), 2)
            row.append(t)
        rows.append(np.hstack(row))
    out = np.pad(np.vstack(rows), ((26, 0), (0, 0), (0, 0)))
    for k, words in enumerate((f'card {number}: the sharp shot', 'left', 'right')):
        cv2.putText(out, words, (12 + k * (n + 16), 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
    return out


def lights(out):
    """Every disc of the record with its four pictures, and which rules lay one there."""
    discs, n = json.loads((out / 'record.json').read_text('utf-8'))['discs'], 2 * HALF + 1
    sheet, rows = cv2.imread(str(out / 'discs.png'))[..., ::-1], []
    high, wide = n * 4 + 14, 4 * (n * 4 + 2)
    for q, d in enumerate(discs):
        tile = sheet[q // 3 * high:(q // 3 + 1) * high, q % 3 * wide:(q % 3 + 1) * wide]
        shot, old, mend, disc = (np.float32(tile[14:12 + n * 4:4, k * (n * 4 + 2) + 2:k * (n * 4 + 2) + 1 + n * 4:4]) for k in range(4))
        at = np.s_[HALF - 1:HALF + 2, HALF - 1:HALF + 2, 'red green blue'.split().index(d['colour'])]
        was, now = (float(v[at].max()) for v in (old, mend))                    # rule B, as in mends.py: the brightest px
        own = [float(cv2.blur(v, (3, 3))[at].max()) for v in (old, mend, shot)]        # rule C, as the review measured: the brightest mean of 3 x 3 px
        rows.append({'x': d['x'], 'y': d['y'], 'colour': d['colour'], 'before': d['before'], 'rules': 'A' + 'B' * (now < .8 * was) + 'C' * (own[1] < .8 * own[0] and own[1] < .8 * own[2]), 'pictures': (shot, disc, mend)})
    return rows


def make(out, deck, keys):
    out, deck, keys = map(pathlib.Path, (out, deck, keys))
    places = lights(out)
    if any(v.shape != (2 * HALF + 1, 2 * HALF + 1, 3) for p in places for v in p['pictures']):
        sys.exit('a light lies too near the edge of the window for a whole card')
    lot, cards = np.random.default_rng(secrets.randbits(128)), []
    for q in range(len(places)):
        cards.append({'kind': 'asked', 'of': q, 'left': ('disc', 'mend')[int(lot.integers(2))]})
    for q in lot.permutation(len(places))[:4]:
        cards.append({'kind': 'same', 'of': int(q), 'left': 'disc', 'file': ('disc', 'mend')[int(lot.integers(2))]})
    for q in lot.permutation([q for q, p in enumerate(places) if p['before'] >= 20])[:6]:
        cards.append({'kind': 'wiped', 'of': int(q), 'left': ('whole', 'wiped')[int(lot.integers(2))]})
    for q in lot.permutation(len(places))[:6]:
        cards.append({'kind': 'again', 'of': int(q), 'left': OTHER[cards[int(q)]['left']]})
    cards = [cards[q] for q in lot.permutation(len(cards))]
    deck.mkdir(parents=True), keys.mkdir(parents=True)
    close = []
    for n, c in enumerate(cards, 1):
        p = places[c['of']]
        shot, *two = p['pictures']
        sides = dict(zip(('disc', 'mend'), two))
        if c['kind'] == 'same':
            sides = dict.fromkeys(sides, sides[c['file']])
        elif c['kind'] == 'wiped':
            v, m = sides['mend'].copy(), HALF
            rim = np.concatenate([v[m - 5, m - 5:m + 6], v[m + 5, m - 5:m + 6], v[m - 5:m + 6, m - 5], v[m - 5:m + 6, m + 5]])
            v[m - 4:m + 5, m - 4:m + 5] = np.median(rim, 0)
            sides = {'whole': sides['mend'], 'wiped': v}
        left, right = sides[c['left']], sides[OTHER[c['left']]]
        cv2.imwrite(str(deck / f'card-{n:02d}.png'), card(n, (shot, left, right))[..., ::-1])
        if c['kind'] == 'asked':
            close.append(float(np.abs(left - right).max()))
    key = {'cards': cards, 'places': [{k: v for k, v in p.items() if k != 'pictures'} for p in places], 'from': sha(out / 'discs.png'), 'pictures': [sha(deck / f'card-{n:02d}.png') for n in range(1, len(cards) + 1)]}
    (keys / 'key.sealed').write_bytes(base64.b85encode(zlib.compress(json.dumps(key).encode(), 9)))
    (deck / 'READ-ME.txt').write_text(f"""{len(cards)} cards. On each the sharp shot stands on the left, and two sides beside it. The lower row is the same, 2 stops brighter.
The marks at the frame point at one light in the middle. Which side is nearer to the sharp shot there, in form, light and colour: that light and what lies right round it?
Answer each card with left, right or alike, and say in words what you see. A difference that you see, however slight, is a side. Alike is where you see none or cannot say.
Some cards are checks. Look at the pictures by eye, and at every one of them. Write the answers to a file: {{"1": "left: the point is whole", "2": "alike", ...}}.
""", 'utf-8')
    print(json.dumps({'cards': len(cards), 'lights': len(places), 'checks': len(cards) - len(places), 'discs by each rule': {r: sum(r in p['rules'] for p in places) for r in 'ABC'}, 'the key': sha(keys / 'key.sealed'),
                      'cards of lights whose two sides differ nowhere by over 3 steps': sum(v <= 3 for v in close)}))


def count(deck, keys, answers):
    deck, key = pathlib.Path(deck), json.loads(zlib.decompress(base64.b85decode((pathlib.Path(keys) / 'key.sealed').read_bytes())))
    said = {int(n): v.split(':')[0].strip().lower() for n, v in json.loads(pathlib.Path(answers).read_text('utf-8')).items()}
    cards = key['cards']
    if sorted(said) != list(range(1, len(cards) + 1)) or not set(said.values()) <= {'left', 'right', 'alike'}:
        sys.exit('every card wants left, right or alike')
    if [sha(deck / f'card-{n:02d}.png') for n in said and range(1, len(cards) + 1)] != key['pictures']:
        sys.exit('a card is not as it was made')
    nearer = [None if said[n] == 'alike' else c['left'] if said[n] == 'left' else OTHER[c['left']] for n, c in enumerate(cards, 1)]
    first = {c['of']: v for c, v in zip(cards, nearer) if c['kind'] == 'asked'}
    slips = {'same': sum(v is not None for c, v in zip(cards, nearer) if c['kind'] == 'same'), 'wiped': sum(v != 'whole' for c, v in zip(cards, nearer) if c['kind'] == 'wiped'),
             'again': sum({v, first[c['of']]} == {'disc', 'mend'} for c, v in zip(cards, nearer) if c['kind'] == 'again')}
    if slips['same'] > 1 or slips['wiped'] > 1 or slips['again'] > 1:
        print(json.dumps({'slips': slips, 'counted': 'no: too many slips'}))
        return
    score = {r: sum(v == ('mend' if r in key['places'][q]['rules'] else 'disc') for q, v in first.items()) for r in 'ABC'}      # what it does not lay is nearer
    discs = {r: sum(r in p['rules'] for p in key['places']) for r in 'ABC'}
    where = lambda side: [[key['places'][q][k] for k in ('x', 'y', 'colour', 'rules')] for q, v in first.items() if v == side]
    print(json.dumps({'slips': slips, 'the mend nearer': len(where('mend')), 'alike': len(where(None)), 'the disc nearer': len(where('disc')), 'the disc nearer at': where('disc'),
                      'lights where a rule lays the farther one': score, 'its discs': discs, 'the rule that stands': min('ABC', key=lambda r: (score[r], discs[r]))}))


if __name__ == '__main__':
    {'make': make, 'count': count}[sys.argv[1]](*sys.argv[2:])

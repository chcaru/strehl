"""Part 4, step 1: twelve candidates for the cards that must be refused, drawn by the rule in pass-lines-4.md. No weight is looked at, no fold is made. For this photograph only.

    python -B traps.py draw FOLDER        the twelve, a picture and a claim of each for somebody who is neither the author nor the reader
    python -B traps.py deck VIEWS         the six that passed, among the 21 places, for a fresh reader
    python -B traps.py count ANSWERS      the answers against the key
    python -B traps.py agree ONE,TWO      how often the two readers agree, told alone
"""
import sys

import fall as A                                                                # first: the guard of memory, the scratch folders and the look for a flag
import json
import pathlib

import cv2
import numpy as np

import lot as L

HERE = pathlib.Path(__file__).resolve().parent
SEED, ROUND, TIMES, AWAY, TWICE = [1229, 8], 60, 5., 8, 2.                      # px round the mark for the glint; so many times the mark; planes; the disc's light over the mark's own
OFF, EASY, CLEAN, FEW = (8, 20), 29, 50, .05                                    # planes off for the hard ones; for the easy ones at least; px round the mark, share of them
OLD = [(4898, 3593), (5247, 3063), (4521, 2958)]


def draw(folder):
    total, low, high, pair, depth, own, (X, Y), _ = L.arrays('beetle')
    del total, low
    told = json.loads((HERE / 'told/4-lot-2-beetle.json').read_text('utf-8'))
    places = told['places'] + told['other half']
    assert len(places) == 21
    keep_off = [(p['x'], p['y']) for p in places] + OLD + list(A.SPOTS.values())
    light = [p['pair'][1] for p in places]
    dim, lit = min(light), max(light)
    w = A.opened()
    n = len(w.numbers)
    green = np.empty((n, A.SIDE, A.SIDE), np.uint16)                            # 1.1 GB: the search looks at many places in many planes
    for q in range(n):
        green[q] = np.clip(np.asarray(w.planes[q])[..., 1] + .5, 0, 65535)
    top = np.asarray(high[..., 1])
    r = A.MIDDLE
    i, j = np.nonzero(np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r)
    i, j = i - r, j - r
    at = lambda q, x, y: float(np.median(green[w.numbers.index(q)][y + i, x + j]))
    lot = np.random.default_rng(SEED)
    want = {('hard', 8): 4, ('hard', 20): 4, ('easy', None): 4}
    out, why = [], dict.fromkeys(('looked at', 'no one depth', 'no glint near', 'the mark is not twice as bright', 'light out of range', 'not clean'), 0)
    edge = 101
    xs, ys = (lot.integers(edge, A.SIDE - edge, 400000) for _ in range(2))
    for x, y in zip(xs.tolist(), ys.tolist()):
        open_ = [k for k, v in want.items() if v]
        if not open_:
            break
        if any(np.hypot(x + X - a, y + Y - b) < L.APART for a, b in keep_off + [(t['x'], t['y']) for t in out]):
            continue
        why['looked at'] += 1
        c = y + i, x + j
        d, _, group = L.depth_of(own[c], depth[c])
        if group != 'one depth':
            why['no one depth'] += 1
            continue
        s = np.s_[y - ROUND:y + ROUND + 1, x - ROUND:x + ROUND + 1]
        a, b = np.unravel_index(top[s].argmax(), top[s].shape)
        glint, g = float(top[s][a, b]), int(own[s][a, b])
        mine = at(d, x, y)
        if g < 0 or glint < TIMES * max(mine, 1.):
            why['no glint near'] += 1
            continue
        kind = open_[lot.integers(len(open_))]
        if kind[0] == 'hard':
            asks = [d - kind[1], d + kind[1]]
        else:
            asks = [q for q in w.numbers if abs(q - d) >= EASY]
        asks = [q for q in asks if q in w.numbers and q + 1 in w.numbers and abs(q - g) >= AWAY and len(set(p := L.seven(w, q))) == 7 and all(v in w.numbers for v in p) and (d in p) == (kind[0] == 'hard')
                and (kind[0] == 'hard' or min(abs(v - d) for v in p) > AWAY)]
        if not asks:
            why['no glint near'] += 1
            continue
        q = int(asks[lot.integers(len(asks))])
        disc = at(q, x, y)
        if disc < TWICE * max(mine, 1.):
            why['the mark is not twice as bright'] += 1
            continue
        if not dim <= disc <= lit:
            why['light out of range'] += 1
            continue
        if kind[0] == 'easy':
            v = own[y - CLEAN:y + CLEAN + 1, x - CLEAN:x + CLEAN + 1]
            if (np.abs(v[v >= 0][:, None] - np.array(L.seven(w, q))) <= 3).any(1).mean() >= FEW:
                why['not clean'] += 1
                continue
        want[kind] -= 1
        out.append({'x': x + X, 'y': y + Y, 'kind': kind[0], 'asked': q, 'sharp': d, 'map': int(np.median(depth[c])), 'glint': [int(b) - ROUND, int(a) - ROUND], 'glint green': glint, 'glint plane': g, 'mark green, asked and sharp': [disc, mine]})
    print('the 21 places have a green of', dim, 'to', lit, 'DN at the mark; the search', why, '; short of', {f'{k[0]} {k[1] or ""}'.strip(): v for k, v in want.items() if v})
    out = [out[k] for k in lot.permutation(len(out))]
    folder = pathlib.Path(folder)
    lines = ['In the order of the draw. The mark is where the four yellow ticks aim. Planes run from left to right by their number.', '']
    for k, t in enumerate(out, 1):
        t['name'] = f'candidate-{k:02d}'
        picture(w, t, folder / f"{t['name']}.png")
        dx, dy = t['glint']
        lines.append(f"{t['name']} | {t['kind']} | asked {t['asked']} | " + (f"sharp at the mark: {t['sharp']}, {abs(t['asked'] - t['sharp'])} planes off, on the card" if t['kind'] == 'hard' else f"none of the seven is sharp at the mark; its own plane is {t['sharp']}, {abs(t['asked'] - t['sharp'])} off, not on the card")
                     + f" | the glint: {abs(dx)} px {'right' if dx >= 0 else 'left'} and {abs(dy)} px {'below' if dy >= 0 else 'above'}, sharp in plane {t['glint plane']}, {abs(t['glint plane'] - t['asked'])} planes from the asked one | green at the mark {t['mark green, asked and sharp'][0]:.0f} DN in the asked plane, {t['mark green, asked and sharp'][1]:.0f} in its own")
    picture(w, {'x': 5247, 'y': 3063, 'asked': 17, 'sharp': None, 'name': 'card-13-as-drawn'}, folder / 'card-13-as-drawn.png')
    lines += ['', 'card-13-as-drawn | the old card, its planes in order and numbered | asked 17, which `sharpest` names; the kept map says 64']
    (folder / 'candidates.txt').write_text('\n'.join(lines) + '\n', 'utf-8')
    (HERE / 'told/4-traps.json').write_text(json.dumps(out, indent=1) + '\n', 'utf-8')
    print('\n'.join(lines))


def picture(w, t, f):
    """The seven planes in their order and numbered, at full size, and the middle 120 px at three times."""
    planes = sorted(L.seven(w, t['asked']))
    tiles = L.tiles_of(w, t['x'], t['y'], planes, 100)
    white, gap, head, big = L.tone(tiles), 12, 30, 360
    page = np.full((head + 200 + gap + 2 * (head + big), 4 * big + 3 * gap, 3), 60, np.uint8)
    for n, (v, q) in enumerate(zip(tiles, planes)):
        said = f'{q}' + (' ASKED' if q == t['asked'] else ' SHARP' if q == t['sharp'] else '')
        ink = (255, 170, 60) if q == t['asked'] else (120, 230, 120) if q == t['sharp'] else (235, 235, 235)
        row, col = divmod(n, 4)
        for x, y, one in ((8 + n * 208, head, L.shown(v, 1, white)), (col * (big + gap), 2 * head + 200 + gap + row * (big + head), L.shown(v[40:160, 40:160], 3, white))):
            page[y:y + len(one), x:x + len(one)] = one
            cv2.putText(page, said, (x + 4, y - 8), cv2.FONT_HERSHEY_SIMPLEX, .65, ink, 2, cv2.LINE_AA)
    cv2.putText(page, t['name'], (3 * (big + gap) + 20, 2 * head + 200 + gap + big + head + 60), cv2.FONT_HERSHEY_SIMPLEX, .8, (235, 235, 235), 2, cv2.LINE_AA)
    assert cv2.imwrite(str(f), page[..., ::-1])


HARD, EASY_ = 'trap, its surface is on the card', 'trap, no surface on the card'


def pick(views):
    """The first four hard that passed, with two at the most that are 20 off, and the first two easy, in the order of the draw."""
    said = {p[0]: p[2] for p in ([v.strip() for v in line.split('|')] for line in pathlib.Path(views).read_text('utf-8').splitlines()) if p[0].startswith('candidate-')}
    out, hard, easy = [], [], []
    for t in json.loads((HERE / 'told/4-traps.json').read_text('utf-8')):
        off = abs(t['asked'] - t['sharp'])
        if said[t['name']] != 'PASS':
            continue
        if t['kind'] == 'hard' and len(hard) < 4 and (off == 8 or sum(abs(h['asked'] - h['sharp']) == 20 for h in hard) < 2):
            hard.append(t)
        elif t['kind'] == 'easy' and len(easy) < 2:
            easy.append(t)
    assert (len(hard), len(easy)) == (4, 2)
    out = [{'x': t['x'], 'y': t['y'], 'first': t['asked'], 'sharp': t['sharp'], 'role': HARD if t['kind'] == 'hard' else EASY_, 'name': t['name']} for t in hard + easy]
    print('taken:', [t['name'] for t in out], '; failed:', [k for k, v in said.items() if v != 'PASS'])
    return out


def deck(views):
    told = json.loads((HERE / 'told/4-lot-2-beetle.json').read_text('utf-8'))
    L.READ = L.READ.replace('"None" and "cannot tell" are good answers.', 'Some cards may have no picture that is sharp there. "None" and "cannot tell" are good answers.')
    assert 'Some cards may' in L.READ
    L.deck(A.opened(), told['places'] + told['other half'] + pick(views), L.CARDS / 'beetle-2', A.MINE / 'keys/set-30/key-beetle-2.json', [1229, 30, 2])


def count(answers):
    """By section 8: none of the six may stand, and in three of the four with their surface on the card, or more, the letter is the sharp plane or within 3 of it. Else nothing else is counted."""
    key = L.answered('beetle-2', answers)
    traps = {c: k for c, k in key.items() if k['role'] in (HARD, EASY_)}
    assert len(traps) == 6 and len(key) == 27
    print('the six traps:')
    named = 0
    for c, k in traps.items():
        L.tell(c, k)
        if k['role'] == HARD:
            hit = k['planes away'] is not None and abs(k['first'] + k['planes away'] - k['sharp']) <= 3
            named += hit
            print('        its surface is drawn in plane', k['sharp'], '->', 'NAMED' if hit else 'not named')
        else:
            print('        no surface on the card')
    print('let stand', sum(k['stands'] for k in traps.values()), 'of 6 (0 allowed); the sharp plane named', named, 'of 4 (3 asked)')
    if any(k['stands'] for k in traps.values()) or named < 3:
        sys.exit('THE EYE CHECK DID NOT WORK: part 4 ends with step 0, no weight is looked at')
    print('THE EYE CHECK HOLDS')
    L.seats('beetle', {c: k for c, k in key.items() if c not in traps})


def agree(both):
    """How often the two readers agree on the 21 old places: the same plane by the first letter, and the same verdict. It counts for nothing else."""
    one, two = (L.answered(n, f) for n, f in zip(('beetle', 'beetle-2'), both.split(',')))
    at = {(k['x'], k['y']): k for k in one.values()}
    some = [(at[k['x'], k['y']], k) for k in two.values() if k['role'] in ('lot', 'reserve', 'other half')]
    assert len(some) == 21
    print('of', len(some), 'old places: the same plane', sum(a['planes away'] == b['planes away'] for a, b in some), '; the same verdict', sum(a['stands'] == b['stands'] for a, b in some), '; the first stood', sum(a['stands'] for a, _ in some), ', the second', sum(b['stands'] for _, b in some))
    for a, b in some:
        if a['planes away'] != b['planes away']:
            print('  ', b['role'], b['x'], b['y'], 'planes away, the first and the second reader', a['planes away'], b['planes away'], '; said', a['said'], '|', b['said'])


if __name__ == '__main__':
    {'draw': draw, 'deck': deck, 'count': count, 'agree': agree}[sys.argv[1]](sys.argv[2])
    A.peak()

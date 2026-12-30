"""Line 8 of ../pass-lines-b.md: the 16 cards of the green scarab.

    python -B cards.py made PLACE.npz                                      every picture of a card but the candidate's, with its hash: before W
    python -B cards.py write PLACE.npz CANDIDATE.tif FOLDER KEY.json READER    one reader's folder, READER 1 or 2

The page leaves these open, and they are fixed here: the places are of seed 46, 170 px or more from the crumb, so that the crumb is on no card of a clean place, with whole shots over the card. The hard patches: two at H and one at a clean place, and the
weak one at a clean place, all of the shape of H, seed 41. The five cards that are turned over (a candidate, a final, a clean one, a patch, a plant) have their middle moved by 10 to 20 px, at most 10 of them to the side, so that the marks stay on the card."""
import hashlib
import json
import pathlib
import sys

import cv2
import numpy as np

import checks

S, GAP = 160, 24

what, place, *rest = sys.argv[1:]
p = checks.Place('scarab', place)
checks.same_masks(p)
i, j = np.nonzero(p.A)
MID, BOX = (int(j.min() + j.max()) // 2, int(i.min() + i.max()) // 2), (int(np.ptp(j)) // 2 + 13, int(np.ptp(i)) // 2 + 13)      # A with 12 px round it


def eight(v):
    return np.uint8(np.clip(np.rint(v), 0, 255))


def crop(v, by=(0, 0)):
    x, y = MID[0] + by[0], MID[1] + by[1]
    return eight(v[y - S // 2:y + S // 2, x - S // 2:x + S // 2])


def whole(q):
    s = np.s_[MID[1] - S // 2 - 20:MID[1] + S // 2 + 20, MID[0] - S // 2 - 20:MID[0] + S // 2 + 20]
    b = np.s_[MID[1] - BOX[1]:MID[1] + BOX[1], MID[0] - BOX[0]:MID[0] + BOX[0]]
    return all((v[s] > 0).any(-1).all() for v in (q.one, q.two)) and not q.busy[b].any()


def contents(candidate=None):
    """[(name, one, two, picture)], every one with the place at the middle of the cut."""
    with np.load(checks.BESIDE / 'scarab-plants.npz') as z:
        (x, y), plants = (z['corner'] - (checks.FRAME['scarab'] + p.box[0], p.box[1])).tolist(), {}
        for k in ('coin', 'ring', 'leftover'):
            plants[k] = p.final.copy()
            plants[k][y:y + z[k].shape[0], x:x + z[k].shape[1]] = np.float32(z[k]) / 257
    clean = p.places(46, 7, 170, 400, whole)
    soft = checks.g(checks.grow(p.K, 3), 1.5)[..., None]
    loose = lambda q: [v * (1 - soft) + t * soft for v, t in ((q.one, p.one), (q.two, p.two))]      # noqa: E731
    here = (p.one, p.two)
    out = [(k, *here, v) for k, v in ((('candidate', candidate), ('candidate, turned', candidate)) if candidate is not None else ())]
    out += [('final', *here, p.final), ('final, turned', *here, p.final)]
    turned = np.random.default_rng(46).integers(0, 3, 3).tolist()              # which plant, which hard patch, which clean card
    hard = [(v, off) for v, _, off in checks.patches(p, p.H, 41, 2, 12)] + [checks.patches(clean[5], p.H, 41, 1, 12)[0][::2]]
    for k, (v, off) in enumerate(hard):
        out.append((f'hard patch {k + 1}, {off} off' + ', turned' * (k == turned[1]), *(here if k < 2 else loose(clean[5])), v))
    v, _, off = checks.patches(clean[6], p.H, 41, 1, 6, 10)[0]
    out.append((f'weak patch, {off} off', *loose(clean[6]), v))
    out += [(f'clean {k + 1}' + ', turned' * (k == turned[2]), *loose(q), q.final) for k, q in enumerate(clean[:5])]
    return out + [(k + ', turned' * (n == turned[0]), *here, v) for n, (k, v) in enumerate(plants.items())]


def panels(shots, right, move, turn):
    """One card. Above at full size, below px for px at 3 times; ticks in the frame show the square that is asked about."""
    w = 3 * 3 * S + 4 * GAP
    card = np.full((S + 3 * S + 3 * GAP, w, 3), 96, np.uint8)
    for n, v in enumerate((*shots, right)):
        a = crop(v, move)
        x0, x1, y0, y1 = (S // 2 - move[0] - BOX[0], S // 2 - move[0] + BOX[0], S // 2 - move[1] - BOX[1], S // 2 - move[1] + BOX[1])
        if turn:
            a, x0, x1 = a[:, ::-1], S - x1, S - x0
        for size, top in ((1, GAP), (3, S + 2 * GAP)):
            left = GAP + n * (3 * S + GAP) + (0 if size == 3 else S)
            card[top:top + size * S, left:left + size * S] = np.kron(a, np.ones((size, size, 1), np.uint8))
            for x in (x0, x1):
                for y in (top - 9, top + size * S + 2):
                    card[y:y + 7, left + size * x - 1:left + size * x + 1] = 255
            for y in (y0, y1):
                for x in (left - 9, left + size * S + 2):
                    card[top + size * y - 1:top + size * y + 1, x:x + 7] = 255
        if n < 2:
            cv2.putText(card, 'shot', (GAP + n * (3 * S + GAP), GAP + 14), cv2.FONT_HERSHEY_SIMPLEX, .5, (230,) * 3, 1, cv2.LINE_AA)
    return card


def moved(name):
    """By how much the middle of a card that is turned over is moved: one lot for each name, the same for both readers."""
    if not name.endswith('turned'):
        return (0, 0)
    lot = np.random.default_rng(list(name.encode()))
    while True:
        dx, dy = lot.integers(-20, 21, 2).tolist()
        if 10 <= np.hypot(dx, dy) <= 20 and abs(dx) <= 10:
            return dx, dy


READ = """Sixteen cards. On each: two single shots of one place of a beetle's skin, on the left and in the middle, and a picture of the
same place on the right. Above they stand at full size, below px for px at 3 times. The white ticks at the frames show the
square that is asked about.

A shot is noisier than the picture, and that is no answer. At most of these places one loose thing, a cream crumb, was taken
out of the picture on purpose. That it is gone is no answer either.

Open 01.png, write your lines for it, and only then open the next. Go back to none. Open nothing but this folder, and run no
measure and no program on the cards. At the end say what you opened.

For each card, two questions:

1. Inside the marks, what does the picture on the right have that the shots have not, and what is missing? Name every edge,
   patch, line, ring, spot or light, say where (left or right, above or below, and about how many px of the picture at full
   size from the middle of the square), and whether you see it at full size or only at 3 times. If there is nothing, write
   "nothing".
2. Is anything left of the loose thing, or of its shadow, inside the marks? Say what and where, or "nothing".
"""

if what == 'made':
    for name, one, two, v in contents():
        print(name, hashlib.sha256(b''.join(crop(q, moved(name)).tobytes() for q in (one, two, v))).hexdigest()[:16])
else:
    import tifffile
    candidate, folder, key, reader = rest
    folder, key = pathlib.Path(folder), pathlib.Path(key)
    x, y, w, h = p.box
    x += checks.FRAME['scarab']
    all_, lot = contents(np.float32(tifffile.imread(candidate)[y:y + h, x:x + w]) / 257), np.random.default_rng()      # the order and the sides by a lot that nobody knows, kept in the key
    assert len(all_) == 16
    folder.mkdir(parents=True)
    told = {}
    for n, k in enumerate(lot.permutation(16).tolist(), 1):
        name, one, two, v = all_[k]
        swap = bool(lot.integers(2))
        cv2.imwrite(str(folder / f'{n:02}.png'), panels((two, one) if swap else (one, two), v, moved(name), name.endswith('turned'))[..., ::-1])
        told[f'{n:02}'] = dict(card=name, moved=moved(name), shots='two, one' if swap else 'one, two', sha=hashlib.sha256((folder / f'{n:02}.png').read_bytes()).hexdigest()[:16])
    (folder / 'READ-ME.txt').write_text(READ, 'utf-8')
    assert not key.exists()
    key.write_text(json.dumps(dict(reader=reader, cards=told), indent=1), 'utf-8')
    print('written', len(told), 'cards; key', hashlib.sha256(key.read_bytes()).hexdigest())

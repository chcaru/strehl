"""Line 1.1: does any of the 182 planes of the window have what the finished picture has at each of the five places and the near pair has not?

    WALK=walk-lots python -B asked.py      after line0.py, lots.py, near.py and both counts of eye2.py. Written: line-1-1.json, and a sheet in the scratch to look at.

All light is that which the last row reads: the picture with its mends in it, and each plane led there by the one matrix of `through`. In the box grown by 3 px, a blur of 6 px taken off:
E is the picture less the mean of the near pair, e a plane less that mean. Only their rests are asked (rests.py): what blur of the near pair explains is taken off. Likeness: the sum of e times E over the root
of the sums of their squares, all px and colours together. Height: the root of the mean of e squared over that of E. A plane holds the thing if at one of nine shifts the likeness is .7 or more and the height
.5 or more. The best pair is by E and e whole. A step is a step of the finished file; at a place the light is turned into steps by the straight line of its codes over the cube root of its light."""
import json
import shutil
import sys

import near
import rests
from lots import W, X, Y, THINGS, cv2, np, parts, windows
from rests import FLOOR, blur, calm, inner

LOCAL, ROW, OUT = near.LOCAL, W.pathlib.Path('G:/strehl-work/qf-n7/cubes'), W.HERE / 'line-1-1.json'
LIGHTS = [(1890, 3059), (1998, 2245), (2036, 3517), (2187, 2594), (2196, 3558), (2940, 2409), (3014, 2018), (3223, 1295), (3246, 2828), (3311, 2086), (3463, 2356), (4026, 4826), (4037, 5303), (4114, 4634),
          (4117, 5435), (4244, 4942), (4268, 5234), (4284, 5283), (4396, 5066), (4447, 2534), (4449, 4388), (4567, 4285), (5081, 5253), (5114, 5423)]       # the colour lane's table, by the file
lots, lot2, eye, eye2, eye3 = (json.loads(f.read_text('utf-8')) for f in (W.HERE / 'lots.json', near.OUT, LOCAL / 'pairs.json', LOCAL / 'pairs-2.json', LOCAL / 'pairs-3.json'))
if not eye2['calm places stand'] or not eye3['calm places stand'] or eye3['made to be replaced']:
    sys.exit('an eye leaves the calm places or a made address open')
shutil.rmtree(ROW, ignore_errors=True)
ROW.mkdir()


class Place:
    def __init__(self, p, size=None, pair=None):
        x, y, a, b = p['box']
        if size:                                                                # another box round the same middle
            x, y, a, b = x + a // 2 - size[0] // 2, y + b // 2 - size[1] // 2, *size
        self.p = {'window': p['window'], 'box': [x, y, a, b]}
        self.numbers, pair = windows[p['window']].numbers, pair or p.get('pair')
        self.pair = pair and tuple(self.numbers.index(v) for v in pair)
        self.at = [x + X, y + Y]

    def near(self, pair=None):
        i, j = pair or self.pair
        return np.array((self.cube[i] + self.cube[j]) / 2)

    @property
    def picture(self):
        x, y, a, b = self.p['box']
        return W.before(np.s_[y - near.R:y + b + near.R, x - near.R:x + a + near.R], parts)

    def rim(self, soft=4):
        """1 in the box grown by 3, falling to 0 over `soft` px."""
        i, j = (np.maximum(np.maximum(near.R - 3 - np.arange(n + 2 * near.R), np.arange(n + 2 * near.R) - near.R - n + 1 - 3), 0) for n in (self.p['box'][3], self.p['box'][2]))
        return np.float32(np.clip(1 - np.hypot(i[:, None], j[None]) / (soft + 1), 0, 1))[..., None]


def fill(places):
    by = {id(v.p): v for v in places}
    for p, cube, slopes in near.cubes([v.p for v in places], ROW):
        by[id(p)].cube, by[id(p)].slopes = cube, slopes
    print(len(places), 'places read', flush=True)


def told(p, picture, pair=None):
    """What the planes say of what `picture` has there and the pair has not."""
    pair = pair or p.pair
    N = p.near(pair)
    E, numbers = inner(calm(picture)) - inner(calm(N)), p.numbers
    stands = rests.height(rests.rest(E, rests.base(N)), inner(N), p.slopes)
    like, high, holds = rests.ask(p.cube, N, E, pair)
    k = int(like.argmax())
    wl, wh, _ = rests.ask(p.cube, N, E, pair, whole=True)
    tall = np.flatnonzero((wh >= rests.HIGH) & (wl > -1))
    best = int(tall[wl[tall].argmax()]) if len(tall) else int(wl.argmax())
    two = max((v for v in (best - 1, best + 1) if 0 <= v < len(wl) and v not in pair), key=lambda v: wl[v])
    some = [numbers[v] for v in np.flatnonzero(holds)]
    near3 = [v for v in some if min(abs(v - numbers[n]) for n in pair) <= 3]
    word = ('the sharp drawing is missing or weaker there; no light of another depth is seen' if stands < FLOOR else 'it is in the joined plane; whether a shot has it is not known' if near3
            else 'a light of another depth' if some else 'no plane holds it')
    return {'near pair': [numbers[v] for v in pair], 'the whole stands at, steps': round(rests.height(E, inner(N), p.slopes), 1), 'the rest stands at, steps': round(stands, 1), 'planes that hold the rest': some,
            'likeliest plane': numbers[k], 'its likeness': round(float(like[k]), 3), 'its height, times': round(float(high[k]), 2), 'best pair, whole': [numbers[best], numbers[two]],
            'best pair taken from all': not len(tall), 'likeness of the best pair, whole': [round(float(wl[v]), 3) for v in (best, two)], 'word': word}, k, E


held = lambda r: r['the rest stands at, steps'] >= FLOOR and bool(r['planes that hold the rest'])


def made(p, far, rng, half):
    """A case whose far plane is known: the mean of that plane and the next laid into the finished picture at the same address."""
    k, stands = far[int(rng.integers(len(far)))]
    N, picture = p.near(), p.picture
    laid = np.array((p.cube[k] + p.cube[k + 1]) / 2)
    laid = (laid + N) / 2 if half else laid
    new = picture + p.rim() * (laid - picture)
    r, best, _ = told(p, new)
    r |= {'at, file': p.at, 'size': p.p['box'][2:], 'cut from planes': [p.numbers[k], p.numbers[k + 1]], 'its rest there, steps': stands, 'laid': 'half' if half else 'whole', 'planes to draw from': len(far)}
    r |= {'held': held(r), 'named within 2': min(abs(best - k), abs(best - k - 1)) <= 2}
    print(r, flush=True)
    return r, p.rim() * (laid - N), new, best


things = {n: Place({'window': w, 'box': [a - X, c - Y, b - a + 1, e - c + 1]}, pair=eye[n]['pair']) for n, (w, a, b, c, e) in THINGS.items()}
for v in W.choose.AGAIN + W.choose.TOOTH:
    if not W.gone(v) and any(np.hypot(max(x - v[0], 0, v[0] - x - a), max(y - v[1], 0, v[1] - y - b)) < v[2] + 40 for x, y, a, b in (p.p['box'] for p in things.values())):
        sys.exit(f'a disc lies by a thing, and the light before the last row does not have it: {v}')
calm_places = {n: [Place(p) for p in v] for n, v in lots['calm'].items()}
tries, thread, square = [Place(v[0]) for v in lots['made']], Place(lots['thread'][0]), [Place(p) for p in lots['squares']]
beside = {lot: [(Place(p, pair=eye3['near'][f'{lot} {k}']['pair']), p) for k, p in enumerate(v['places']) if eye3['near'][f'{lot} {k}']['pair']] for lot, v in lot2.items()}
LOT = {'blocks': 'skin', 'ribs': 'skin', 'thread': 'skin', 'spot': 'spot'}
by_glint = {n: [Place(p, size=things[n].p['box'][2:], pair=[v.numbers[k] for k in v.pair]) for v, p in beside[lot]] for n, lot in LOT.items()}
lights = []
for x, y in LIGHTS:
    for n, w in windows.items():
        x0, y0 = w.where(0, 0)
        if min(x - X - x0, y - Y - y0, x0 + w.shape[1] - x + X, y0 + w.shape[0] - y + Y) > 40:
            lights.append(Place({'window': n, 'box': [x - X - 4, y - Y - 4, 9, 9]}))
            break
print('true lights in a window', len(lights), 'of', len(LIGHTS), flush=True)
fill([*things.values(), *(p for v in calm_places.values() for p in v), *tries, thread, *square, *(p for v in beside.values() for p, _ in v), *(p for v in by_glint.values() for p in v), *lights])

# ---- the made cases first
out, sheet, rng, changes = {'made': []}, [], np.random.default_rng([408, 8]), []
for k, (p, v) in enumerate(zip(tries, lots['made'])):
    r, change, new, best = made(p, [(p.numbers.index(a), b) for a, b in v[0]['far']], rng, k % 2 == 1)
    out['made'].append(r)
    changes.append(change)
p, picture = thread, thread.picture
k = p.pair[0] + 8 if p.pair[0] + 8 < len(p.cube) else p.pair[0] - 8
new = picture + p.rim() * (np.array(p.cube[k]) - picture)
r, best, _ = told(p, new)
out['dulled'] = r | {'at, file': p.at, 'plane laid': p.numbers[k], 'called missing or weaker': r['the rest stands at, steps'] < FLOOR}
print('dulled', out['dulled'], flush=True)
sheet.append((p, picture, new, best))
out['true lights'] = []
for p in lights:
    like, _, holds = rests.ask(p.cube, np.zeros_like(p.cube[0]), inner(calm(p.picture)), whole=True)
    out['true lights'].append([p.at[0] + 4, p.at[1] + 4, round(float(like.max()), 3), int(holds.sum())])
print('true lights held', sum(v[3] > 0 for v in out['true lights']), 'of', len(lights), flush=True)
elsewhere = []                                                                  # each difference at the middle of the next address, whose own pair stands there
for k, (p, change) in enumerate(zip(tries, changes)):
    n = tries[(k + 1) % 6]
    elsewhere.append((Place(n.p, size=p.p['box'][2:], pair=[n.numbers[v] for v in n.pair]), change))
fill([p for p, _ in elsewhere])
out['no plane holds'] = []
for p, change in elsewhere:
    r, _, _ = told(p, p.picture + change)
    out['no plane holds'].append(r | {'what': 'the difference of the address before', 'at, file': p.at, 'held': held(r)})
for p in square:
    picture, m = p.picture, np.zeros((*p.cube.shape[1:3], 1), np.float32)
    m[near.R:-near.R, near.R:-near.R] = 1
    r, _, _ = told(p, (np.cbrt(np.maximum(picture, 0)) + m * 25 / p.slopes) ** 3)
    out['no plane holds'].append(r | {'what': 'a block of 25 steps', 'at, file': p.at, 'held': held(r)})
for r in out['no plane holds']:
    print(r, flush=True)
bars = {'made: held': sum(r['held'] for r in out['made']), 'made: named within 2': sum(r['named within 2'] for r in out['made']), 'dulled: called missing or weaker': out['dulled']['called missing or weaker'],
        'true lights held': sum(v[3] > 0 for v in out['true lights']), 'no plane holds: called held': sum(r['held'] for r in out['no plane holds'])}
bars['1.1 stands'] = bars['made: held'] == 6 and bars['made: named within 2'] == 6 and bars['dulled: called missing or weaker'] and bars['true lights held'] >= 20 and bars['no plane holds: called held'] <= 1

# ---- the made cases beside glints: the first six places with a far plane, in turn from the two lots
out['made beside glints'], rng, turn = [], np.random.default_rng([411, 8]), [v[k] for k in range(10) for v in beside.values() if k < len(v)]
for p, _ in turn:
    far = rests.far(p.cube, p.pair, p.slopes)
    if far and len(out['made beside glints']) < 6:
        out['made beside glints'].append(made(p, far, rng, len(out['made beside glints']) % 2 == 1)[0])
enough = len(out['made beside glints']) == 6
bars |= {'places beside glints': {lot: len(v) for lot, v in beside.items()}, 'made beside glints': len(out['made beside glints']), 'of them held and named within 2': sum(r['held'] and r['named within 2'] for r in out['made beside glints'])}
out['bars'] = bars
print('BARS', bars, flush=True)

# ---- the five things
out['things'] = {}
sized = json.loads((LOCAL / 'depths.json').read_text('utf-8'))['streak']['has']['grown by 24']   # the plane of the shell's edge at the streak is that of the larger box, and so is the better of its neighbours
for n in ['streak', *LOT]:
    p, pairs, picture = things[n], [things[n].pair], things[n].picture
    if n == 'streak':
        k = p.numbers.index(82)
        pairs.append((k, max((k - 1, k + 1), key=lambda v: sized[v])))
    out['things'][n] = one = {'asked': []} | {k: lots['things'][n][k] for k in ('px from a glint', 'taken', 'within 20 px of a glint', 'as near to a glint as the thing')}
    differs = []
    for pair in pairs:
        r, best, E = told(p, picture, pair)
        N = p.near(pair)
        E = rests.rest(E, rests.base(N))
        differs.append(blur((np.cbrt(np.maximum(picture, 0)) - np.cbrt(np.maximum(N, 0))) * p.slopes, 1)[near.R - 6:near.R + p.p['box'][3] + 6, near.R - 6:near.R + p.p['box'][2] + 6])
        for what, places in (('calm places', calm_places[n]), ('places beside glints', by_glint.get(n, ()))):
            got = [rests.ask(v.cube, v.near(), E, v.pair) for v in places]
            if places:
                r[what] = {'asked': len(got), 'held': sum(bool(h.any()) for _, _, h in got), 'best likeness of each': sorted(round(float(a.max()), 2) for a, _, _ in got)}
        words = [r['word']]
        if r['the rest stands at, steps'] >= FLOOR:
            other = [p.numbers[v] for w in pairs if w != pair for v in w if p.numbers[v] in r['planes that hold the rest']]
            if other and words[0] == 'a light of another depth':
                words[0] = 'it is true drawing of the other depth'
            if n != 'streak' and (len(beside[LOT[n]]) < 7 or not enough):
                words.append('not known beside glints')
            elif words[0] != 'no plane holds it' and n != 'streak' and r['places beside glints']['held']:
                words.append('cannot tell: held by chance beside glints')
            elif words[0] == 'no plane holds it' and n != 'streak' and bars['of them held and named within 2'] < 5:
                words.append('none of the four shots on the cards has it')
            if r['calm places']['held'] > (0 if r['calm places']['asked'] < 20 else 1):
                words.append('cannot tell: held by chance at calm places')
        if not bars['1.1 stands']:
            words.append('not known: a bar of 1.1 is missed')
        r['word'], r['what the bars leave of it'] = words[0], words[-1]
        one['asked'].append(r)
        sheet.append((p, picture, N, best))
        print(n, r, flush=True)
    if len(pairs) > 1:                                                          # the px that differ from both depths by 12 steps or more in one colour, in the same sense
        a, b = differs
        one['px 12 steps or more from both pairs, same sense, box grown by 6'] = int((((a >= 12) & (b >= 12)) | ((a <= -12) & (b <= -12))).any(-1).sum())
        print(n, one['px 12 steps or more from both pairs, same sense, box grown by 6'], 'px stand off both pairs', flush=True)
OUT.write_text(rests.lines(json.dumps(out, indent=1, default=lambda v: v.item())) + '\n', 'utf-8', newline='\n')

rows = []                                                                       # for the author's eye: the picture; what it is held against; the likeliest plane; their difference, grey for nothing
for p, a, b, k in sheet:
    top = np.cbrt(np.quantile(a, .995))
    show = lambda v: np.clip(np.cbrt(np.maximum(v, 0)) / top, 0, 1)
    row = [np.uint8(255 * show(v[14:-14, 14:-14])) for v in (a, b, np.array(p.cube[k]))] + [np.uint8(np.clip(127 + 300 * (show(a) - show(b)), 0, 255))[14:-14, 14:-14]]
    rows.append(np.hstack([cv2.copyMakeBorder(cv2.resize(v, None, fx=5, fy=5, interpolation=cv2.INTER_NEAREST), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=(60, 60, 60)) for v in row]))
wide = max(r.shape[1] for r in rows)
cv2.imwrite(str(LOCAL / 'asked.png'), np.vstack([np.pad(r, ((0, 0), (0, wide - r.shape[1]), (0, 0))) for r in rows])[..., ::-1])

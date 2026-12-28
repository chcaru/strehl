"""Done-line 2: hairs planted as lost are named, and none is named once they are mended. python -B hairs.py scarab-2|dragonfly [seed]

The hairs are chosen and measured here by the light across a line. Nothing of the bench's own measure of drawing is used for that."""
from setup import *                                                             # noqa: F403
import pickle
import cv2
cv2.setNumThreads(8)
from bench.drawing import _band, _blur, _white

NAME = sys.argv[1]
SEED, WANT, LONG, APART = int((*sys.argv, 20261227)[2]), 24, 30, 80
w = opened({'scarab-2': SCARAB[1], 'dragonfly': 'dragonfly'}[NAME], 500)
lot = np.random.default_rng(SEED)
x0, y0 = w.where(0, 0)
CACHE = OUT / f'hairs-{NAME}.npz'
TURNS = np.arange(12) * np.pi / 12


def kernels():
    """The mean along a line of LONG px, 3 wide; and the same 2 wide, which moved by 5.5 px to each side is what the line stands beside."""
    i, j = np.indices((41, 41)) - 20
    for t in TURNS:
        along, across = j * np.cos(t) + i * np.sin(t), -j * np.sin(t) + i * np.cos(t)
        on = np.abs(along) <= LONG / 2
        parts = [(on & (np.abs(across) <= wide / 2)).astype(np.float32) for wide in (3, 2)]
        yield *[p / p.sum() for p in parts], np.float32([[1, 0, -5.5 * np.sin(t)], [0, 1, 5.5 * np.cos(t)]])


def lines():
    """For each px the height of the best line through it in any plane, over the noise of a px, its plane and its turn; and how much fine
    detail the most detailed plane has round it, over what noise alone gives."""
    best = np.full(w.shape, -np.inf, np.float32)
    plane, turn, busy = np.zeros(w.shape, np.int16), np.zeros(w.shape, np.int8), np.zeros(w.shape, np.float32)
    every = list(kernels())
    for k in range(0, len(w.numbers), 2):                                       # planes beside each other are nearly alike
        light, variance = w._both(k)
        g, noise = np.ascontiguousarray(light[..., 1]), np.sqrt(_blur(variance, 3.))
        np.maximum(busy, _blur(_band(g) ** 2, 6.) / (noise * _white()) ** 2, out=busy)
        for t, (mid, side, by) in enumerate(every):
            v = cv2.filter2D(g, -1, side)
            back = by * [[1, 1, -1], [1, 1, -1]]
            a, b = (cv2.warpAffine(v, np.float32(q), v.shape[::-1], borderMode=cv2.BORDER_REPLICATE) for q in (by, back))
            h = (cv2.filter2D(g, -1, mid) - np.maximum(a, b)) / noise
            m = h > best
            best[m], plane[m], turn[m] = h[m], k, t
    return best, plane, turn, busy


def across(g, i, j, t):
    """The height of a line in one picture: along it 31 points, over the higher of its two sides; and whether its thirds all stand."""
    along, s = np.meshgrid(np.arange(-15, 16), np.arange(-7, 8), indexing='ij')
    v = cv2.remap(np.ascontiguousarray(g, np.float32), (j + along * np.cos(t) - s * np.sin(t)).astype(np.float32),
                  (i + along * np.sin(t) + s * np.cos(t)).astype(np.float32), cv2.INTER_LINEAR)
    height = lambda p: p[6:9].max() - max(p[:3].mean(), p[12:].mean())
    p = v.mean(0)
    full = p[4:11] - max(p[:3].mean(), p[12:].mean()) > height(p) / 2
    return float(height(p)), min(height(q.mean(0)) for q in np.array_split(v, 3)), int(full.sum())


def near_line(i, j, t):
    """[i, j] of the px within 4 of the line."""
    p, q = np.indices(w.shape, sparse=True)
    a, c = (q - j) * np.cos(t) + (p - i) * np.sin(t), -(q - j) * np.sin(t) + (p - i) * np.cos(t)
    return np.hypot(np.maximum(np.abs(a) - LONG / 2, 0), c) <= 4


def plant(light, least, i, j, t, way, top):
    """A copy of the merge without this line: the least of all planes, or its own light smoothed until the line has gone."""
    m = near_line(i, j, t)
    if way == 0:
        return m, least[m]
    for s in (3, 4, 6, 8, 12, 16):
        cut = np.s_[max(i - 80, 0):i + 80, max(j - 80, 0):j + 80]
        soft = np.stack([_blur(light[cut][..., c], s) for c in range(3)], 2)
        out = light.copy()[cut]
        out[m[cut]] = soft[m[cut]]
        if across(out[..., 1], i - cut[0].start, j - cut[1].start, t)[0] < .1 * top:
            break
    return m, soft[m[cut]]


if CACHE.exists():
    z = dict(np.load(CACHE))
else:
    z = dict(zip(('best', 'plane', 'turn', 'busy'), lines()))
    z['least'] = np.min([w.planes[0]], 0)
    for k in range(1, len(w.numbers)):
        np.minimum(z['least'], w.planes[k], out=z['least'])
    with card('hairs of ' + NAME):
        z['today'] = fold(w, filled_by=w.build).light
    np.savez(CACHE, **z)
today, least = z['today'], z['least']


def far_enough(i, j, some):
    return 20 <= i < w.shape[0] - 20 and 20 <= j < w.shape[1] - 20 and all(np.hypot(i - p, j - q) >= APART for p, q, *_ in some)


hairs, put, tried, void = [], today.copy(), 0, 0
CHOSEN = OUT / f'chosen-{NAME}-{SEED}.pickle'
for q in [] if CHOSEN.exists() else lot.permutation(np.flatnonzero(z['best'] >= 6)):
    i, j = (int(v) for v in np.unravel_index(q, w.shape))
    if len(hairs) == WANT:
        break
    if not far_enough(i, j, hairs):
        continue
    t, k = TURNS[z['turn'][i, j]], int(z['plane'][i, j])
    light, variance = w._both(k)
    top, third, wide = across(light[..., 1], i, j, t)
    noise = float(np.sqrt(np.median(variance[i - 8:i + 9, j - 8:j + 9])))
    if top < 6 * noise or third < top / 2 or wide > 5 or across(today[..., 1], i, j, t)[0] < .8 * top:
        continue
    tried += 1
    way = len(hairs) % 2
    m, v = plant(today, least, i, j, t, way, top)
    trial = today[..., 1].copy()
    trial[m] = v[:, 1]
    if across(trial, i, j, t)[0] >= .5 * top:
        void += 1
        continue
    put[m] = v
    hairs.append((i, j, t, k, way, top / noise))
shams, sham = [], today.copy()
EMPTY = next(v for v in (1.5, 2, 2.5, 3, 4) if v == 4 or np.count_nonzero((z['busy'] < v) & (cv2.dilate(z['best'], np.ones((21, 21))) < 2.5)) > 20000)
for q in [] if CHOSEN.exists() else lot.permutation(np.flatnonzero((z['busy'] < EMPTY) & (cv2.dilate(z['best'], np.ones((21, 21))) < 2.5))):
    i, j = (int(v) for v in np.unravel_index(q, w.shape))
    if len(shams) == WANT:
        break
    if far_enough(i, j, shams):
        t = float(lot.uniform(0, np.pi))
        m, v = plant(today, least, i, j, t, len(shams) % 2, 0)
        sham[m] = v
        shams.append((i, j, t))
if CHOSEN.exists():
    hairs, put, tried, void, shams, sham = pickle.loads(CHOSEN.read_bytes())
CHOSEN.write_bytes(pickle.dumps((hairs, put, tried, void, shams, sham), protocol=5))
print(f'{NAME}: {len(hairs)} hairs planted, seed {SEED}, of {tried} that fit the rule; {void} plants left the line and do not count; '
      f'{len(shams)} shams, where fine detail in the busiest plane has under {EMPTY} times the power of noise. A hair stands over its sides by {min(h[5] for h in hairs):.1f} to {max(h[5] for h in hairs):.1f} times the noise', flush=True)


def named(found, some):
    out = []
    for i, j, t, *_ in some:
        s = np.arange(-15, 16)
        px, py = x0 + j + s * np.cos(t), y0 + i + s * np.sin(t)
        over = np.array([np.hypot(px - p[0], py - p[1]) <= p[2] for p in found] or [np.zeros(31, bool)])
        out.append(bool(over[:, 15].any() or over.any(0).mean() >= .5))
    return np.array(out)


def fresh(found, before):
    """Places of `found` that touch no place of `before`."""
    return [p for p in found if not any(np.hypot(p[0] - q[0], p[1] - q[1]) < p[2] + q[2] for q in before)]


NETS = OUT / f'nets-{NAME}-16.pickle'                                              # what the planes draw, read once: 3 minutes
if NETS.exists():
    w.__dict__.setdefault('_measured', {})['nets', 16] = pickle.loads(NETS.read_bytes())
ask = lambda merge: lost(w, at='grid', master=merge, most=None)
real = ask(today)
if not NETS.exists():
    NETS.write_bytes(pickle.dumps(w._measured['nets', 16], protocol=5))
print('before the planting:', real)
print(f'  must be 0: hairs named {named(real, hairs).sum()} of {len(hairs)}', flush=True)
s = ask(sham)
print(f'  must be at most 1: shams named {(named(s, shams) & ~named(real, shams)).sum()} of {len(shams)}', flush=True)
found = ask(put)
yes = named(found, hairs)
print(f'(a) planted hairs named: {yes.sum()} of {len(hairs)}; {len(found)} places in all', flush=True)
for h, y in zip(hairs, yes):
    if not y:
        print('   not named:', w.where(h[0], h[1]), 'plane', w.numbers[h[3]], 'way', h[4], f'{h[5]:.1f} noise')
# Only what the planting took is mended here: the places that touch a hair. All of them are mended at the end.
with card('mend of ' + NAME, 14):
    a = fold(w, inside=found, into=put, filled_by=w.build)
    wrong = [(x, y, r, w.numbers[min(max(w.numbers.index(p) + (12 if w.numbers.index(p) + 14 < len(w.numbers) else -12), 0), len(w.numbers) - 1)]) for x, y, r, p in found.inside]
    b = fold(w, inside=wrong, into=put, filled_by=w.build)
after, off = ask(a), ask(b)
print(f'  must be 20 or more: named after a mend with planes 12 away {named(off, hairs).sum()} of {len(hairs)}', flush=True)
print(f'(b) named after the mend: {named(after, hairs).sum()} of {len(hairs)}; {len(after)} places in all')
for h, y in zip(hairs, named(after, hairs)):
    if y:
        print('   still named:', w.where(h[0], h[1]), 'plane', w.numbers[h[3]], [p for p in after if named([p], [h])[0]])
print(f'(c) places on the mended merge that were not named before the planting: {len(fresh(after, real))}', fresh(after, real)[:12])
held = [across(a.light[..., 1], h[0], h[1], h[2])[0] / across(w.planes[h[3]][..., 1], h[0], h[1], h[2])[0] for h in hairs]
print(f'the height of the hairs after the mend, over that in the shot: {min(held):.2f} to {max(held):.2f}, the middle one {np.median(held):.2f}')
print(f'told besides: {len(real)} places are named on the real merge; {len(after)} are left when all are mended, in {len({n.planes for n in a.near})} merges')
np.savez(OUT / f'mended-{NAME}-{SEED}.npz', put=put, mended=a.light, laid=a.laid)

"""Part 3: an edge or a tint that no shot has. Line 0: do the measures find the faults that eyes confirmed, and faults that are laid in? Lines: pass-lines-3.md. No fold.

    python -B faults.py planes    what the ten planes round the sharp one allow, over the part; and is arm 1 the whole render's merge round row 1
    python -B faults.py file      the four rows and the ten places by lot, in the finished second-read file against the two finished shots
    python -B faults.py plants    the made faults in arm 1, and the two inputs that must stay silent

It writes into this lane's scratch alone."""
import sys

import floor as F                                                               # first: the guard of memory, the scratch folders and the look for a flag
import cv2
import numpy as np

AT, SIDE, N, OUT = F.AT, F.SIDE, F.N, F.MINE / 'p3'
KEPT = F.pathlib.Path('G:/strehl-work/qf-mends2/edges-whole-2')
FILES = {'second': 'G:/strehl-work/finals-2026-12-26-second-read/sternocera-b-deep.tiff', 'chosen': 'G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff'}
ROWS = {'1': (5274, 3954, 'pink'), '3': (4539, 3147, 'edge'), '5': (3644, 3802, 'edge'), '6': (3618, 3520, 'edge')}
LOTS = [F.PLACES[n] for n in F.BY_LOT]
BEFORE, AFTER = 4, 5                                                            # planes round the first of the sharp pair
STEEP, TENTH, PX, LONG, REACH, ROUND = .02, .1, 60, 12, 30, 60                  # a slope over the light; a hue; a piece; a line; how near a row; a disc by lot
DN, STEPS = (4., 2., 1.), (12., 6., 3.)                                         # the least light, what is added before the logarithm, the least green that would mend it: in the merge and in finished px
KINDS = 'edge', 'pink', 'greenish'
blur = lambda v, s: cv2.GaussianBlur(np.ascontiguousarray(v, np.float32), (0, 0), s)


def steep(green):
    v = blur(green, 1.5)
    return np.hypot(cv2.Sobel(v, cv2.CV_32F, 1, 0, ksize=1), cv2.Sobel(v, cv2.CV_32F, 0, 1, ksize=1)) / 2


def hue(v, added):
    r, q, b = np.moveaxis(np.maximum(blur(v, 2.), 0), -1, 0)
    return np.log((q + added) / ((r + b) / 2 + added)), q, (r + b) / 2


class Allowed:
    """What the shots allow: the greatest slope within 2 px, and the least and the greatest hue."""

    def __init__(self, shape):
        self.top, self.low, self.high = np.zeros(shape, np.float32), np.full(shape, np.inf, np.float32), np.full(shape, -np.inf, np.float32)

    def see(self, v, added, where=True):
        near = cv2.dilate(np.float32(steep(v[..., 1])), np.ones((5, 5), np.uint8))
        h = hue(v, added)[0]
        np.maximum(self.top, near, out=self.top, where=where), np.minimum(self.low, h, out=self.low, where=where), np.maximum(self.high, h, out=self.high, where=where)

    def cut(self, s):
        out = Allowed((1, 1))
        out.top, out.low, out.high = self.top[s], self.low[s], self.high[s]
        return out


def pieces(on, line=False):
    """The joined px that are a piece, numbered, and how many px each has."""
    n, of, stats, _ = cv2.connectedComponentsWithStats(np.uint8(on), connectivity=8)
    ok = (np.maximum(stats[:, 2], stats[:, 3]) >= LONG) if line else (stats[:, 4] >= PX)
    ok[0] = False
    return np.where(ok[of], of, 0), stats[:, 4]


def faults(v, may, units=DN):
    """{kind: (map of its pieces, their px)}"""
    least, added, green = units
    over = (steep(v[..., 1]) - may.top) / np.maximum(blur(v[..., 1], 6.), least)
    h, q, rb = hue(v, added)
    want = lambda to: (rb + added) * np.exp(to) - added - q
    return {'edge': pieces(over > STEEP, True), 'pink': pieces((h < may.low - TENTH) & (want(may.low) > green)), 'greenish': pieces((h > may.high + TENTH) & (-want(may.high) > green))}


def near(found, x, y, r):
    """The px of the greatest piece that comes within r px of a place, for each kind; and how many pieces."""
    i, j = np.mgrid[:found['edge'][0].shape[0], :found['edge'][0].shape[1]]
    on, out = np.hypot(i - y, j - x) <= r, {}
    for k, (m, size) in found.items():
        some = np.unique(m[on])
        some = some[some > 0]
        out[k] = (int(size[some].max()) if len(some) else 0, len(some))
    return out


def new(a, b):
    """The pieces of a, by kind, where b has under half as many px of that kind within 5 px of them"""
    out = {}
    for k in KINDS:
        m, size = a[k]
        other = b[k][0] > 0
        out[k] = 0
        for n in np.unique(m[m > 0]):
            i, j = np.nonzero(m == n)
            s = np.s_[max(i.min() - 5, 0):i.max() + 6, max(j.min() - 5, 0):j.max() + 6]
            out[k] += int((other[s] & (cv2.dilate(np.uint8(m[s] == n), np.ones((11, 11), np.uint8)) > 0)).sum() < size[n] / 2)
    return out


def planes():
    w, d = F.opened(), np.load(KEPT / 'rim-depth.npy').astype(int)
    may, pair = Allowed((SIDE, SIDE)), np.zeros((SIDE, SIDE, 3), np.float32)
    for k in range(N):
        here = (d >= k - AFTER) & (d <= k + BEFORE)
        if not here.any():
            continue
        v = np.ascontiguousarray(w.planes[k], np.float32)
        may.see(v, DN[1], here)
        pair += v * ((d == k) | (d + 1 == k))[..., None] / 2
    np.savez(OUT / 'allowed.npz', top=may.top, low=may.low, high=may.high)
    np.save(OUT / 'pair.npy', pair)
    with np.load(F.FOLDS / 'arm-1.npz') as z:
        x, y = (a - b for a, b in zip(ROWS['1'][:2], AT))
        s = np.s_[y - 40:y + 40, x - 40:x + 40]
        off = np.abs(z['light'][s] - np.asarray(w.whole[s], np.float32))
    print('ROW 1 and the cut: arm 1 against the whole render\'s own merge within 40 px: DN at 50, 99, 100 in 100', np.percentile(off, (50, 99, 100)).round(4).tolist(), 'as asked' if np.percentile(off, 99) <= .5 else 'IN DOUBT')


def finished(name):
    """The part of a finished file, by rows, in steps of the picture"""
    import tifffile
    with tifffile.TiffFile(FILES[name]) as t:
        p = t.pages[0]
        assert p.is_memmappable
        a = np.memmap(FILES[name], p.dtype.newbyteorder(t.byteorder), 'r', p.dataoffsets[0], p.shape)
        return np.asarray(a[AT[1]:AT[1] + SIDE, AT[0]:AT[0] + SIDE, :3], np.float32) / 257


def file():
    may = Allowed((SIDE, SIDE))
    for n in ('one', 'two'):
        may.see(np.asarray(np.load(KEPT / f'rim-shot-{n}.npy', mmap_mode='r'), np.float32) / 257, STEPS[1])
    np.savez(OUT / 'allowed-finished.npz', top=may.top, low=may.low, high=may.high)
    for name in FILES:
        found = faults(finished(name), may, STEPS)
        print(f'\n{name}: pieces over the part', {k: len(np.unique(m)) - 1 for k, (m, _) in found.items()})
        for r, (x, y, kind) in ROWS.items():
            got = near(found, x - AT[0], y - AT[1], REACH)
            print(f'   row {r} {x},{y}, asked for {kind}: the greatest piece and how many', got, ('FOUND' if got[kind][0] else 'BLIND') if name == 'second' else '')
        many = {k: 0 for k in KINDS}
        for x, y in LOTS:
            got = near(found, x - AT[0], y - AT[1], ROUND)
            print(f'   by lot {x},{y}', got)
            for k in KINDS:
                many[k] += got[k][1] > 0
        print('   by lot, places named', many, 'edge', 'as asked' if many['edge'] <= 2 else 'TOO MANY', '; tint', 'as asked' if max(many['pink'], many['greenish']) <= 2 else 'TOO MANY')


def shape(kind, sign, times):
    """A made fault of 80 px a side: what each colour is multiplied by."""
    i, j = np.mgrid[-40:40, -40:40] + .5
    r = np.hypot(i, j)
    disc = lambda q, soft: np.clip((q - r) / soft + .5, 0, 1)
    m = {'round': disc(12, 1.5), 'ring': disc(12, 1.5) - disc(6, 1.5)}.get(kind, disc(10, 1.5))
    return 1 + m[..., None] * sign * times / 6 * (np.float32((0, 1, 0)) if kind in ('pink', 'greenish') else 1)


def plants():
    with np.load(OUT / 'allowed.npz') as z:
        may = Allowed((1, 1))
        may.top, may.low, may.high = z['top'], z['low'], z['high']
    with np.load(F.FOLDS / 'arm-1.npz') as z:
        light = z['light']
    base, pair = faults(light, may), np.load(OUT / 'pair.npy')
    print('pieces over the part: arm 1', {k: len(np.unique(m)) - 1 for k, (m, _) in base.items()})
    got = {k: len(np.unique(m)) - 1 for k, (m, _) in faults(pair, may).items()}
    print('MUST STAY SILENT: the mean of the pair', got)
    lot = np.random.default_rng(301)
    model = np.array(np.load(F.OUT / 'crops.npz')['noise'])[0]
    grain = lot.normal(0, 1, light.shape).astype(np.float32) * np.sqrt(model[0] + model[1] * np.maximum(light, 0), dtype=np.float32) / 3
    also = new(faults(light + grain, may), base)
    del grain
    print('MUST STAY SILENT: arm 1 with a third of one shot\'s grain, new pieces', also)
    broad, glint = blur(light[..., 1], 6.), np.uint8(light.max(-1) > .3 * F.np.float32(14848))
    rows = np.array([broad[y - AT[1], x - AT[0]] for x, y, _ in ROWS.values()])
    like = np.zeros(broad.shape, bool)
    for v in rows:
        like |= (broad >= v * 2 / 3) & (broad <= v * 4 / 3)
    away = cv2.distanceTransform(1 - glint, cv2.DIST_L2, 5)
    print('light at the four rows, green DN', rows.round(1).tolist(), '; share of the part that is like it', round(float(like.mean()), 3))
    like[:100] = like[-100:] = like[:, :100] = like[:, -100:] = False
    lot, told = np.random.default_rng(311), {}
    for kind in ('round', 'ring', 'pink', 'greenish'):
        spots = []
        for side in (away <= 60, away > 60):
            i, j = np.nonzero(like & side & (away > 14))
            many = 0
            for q in lot.permutation(len(i)):
                if all(np.hypot(i[q] - a, j[q] - b) > 90 for a, b in spots):
                    spots.append((int(i[q]), int(j[q])))
                    many += 1
                if many == 10:
                    break
        want = kind if kind in KINDS else 'edge'
        for times in (1., .5):
            hits, others = [], 0
            for n, (y, x) in enumerate(spots):
                s = np.s_[y - 100:y + 100, x - 100:x + 100]
                v = light[s].copy()
                was = near(faults(v, may.cut(s)), 100, 100, REACH)
                v[60:140, 60:140] *= np.float32(shape(kind, {'pink': -1, 'greenish': 1}.get(kind, 1 if n % 2 else -1), times))
                now = near(faults(v, may.cut(s)), 100, 100, REACH)
                more = {k: now[k][0] > 0 and was[k][0] < now[k][0] / 2 for k in KINDS}
                hits.append(more[want])
                others += any(more[k] for k in KINDS if k != want)
            told[kind, times] = sum(hits)
            print(f'PLANTED {kind}, {"whole" if times == 1 else "half"} strength: found {sum(hits)} of {len(spots)}, near a glint {sum(hits[:10])} of 10; named as another kind {others}', '' if times < 1 else 'as asked' if sum(hits) >= 18 else 'MISSED', flush=True)
    silent = {k: max(got[k], also[k]) <= 2 for k in KINDS}
    print('\nedge', 'STANDS' if silent['edge'] and min(told['round', 1.], told['ring', 1.]) >= 18 else 'IS DROPPED', '; pink', 'STANDS' if silent['pink'] and told['pink', 1.] >= 18 else 'IS DROPPED', '; greenish', 'STANDS' if silent['greenish'] and told['greenish', 1.] >= 18 else 'IS DROPPED')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    {'planes': planes, 'file': file, 'plants': plants}[sys.argv[1]]()

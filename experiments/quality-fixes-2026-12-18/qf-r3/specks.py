"""Lines 1.1, 1.2 and 1.4: small lights that are in both sharp shots, and what is left of them at each step.

    python -B specks.py pairs one | two     the two sharp planes of every tile of 40 px, by the closed lane's rule
    python -B specks.py find one | two      all specks, their heights in every state, and the inputs that must fail
    python -B specks.py plant               60 specks laid into both shots and 20 into one alone (seeds 501, 502)
    python -B specks.py wide one | two      the lights that `find` refuses for their width alone (the four further cards)
    python -B specks.py quiet            line 1.4: the same specks without the look's blur at dark skin
    python -B specks.py told                the bars of 1.1, then the counts of 1.2

A state's height is read at the speck's place, in the colour where the first shot has it highest. All after the look.
Kept in the lane's scratch: pairs-NAME.npz, specks-NAME.json, plant.json."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import states as t
from states import cv2, np, s

T, MARGIN, READ = 40, 18, 43                                                    # a tile; px round it for ring and shift; px that the look reads
FLOOR, SECOND, WIDE, NEAR, AWAY = 30, 10, 7, 1.5, 24
SHIFTS = ((9, 0), (-9, 0), (0, 9), (0, -9))
yy, xx = np.mgrid[-7:8, -7:8]
RING = np.argwhere((np.hypot(yy, xx) >= 4) & (np.hypot(yy, xx) <= 7))
N = T + 2 * MARGIN


def heights(v):
    """Of a picture in steps: the light after a blur of .7 px less the middle of the ring 4 to 7 px off."""
    b = cv2.GaussianBlur(np.float32(v), (0, 0), .7)
    p = np.pad(b, ((7, 7), (7, 7), (0, 0)), 'reflect')
    h, w = b.shape[:2]
    return b - np.median(np.stack([p[a:a + h, c:c + w] for a, c in RING]), 0)


def tops(h, floor=FLOOR, second=SECOND, rim=9, wide=False):
    """wide=True: of any width, and the width with each. Otherwise [row, column, height, colour] of the tops that stand `floor` or more, `second` or more in a second colour, and are at most 7 px wide at half height."""
    best = h.max(-1)
    top = (best >= floor) & (best == cv2.dilate(best, np.ones((3, 3), np.uint8))) & (np.sort(h, -1)[..., 1] >= second)
    out = []
    for i, j in np.argwhere(top):
        if min(i, j) < rim or i >= h.shape[0] - rim or j >= h.shape[1] - rim:
            continue
        q = int(h[i, j].argmax())
        _, lab = cv2.connectedComponents(np.uint8(h[i - 6:i + 7, j - 6:j + 7, q] >= h[i, j, q] / 2))
        on = np.argwhere(lab == lab[6, 6])
        across = int(np.ptp(on, 0).max() + 1)
        if wide or across <= WIDE:
            out.append((int(i), int(j), float(best[i, j]), q) + ((across,) if wide else ()))
    return out


def couples(A, B, shift=(0, 0)):
    """Each top of A with the nearest free one of B, at most 1.5 px apart."""
    out, free = [], list(B)
    for a in A:
        d = [np.hypot(a[0] - b[0] - shift[0], a[1] - b[1] - shift[1]) for b in free]
        if d and min(d) <= NEAR:
            out.append((a, free.pop(int(np.argmin(d)))))
    return out


at = lambda h, i, j, q: float(h[i - 1:i + 2, j - 1:j + 2, q].max())
core = lambda some: [p for p in some if MARGIN <= p[0] < MARGIN + T and MARGIN <= p[1] < MARGIN + T]


class Tile:
    """The square of a tile that the look reads: rows and columns of the upright merge from (y, x) on, N px a side."""
    def __init__(self, x, y):
        self.x, self.y = x - MARGIN, y - MARGIN
        self.c = np.s_[self.y - READ:self.y + N + READ, self.x - READ:self.x + N + READ]

    def of(self, v, x0=0, y0=0):
        return np.array(v[self.c[0].start - y0:self.c[0].stop - y0, self.c[1].start - x0:self.c[1].stop - x0], np.float32)

    def look(self, v, quiet=True):
        """In steps of 255. As `through` of the closed lane, which reads 33 px more round it than the look asks for."""
        M = s.look.Master.__new__(s.look.Master)
        M.K, M.fields, (M.H, M.W) = 1., {s.finals.A['wide']: WIDE_FIELD}, s.alpha.shape
        i, j = self.c[0].start, self.c[1].start
        M.v, M.a = s.At(np.float32(v), i, j), s.At(np.array(s.alpha[self.c]), i, j)
        p = s.finals.A if quiet else s.finals.A | {'quiet': 0.}
        return np.float32((M.window(self.y, self.y + N, self.x, self.x + N, p) * 65535 + .5).astype(np.uint16)) / 257


WIDE_FIELD = np.load(s.KEPT / 'wide-90.npy')


def tiles(name):
    base, (x0, y0) = s.bases[name]
    r = MARGIN + READ
    return [(x, y) for y in range(y0 + r, y0 + base.shape[0] - r - T, T) for x in range(x0 + r, x0 + base.shape[1] - r - T, T)]


def pairs(name):
    d = s.d
    w = s.windows[name]
    (x0, y0), some = w.where(0, 0), tiles(name)
    some = [q for q in some if np.asarray(s.alpha[q[1] - 14:q[1] + 54, q[0] - 14:q[0] + 54]).min() >= 128]
    m = np.float32(np.asarray(s.alpha[y0:y0 + w.shape[0], x0:x0 + w.shape[1]]) >= 128)
    has = np.zeros((2, len(some), len(w.numbers)))
    X, Y = np.array(some).T - np.array([[x0], [y0]])
    for k in range(len(w.numbers)):
        v = cv2.integral(np.float32(d._finest(d.root(w.planes[k][..., 1]))) ** 2 * m, sdepth=cv2.CV_64F)
        for q, r in enumerate((10, 34)):
            a, b, c, e = Y + 20 - r, Y + 20 + r, X + 20 - r, X + 20 + r
            has[q, :, k] = v[b, e] - v[a, e] - v[b, c] + v[a, c]
    pair, n = [], w.numbers
    for small, large in zip(*has):
        a, b = d.voice(small, n)[0], d.voice(large, n)[0]
        if a is None or b is None or abs(a - b) > 5 or not 2 <= n.index(b) <= len(n) - 3:
            pair.append(-1)
            continue
        k = n.index(b)
        pair.append(min(k, max((k - 1, k + 1), key=lambda q: large[q])))         # the first of the two, as a place in w.numbers
    np.savez(t.LOCAL / f'pairs-{name}.npz', at=np.array(some), first=np.array(pair))
    print(name, 'tiles off the black ground', len(some), 'with a pair', int((np.array(pair) >= 0).sum()), 'passed over', int((np.array(pair) < 0).sum()), flush=True)


def noise(w, k):
    """The variance of one site of plane k at no light, and for each count more: as bench's replay takes it from the window."""
    data = w._read(k)
    light, var = np.maximum(.5 * (data[1] + data[2]), 0)[::5, ::5].ravel(), data[-1][::5, ::5].ravel()
    order = light.argsort()
    n = len(order) // 5
    dim, low, lit, high = (np.median(a[p]) for p in (order[:n], order[-n:]) for a in (light, var))
    slope = max((high - low) / max(lit - dim, 1e-6), 0)
    return max(2 * (low - slope * dim), 0), 2 * slope


class Planes:
    """The last few planes of a window, in the camera's colours."""
    def __init__(self, w, n=4):
        self.w, self.n, self.kept = w, n, {}

    def __getitem__(self, k):
        if k not in self.kept:
            while len(self.kept) >= self.n:
                self.kept.pop(min(self.kept))
            self.kept[k] = np.float32(self.w.planes[k])
        return self.kept[k]


def in_order(name):
    f = np.load(t.LOCAL / f'pairs-{name}.npz')
    return sorted((int(k), int(x), int(y)) for (x, y), k in zip(f['at'], f['first']) if k >= 0)


def find(name):
    import lots
    g, w = lots.grounds[name], s.windows[name]
    (x0, y0), (base, (bx, by)) = w.where(0, 0), s.bases[name]
    share = np.asarray(t.both.glints(t.both.opened(name)))
    planes, told, specks, some = Planes(w), {'tiles': 0, 'shifted': 0., 'grain': 0, 'true': 0}, [], in_order(name)
    grains = {}

    def one(q):
        k, x, y = q
        c = Tile(x, y)
        P = {n: c.of(planes.kept[k + n], x0, y0) for n in (-1, 0, 1, 2)}
        L = {n: v @ s.matrix for n, v in P.items()}
        h = {n: heights(c.look(L[n])) for n in (0, 1)}
        A, B = (tops(h[n]) for n in (0, 1))
        found = couples(core(A), B)
        shifted = np.mean([len(couples(core(A), B, d)) for d in SHIFTS])
        rng, calm = np.random.default_rng([501, x, y]), cv2.GaussianBlur((P[0] + P[1]) / 2, (0, 0), 3)
        dark, slope = grains[k]
        spread = np.sqrt((dark + slope * np.maximum(calm, 0)) / np.float32([1, 2, 1]))
        G = [tops(heights(c.look((calm + spread * rng.standard_normal(calm.shape, np.float32)) @ s.matrix))) for _ in range(2)]
        grain = len(couples(core(G[0]), G[1]))
        out = []
        if found:
            S = {'beside, before': L[-1], 'beside, after': L[2], 'bare': c.of(base, bx, by) @ s.matrix, 'restored': c.of(s.mix),
                 'mean of the two beside': (L[-1] + L[2]) / 2, 'shots blurred by 2 px': cv2.GaussianBlur((L[0] + L[1]) / 2, (0, 0), 2)}
            H = {n: heights(c.look(v)) for n, v in S.items()}
            H['file'] = heights(np.float32(s.file[c.y + t.Y:c.y + t.Y + N, c.x:c.x + N]) / 257)
            H |= {f'{n}, no blur': heights(c.look(v, quiet=False)) for n, v in (('shot 1', L[0]), ('shot 2', L[1]), ('restored', S['restored']))}
            for a, b in found:
                i, j = a[0] + c.y, a[1] + c.x                                   # of the upright merge
                m = np.s_[i - y0, j - x0]
                if g['busy'][m] < AWAY or g['black'][i - y0 - 7:i - y0 + 8, j - x0 - 7:j - x0 + 8].any():
                    continue
                out.append({'window': name, 'at': [j + t.X, i + t.Y], 'pair': [w.numbers[k], w.numbers[k + 1]], 'colour': a[3], 'shots': [round(a[2], 1), round(at(h[1], b[0], b[1], a[3]), 1)],
                            'glint, px': round(float(g['glint'][m]), 1), 'one exposure': round(float(share[i - by - 3:i - by + 4, j - bx - 3:j - bx + 4].max()), 2), 'light': round(float(g['light'][m]), 5),
                            **{n: round(at(v, *(b if n.startswith('shot 2') else a)[:2], a[3]), 1) for n, v in H.items()}})      # a shot is read at its own top
        return len(found), shifted, grain, out

    with ThreadPoolExecutor(6) as ex:
        for k in sorted({q[0] for q in some}):
            for n in (-1, 0, 1, 2):
                planes[k + n]
            grains[k] = noise(w, k)
            for n, shifted, grain, out in ex.map(one, [q for q in some if q[0] == k]):
                told['tiles'] += 1
                told['true'] += n
                told['shifted'] += shifted
                told['grain'] += grain
                specks += out
    (t.LOCAL / f'specks-{name}.json').write_text(json.dumps({'told': told, 'specks': specks}), 'utf-8')
    print(name, told, 'specks away from hands\' work and black ground', len(specks), flush=True)


def wide(name):
    """The four further cards: lights that `find` refuses for their width alone in one shot or both, of which the file keeps under a quarter. Only how many there are is told."""
    import lots
    g, w = lots.grounds[name], s.windows[name]
    (x0, y0), planes, out, all_ = w.where(0, 0), Planes(w), [], 0
    for k, x, y in in_order(name):
        c = Tile(x, y)
        L = {n: c.of(planes[k + n], x0, y0) @ s.matrix for n in (-1, 0, 1, 2)}
        h = {n: heights(c.look(L[n])) for n in (0, 1)}
        some = [(a, b) for a, b in couples(core(tops(h[0], wide=True)), tops(h[1], wide=True)) if max(a[4], b[4]) > WIDE]
        if not some:
            continue
        H = {n: heights(c.look(L[n])) for n in (-1, 2)} | {'file': heights(np.float32(s.file[c.y + t.Y:c.y + t.Y + N, c.x:c.x + N]) / 257)}
        for a, b in some:
            i, j, low = a[0] + c.y, a[1] + c.x, min(a[2], b[2])
            if g['busy'][i - y0, j - x0] < AWAY or g['black'][i - y0 - 7:i - y0 + 8, j - x0 - 7:j - x0 + 8].any():
                continue
            left = {n: at(v, a[0], a[1], a[3]) for n, v in H.items()}
            if max(left[-1], left[2]) >= low / 2:
                all_ += 1
                if left['file'] < low / 4:
                    out.append({'window': name, 'at': [j + t.X, i + t.Y], 'pair': [w.numbers[k], w.numbers[k + 1]], 'colour': a[3], 'shots': [round(a[2], 1), round(b[2], 1)], 'file': round(left['file'], 1), 'across': [a[4], b[4]]})
    (t.LOCAL / f'specks-wide-{name}.json').write_text(json.dumps(out), 'utf-8')
    print(name, 'refused for their width alone', all_, 'of them with under a quarter left in the file', len(out), flush=True)


def plant():
    """Round spots laid into the light of the shots, as high as asked after the look, where no speck was found within 12 px."""
    out, lot = [], {}
    for name in s.windows:
        f = json.loads((t.LOCAL / f'specks-{name}.json').read_text('utf-8'))
        lot[name] = [(name, *q) for q in in_order(name)], np.array([p['at'] for p in f['specks']]) - (t.X, t.Y)
    for seed, count, both in ((501, 60, True), (502, 20, False)):
        rng, all_ = np.random.default_rng(seed), [q for v, _ in lot.values() for q in v]
        got = 0
        for n in rng.permutation(len(all_)):
            name, k, x, y = all_[n]
            i, j, high = int(rng.integers(y + 6, y + T - 6)), int(rng.integers(x + 6, x + T - 6)), float(rng.uniform(30, 60))
            if np.hypot(*(lot[name][1] - (j, i)).T).min() < 12:
                continue
            w = s.windows[name]
            (x0, y0), c = w.where(0, 0), Tile(x, y)
            L = [c.of(w.planes[k + q], x0, y0) @ s.matrix for q in (0, 1)]
            yy_, xx_ = np.indices(L[0].shape[:2], np.float32)
            spot = np.exp(-((yy_ - (i - c.c[0].start)) ** 2 + (xx_ - (j - c.c[1].start)) ** 2) / 2 / 1.1 ** 2)[..., None]
            own = L[0][i - c.c[0].start - 5:i - c.c[0].start + 6, j - c.c[1].start - 5:j - c.c[1].start + 6].mean((0, 1))
            own = np.maximum(own, own.max() * .2)
            row, col = i - c.y, j - c.x
            stands = lambda a: at(heights(c.look(L[0] + a * spot * own)), row, col, int(own.argmax()))
            lo, hi = 0., 1.
            while stands(hi) < high and hi < 500:
                hi *= 2
            for _ in range(12):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if stands(mid) < high else (lo, mid)
            if hi >= 500:
                continue
            h = [heights(c.look(v + (hi * spot * own if both or not q else 0))) for q, v in enumerate(L)]
            A, B = tops(h[0]), tops(h[1])
            hit = any(np.hypot(a[0] - row, a[1] - col) <= NEAR for a, _ in couples(A, B))
            out.append({'both': both, 'at': [j + t.X, i + t.Y], 'asked': round(high, 1), 'found': hit, 'in shot 1': any(np.hypot(a[0] - row, a[1] - col) <= NEAR for a in A)})
            got += 1
            if got == count:
                break
        print('laid into both' if both else 'laid into one alone', got, 'found', sum(p['found'] for p in out if p['both'] == both), '; seen in the first shot', sum(p['in shot 1'] for p in out if p['both'] == both), flush=True)
    (t.LOCAL / 'plant.json').write_text(json.dumps(out), 'utf-8')


def quiet():
    """Line 1.4: how far each speck moves when the look's blur at dark skin is left out, and whether that blur reaches it: its strength is 0 at every px within 12 of the speck, in that state's own light."""
    off, n = s.finals.A['quiet'], 0
    rows = []
    for name, w in s.windows.items():
        (x0, y0), planes = w.where(0, 0), Planes(w)
        some = json.loads((t.LOCAL / f'specks-{name}.json').read_text('utf-8'))['specks']
        for p in sorted(some, key=lambda p: p['pair']):
            i, j = p['at'][1] - t.Y, p['at'][0] - t.X
            c = np.s_[i - 24:i + 25, j - 24:j + 25]
            own = np.s_[c[0].start - y0:c[0].stop - y0, c[1].start - x0:c[1].stop - x0]
            k = w.numbers.index(p['pair'][0])
            for state, v, was in (('shot 1', planes[k][own] @ s.matrix, p['shots'][0]), ('shot 2', planes[k + 1][own] @ s.matrix, p['shots'][1]), ('restored', np.array(s.mix[c], np.float32), p['restored'])):
                N_ = s.look.norm(v - s.look.VEIL)
                q = .8 * (1 - s.look.smooth(cv2.GaussianBlur(N_, (0, 0), 3), off * .5, off * 2))[12:-12, 12:-12]
                rows.append((state, float(q.max()), was, p[f'{state}, no blur']))
    for state in ('shot 1', 'shot 2', 'restored'):
        v = [(q, a, b) for n, q, a, b in rows if n == state]
        free = [abs(b - a) for q, a, b in v if q == 0]
        up = [b >= a + max(.25 * abs(a), 1) for q, a, b in v]
        print('line 1.4', state, 'specks', len(v), 'a quarter higher without the blur', sum(up), '| out of its reach', len(free), 'the most that one of them moves', round(max(free), 2), '(bar 1)', flush=True)


def share(some, state):
    low = np.array([min(p['shots']) for p in some])
    h = np.array([p[state] for p in some])
    return h / low


def told():
    f = {n: json.loads((t.LOCAL / f'specks-{n}.json').read_text('utf-8')) for n in s.windows}
    for n, v in f.items():
        q = v['told']
        print(n, q, '| shifted for each true', round(q['shifted'] / q['true'], 3), '| made grain for each true', round(q['grain'] / q['true'], 4), '(bar .05)')
    every = [p for v in f.values() for p in v['specks']]
    sure = [p for p in every if max(p['beside, before'], p['beside, after']) >= min(p['shots']) / 2]
    print('specks', len(every), 'not sure', len(every) - len(sure), 'sure', len(sure))
    for state, bar in (('mean of the two beside', 'at most .02'), ('shots blurred by 2 px', '.8 or more')):
        print('must fail:', state, 'lost', round(float((share(sure, state) < .5).mean()), 3), '| bar', bar)
    groups = {'all': sure} | {f'window {n}': [p for p in sure if p['window'] == n] for n in f} | {
        'within 20 px of a glint': [p for p in sure if p['glint, px'] <= 20], 'farther off': [p for p in sure if p['glint, px'] > 20],
        'one exposure over half': [p for p in sure if p['one exposure'] > .5], 'one exposure none': [p for p in sure if p['one exposure'] == 0]}
    for what, some in groups.items():
        if some:
            print(what, len(some), {q: {'lost': round(float((share(some, q) < .5).mean()), 3), 'held': round(float((share(some, q) >= .8).mean()), 3), 'middle': round(float(np.median(share(some, q))), 2)} for q in ('bare', 'restored', 'file')})
    gone = share(sure, 'file') < .5
    a, b = share(sure, 'bare')[gone] < .5, share(sure, 'restored')[gone] < .5
    print('lost in the file', int(gone.sum()), '| of them lost in bare already', int(a.sum()), '| held or weaker in bare, lost in restored', int((~a & b).sum()), '| lost in the file alone', int((~a & ~b).sum()))
    left = share(sure, 'file')[gone]
    print('of those lost: keep under a quarter', int((left < .25).sum()), '| between a quarter and a half', int((left >= .25).sum()))


if __name__ == '__main__':
    {'pairs': pairs, 'find': find, 'wide': wide, 'plant': plant, 'quiet': quiet, 'told': told}[sys.argv[1]](*sys.argv[2:])

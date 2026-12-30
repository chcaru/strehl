"""Lines 3.2 and 4.2: every piece of hand's work in the file, and the hard edges at it that nothing before it had.

    python -B works.py list             all pieces: mends, discs, places of the grid's work, fills: works.json, works.npz
    python -B works.py try              the inputs that must fail: thirty rims laid where no hand worked (seed 517), ten
                                        straight hard rims laid round ten mends (seed 508)
    python -B works.py ask              each piece against the state before it, and the two sharp shots: asked.json
    python -B works.py sheet TO         crops of what was named
    python -B works.py rectangle        line 4.2: how far the two sides at 2139,3067 lie from the rim of any work

The ruler of 3.1 missed its bar and is closed (ruler.py). So the bench's call `new_edges` stands here alone, with its own
limits: it knows steps of over 10 between two px, 8 sides or more that touch, and no straightness.
The state before a fill is the restored merge, before the grid's work the fills, before a mend both, before a disc all."""
import contextlib
import io
import json
import sys

import states as t
from states import cv2, np, s
from bench import new_edges

RIM = 6                                                                         # px beside a piece that are asked with it
LIST, MAPS = t.LOCAL / 'works.json', t.LOCAL / 'works.npz'
KINDS = ['fill', 'grid', 'mend', 'disc']
ALONE, HELD = 'by its form alone', 'against two shots'
H, W_ = s.alpha.shape


def pieces(mask, join=0):
    """The pieces of a mask: [(top, left, the piece as a small mask)]."""
    m = np.uint8(mask)
    if join:
        m = cv2.dilate(m, np.ones((join, join), np.uint8))
    n, lab, box, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    for k in range(1, n):
        x, y, w, h = box[k][:4]
        c = np.s_[y:y + h, x:x + w]
        own = (lab[c] == k) & (np.asarray(mask[c]) > 0)
        if own.any():
            i, j = np.nonzero(own)
            yield int(y + i.min()), int(x + j.min()), own[i.min():i.max() + 1, j.min():j.max() + 1]


def listed():
    some, maps, both = [], {}, t.both

    def add(kind, y, x, own, **more):
        if own.sum() < 4 or np.asarray(s.alpha[y:y + own.shape[0], x:x + own.shape[1]])[own].max() < 128:
            return                                                              # on the black ground
        maps[str(len(some))] = own
        some.append({'n': len(some), 'kind': kind, 'at': [x, y], 'size': [own.shape[1], own.shape[0]], 'px': int(own.sum()), **more})

    fill = np.zeros((H, W_), bool)
    for i in range(0, H, 512):
        a, b = np.asarray(s.mix[i:i + 512], np.float32), np.asarray(s.up[i:i + 512], np.float32)
        fill[i:i + 512] = (np.abs(a - b) > 1e-5 * np.maximum(np.abs(a), 1e-3)).any(-1) & (np.asarray(s.alpha[i:i + 512]) >= 128)
    for y, x, own in pieces(fill, 5):
        add('fill', y, x, own)
    for y, x, _, m in s.grid:                                                   # a part is the box round one place; what it lays there may be several pieces
        for a, b, own in pieces(np.asarray(m) >= .5, 9):
            add('grid', y + a, x + b, own)
    for name in both.WINDOWS:
        z = np.load(both.OUT / f'light-{name}.npz')
        _, m, who, _ = both.state(name)
        for k in np.unique(who[m >= .5]):
            for a, b, own in pieces((who == k) & (m >= .5), 5):
                add('mend', int(z['at'][1]) + a, int(z['at'][0]) + b, own, window=name, number=int(k))
    for q in t.choose.AGAIN + t.choose.TOOTH:
        if not t.W.gone(q):
            x, y, r = q[:3]
            n = r + 4
            i, j = np.ogrid[-n:n + 1, -n:n + 1]
            add('disc', y - n, x - n, np.hypot(i, j) <= r + 2)
    LIST.write_text(json.dumps(some), 'utf-8')
    np.savez_compressed(MAPS, **maps)
    for k in KINDS:
        v = [p['px'] for p in some if p['kind'] == k]
        print(k, 'pieces', len(v), 'px in all', sum(v), 'middle', int(np.median(v)) if v else None, 'largest', sorted(v)[-3:], flush=True)


def before(kind, box):
    """The state before a piece of this kind, after the look."""
    c = s.square(box)
    v = {'fill': lambda: s.mix[c], 'grid': lambda: s.up[c], 'mend': lambda: s.lay(s.up[c], c, s.grid), 'disc': lambda: s.lay(s.lay(s.up[c], c, s.grid), c, s.mends)}[kind]()
    return t.look(np.array(v, np.float32), box)


def edges(old, new, own, shots=()):
    """What the call names at a piece and within 6 px of it: [(x, y in the square, sides, step)]. The shots stand as `planes`: an edge counts only where it steps further than in each."""
    wide = cv2.dilate(np.uint8(own), np.ones((2 * RIM + 1,) * 2, np.uint8)) > 0
    with contextlib.redirect_stdout(io.StringIO()):
        e = new_edges(old, new, planes=list(shots), inside=wide)
        try:
            return [(int(v.x), int(v.y), int(v.sides), round(float(v.step), 1)) for v in e.edges]
        except ValueError:                                                      # with no shot it does not say that there is none
            return []


def squares_of(p):
    """The squares of up to 160 px that hold a piece, with 40 px more on each side, as boxes for the look."""
    (x, y), (w, h) = p['at'], p['size']
    for y0 in range(y, y + h, 160):
        for x0 in range(x, x + w, 160):
            b = x0 - 40, y0 - 40, min(160, x + w - x0) + 80, min(160, y + h - y0) + 80
            if b[0] >= s.OFF and b[1] >= s.OFF and b[0] + b[2] <= W_ - s.OFF and b[1] + b[3] <= H - s.OFF:
                yield b


def within(p, own, b):
    """The piece as a mask of the square whose look has BOX px more on each side."""
    x, y, w, h = b[0] - t.BOX, b[1] - t.BOX, b[2] + 2 * t.BOX, b[3] + 2 * t.BOX
    (px, py), out = p['at'], np.zeros((h, w), bool)
    i0, i1, j0, j1 = max(py, y), min(py + own.shape[0], y + h), max(px, x), min(px + own.shape[1], x + w)
    out[i0 - y:i1 - y, j0 - x:j1 - x] = own[i0 - py:i1 - py, j0 - px:j1 - px]
    return out


def windows():
    return {**s.windows, 'three': s.d.whole('three')}


def pair_at(some, all_):
    """The closed lane's rule for many places at once: [(x, y)] of the upright merge -> (window, the two planes) or None."""
    out = [None] * len(some)
    for name, w in all_.items():
        (x0, y0), n = w.where(0, 0), w.numbers
        mine = [k for k, (x, y) in enumerate(some) if out[k] is None and min(x - x0, y - y0, x0 + w.shape[1] - x, y0 + w.shape[0] - y) > 130]
        if not mine:
            continue
        has = s.d.read(w, [(some[k][0] - r, some[k][1] - r, 2 * r, 2 * r, r > 10) for r in (10, 34) for k in mine])
        for k, small, large in zip(mine, has, has[len(mine):]):
            a, b = s.d.voice(small, n)[0], s.d.voice(large, n)[0]
            if a is not None and b is not None and abs(a - b) <= 5 and 2 <= n.index(b) <= len(n) - 3:
                i = n.index(b)
                out[k] = name, [b, n[max((i - 1, i + 1), key=lambda q: large[q])]]
    return out


def shots_at(name, pair, box, all_):
    """The two shots of a square through the look, or () where the window does not hold it whole."""
    w, c = all_[name], s.square(box)
    x0, y0 = w.where(0, 0)
    if c[0].start < y0 or c[1].start < x0 or c[0].stop > y0 + w.shape[0] or c[1].stop > x0 + w.shape[1]:
        return ()
    return [t.look(np.array(w.planes[w.numbers.index(n)][c[0].start - y0:c[0].stop - y0, c[1].start - x0:c[1].stop - x0], np.float32) @ s.matrix, box) for n in pair]


middle = lambda b: (b[0] + b[2] // 2, b[1] + b[3] // 2)
of_file = lambda b, x, y: [x + b[0] - t.BOX + t.X, y + b[1] - t.BOX + t.Y]


def ask():
    some, maps, all_, todo = json.loads(LIST.read_text('utf-8')), np.load(MAPS), windows(), []
    for p in some:
        own = maps[str(p['n'])]
        todo += [(p, b, m) for b in squares_of(p) for m in [within(p, own, b)] if m.any()]
    pairs = pair_at([middle(b) for _, b, _ in todo], all_)
    out, seen = [], {}
    for (p, b, m), pair in zip(todo, pairs):
        old, new = before(p['kind'], b), s.shown(b)
        shots = shots_at(*pair, b, all_) if pair else ()
        seen.setdefault(p['n'], (p['kind'], HELD if shots else ALONE))
        for x, y, sides, step in edges(old, new, m, shots):
            out.append({'kind': p['kind'], 'n': p['n'], 'at': of_file(b, x, y), 'sides': sides, 'step': step, 'how': HELD if shots else ALONE, 'pair': pair if shots else None, 'square': b})
    (t.LOCAL / 'asked.json').write_text(json.dumps(out), 'utf-8')
    for how in (HELD, ALONE):
        for k in KINDS:
            n = sum(v == (k, how) for v in seen.values())
            v = [q for q in out if q['kind'] == k and q['how'] == how]
            print(how, '|', k, 'pieces', n, '| with a new hard edge', len({q['n'] for q in v}), '| edges', len(v), flush=True)


def tried():
    some, maps, all_ = json.loads(LIST.read_text('utf-8')), np.load(MAPS), windows()
    import lots
    rng, n, named, free = np.random.default_rng(517), 0, 0, []
    small = [p for p in some if max(p['size']) <= 90 and p['px'] >= 40]
    for name, g in lots.grounds.items():
        h, w = g['busy'].shape
        free += [(name, *q) for q in np.argwhere(g['busy'][60:h - 60:7, 60:w - 60:7] > 70) * 7 + 60]
    for k in rng.permutation(len(small)):
        p, own = small[int(k)], maps[str(small[int(k)]['n'])]
        for _ in range(400):
            name, i, j = free[int(rng.integers(len(free)))]
            x0, y0 = lots.grounds[name]['corner']
            at = int(j + x0), int(i + y0)
            moved = p | {'at': [at[0] - own.shape[1] // 2, at[1] - own.shape[0] // 2]}
            b = next(iter(squares_of(moved)), None)
            if not b or not t.reaches(name, b) or lots.grounds[name]['busy'][i, j] <= max(own.shape) / 2 + 60:
                continue
            pair = pair_at([at], all_)[0]
            shots = shots_at(*pair, b, all_) if pair else ()
            if shots:
                break
        else:
            continue
        q = edges(t.look(t.bare(name, b), b), t.look(t.restored(b), b), within(moved, own, b), shots)
        n, named = n + 1, named + bool(q)
        print('moved', p['kind'], p['n'], 'to', (at[0] + t.X, at[1] + t.Y), q or '-', flush=True)
        if n == 30:
            break
    print('rims where no hand worked', n, 'named', named, 'bar: at most 2', flush=True)
    rng, n, found = np.random.default_rng(508), 0, 0
    mends = [p for p in small if p['kind'] == 'mend']
    for k in rng.permutation(len(mends)):
        p, own = mends[int(k)], maps[str(mends[int(k)]['n'])]
        b = next(iter(squares_of(p)), None)
        pair = b and pair_at([middle(b)], all_)[0]
        shots = shots_at(*pair, b, all_) if pair else ()
        if not shots:
            continue
        m, new = within(p, own, b), np.array(s.shown(b))
        i, j = np.nonzero(m)
        down = bool(rng.integers(2))
        long = max(int(np.ptp(i if down else j)) + 1, 14)
        a, edge = int((i if down else j).mean()) - long // 2, int((j if down else i).max())
        c = np.s_[a:a + long, edge - 13:edge + 1] if down else np.s_[edge - 13:edge + 1, a:a + long]
        new[c] = np.clip(new[c].astype(int) + 257 * 30, 0, 65535)               # 30 steps brighter as far as the mend's rim, and hard there
        q = edges(before('mend', b), new, m, shots)
        side = lambda v: abs((v[0] if down else v[1]) - edge) <= 4
        n, found = n + 1, found + any(map(side, q))
        print('laid round mend', p['n'], 'a side of', long, 'px', q[:3], flush=True)
        if n == 10:
            break
    print('hard rims laid', n, 'named', found, 'bar: 8 or more')


def sheet(to):
    to = t.pathlib.Path(to)
    to.mkdir(parents=True, exist_ok=True)
    out, all_, rows, done = json.loads((t.LOCAL / 'asked.json').read_text('utf-8')), windows(), [], []
    for q in sorted(out, key=lambda q: (q['how'] != HELD, -q['sides'])):
        if any(np.hypot(q['at'][0] - a, q['at'][1] - b) < 15 for a, b in done):
            continue
        done.append(q['at'])
        b = t.around(*q['at'], 72)
        v = [before(q['kind'], b), s.shown(b), *(shots_at(*q['pair'], b, all_) if q['pair'] else ())]
        cells = [cv2.copyMakeBorder(cv2.resize(np.uint8(a >> 8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), 26, 6, 4, 4, cv2.BORDER_CONSTANT, value=(40, 40, 40)) for a in v]
        row = np.hstack(cells + [np.full_like(cells[0], 40)] * (4 - len(cells)))
        rows.append(cv2.putText(row, f"{len(rows) + 1}  {q['kind']} {q['n']}  {q['at'][0]},{q['at'][1]}  {q['sides']} sides, {q['step']:.0f} steps, {q['how']}:  before | file | shots", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 230, 120), 1,
                                cv2.LINE_AA))
    for k in range(0, len(rows), 4):
        cv2.imwrite(str(to / f'sheet-{k // 4 + 1}.png'), np.vstack(rows[k:k + 4])[..., ::-1])
    print('places', len(rows), 'sheets', -(-len(rows) // 4))


def rectangle(long=24):
    """The top side from 2139,3067 to the right and the left side from 2137,3067 down, as the author saw them in the file: how far each px lies from every rim."""
    some, maps, rims = json.loads(LIST.read_text('utf-8')), np.load(MAPS), {}
    x, y = t.CORNER[0] - t.X, t.CORNER[1] - t.Y
    for p in some:
        (a, b), (w, h) = p['at'], p['size']
        if a < x + 190 and b < y + 190 and a + w > x - 150 and b + h > y - 150:
            m = np.zeros((340, 340), np.uint8)
            i, j = np.nonzero(maps[str(p['n'])])
            i, j = i + b - (y - 150), j + a - (x - 150)
            ok = (i >= 0) & (j >= 0) & (i < 340) & (j < 340)
            m[i[ok], j[ok]] = 1
            rims[p['kind'], p['n']] = cv2.distanceTransform(np.uint8(cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) == 0), cv2.DIST_L2, 5)
    q = np.arange(long)
    for what, i, j in (('top side', 150 + 0 * q, 150 + q), ('left side', 150 + q, 148 + 0 * q)):
        near = sorted((round(float(d[i, j].min()), 1), round(float(np.median(d[i, j])), 1), int((d[i, j] <= 2).sum()), k) for k, d in rims.items())[:3]
        print(what, long, 'px: the nearest rims (least px, middle px, how many within 2, which)', near)
    print('works within 150 px:', list(rims), '| on the merge: top side y', y, 'mod 8 =', y % 8, '; left side x', x - 2, 'mod 8 =', (x - 2) % 8)


if __name__ == '__main__':
    {'list': listed, 'try': tried, 'ask': ask, 'sheet': sheet, 'rectangle': rectangle}[sys.argv[1]](*sys.argv[2:])

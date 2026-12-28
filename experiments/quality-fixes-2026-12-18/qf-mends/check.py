"""The pass lines, on finished pictures of 16 bits: python -B check.py nearer | nearer-whole | still | lights | cells | seams

nearer: line 1, each mend and its three controls. nearer-whole: the second figure, with the shots through the whole finish. still: lines 2 and 3. lights: line 4, first with twenty lights wiped by hand. cells: line 4, the hairs.
seams: the step along the edge of each part, and the grain, which no line judges. Kept: out/check-NAME.json."""
from picture import *                                                           # noqa: F403
S = __import__('bench.stripes', fromlist=['without'])
LEAST, KEPT, STEP = 6., .8, 257.
TURN = [(k * np.pi / 4, r) for r in (3, 4) for k in range(8)]


def file(which):
    return np.load(OUT / f'finished-{which}.npy', mmap_mode='r')


def on(w):
    """Where a window's place lies in a finished picture of `through`, which begins at column 0 and row 181 of the merge."""
    x, y = w.where(0, 0)
    return np.s_[y + Y:y + Y + w.shape[0], x:x + w.shape[1]]


def every_part(shape, which='chosen'):
    """Over the finished picture: whether a mend touches a px; and the number of its mend, counted on over the windows."""
    m, who, first, rows = np.zeros(shape, bool), np.full(shape, -1, np.int32), 0, []
    for name in WINDOWS:
        if not (OUT / f'mends-{name}-{which}.npz').exists():
            continue
        w = opened(name)
        _, laid, own, some = state(name, which)
        m[on(w)] |= laid > 0
        at = who[on(w)]
        at[own >= 0] = own[own >= 0] + first
        first += len(some)
        rows += [r | {'window': name} for r in some]
    return m, who, rows


def far_from(a, b, on_part):
    d = (np.asarray(a, np.float32) - np.asarray(b, np.float32))[on_part] / STEP
    return float(np.sqrt((d ** 2).mean()))


def cut(who, n, about=8):
    i, j = np.nonzero(who == n)
    return np.s_[max(i.min() - about, 0):i.max() + about + 1, max(j.min() - about, 0):j.max() + about + 1]


def nearer(more=''):
    old, shot, new, far = (file(q) for q in ('newer', 'shots' + more, 'candidate', 'far'))
    _, who, rows = every_part(old.shape[:2])
    out = []
    for n, r in enumerate(rows):
        c = cut(who, n)
        p = who[c] == n
        soft = cv2.GaussianBlur(np.asarray(old[c], np.float32), (0, 0), 2)
        d = far_from(old[c], shot[c], p)
        out.append(r | {'distance': round(d, 2), 'q finished': round(far_from(new[c], shot[c], p) / d, 3), 'far': round(far_from(far[c], shot[c], p) / d, 3), 'blurred': round(far_from(soft, shot[c], p) / d, 3)})
    (OUT / f'q{more}.txt').write_text('\n'.join(f'{r["window"]} {r["x"]},{r["y"]} {r["kind"]} merge {r["q"]} finished {r["q finished"]} far {r["far"]} blurred {r["blurred"]}' for r in out))
    q = np.array([[r['q finished'], r['far'], r['blurred']] for r in out])
    print('mends', len(out), ': q', q[:, 0].min(), 'to', q[:, 0].max(), 'middle', np.median(q[:, 0]), '; at .90 or less', int((q[:, 0] <= .9).sum()), '; the worst', sorted([(r['q finished'], r['x'], r['y']) for r in out])[-6:])
    for k, name in ((1, 'twelve planes away'), (2, 'blurred by 2 px')):
        print(name, ': over .90 at', int((q[:, k] > .9).sum()), 'of', len(q), 'share', round(float((q[:, k] > .9).mean()), 3), '; middle', np.median(q[:, k]), 'least', q[:, k].min())
    bad = []
    if (OUT / 'finished-soft.npy').exists():
        a, b = file('soft'), file('soft-shots' + more)
        _, who, rows = every_part(old.shape[:2], 'soft')
        for n, r in enumerate(rows):
            c = cut(who, n)
            p = who[c] == n
            bad.append({k: r[k] for k in ('window', 'x', 'y', 'kind')} | {'q finished': round(far_from(a[c], b[c], p) / far_from(old[c], b[c], p), 3)})
            print('mended on purpose:', bad[-1])
    return {'mends': out, 'on purpose': bad}


def still():
    old, new = file('newer'), file('candidate')
    m, _, _ = every_part(old.shape[:2])
    d = np.zeros(m.shape, np.float32)
    for y in range(0, len(m), 512):
        d[y:y + 512] = np.abs(np.asarray(old[y:y + 512], np.float32) - new[y:y + 512]).max(2) / STEP
    away = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
    out = {'px of the parts': int(m.sum()), 'px that moved by over a step': int((d > 1).sum()), 'most beside the parts': float(d[~m].max()), 'px beside the parts that moved by over half a step': int((d[~m] > .5).sum()),
           'px beside the parts that moved at all': int((d[~m] > 0).sum()), 'farthest px that moved': float(away[d > 0].max()), 'px over 100 px away that moved': int(((away > 100) & (d > 0)).sum()),
           'black before': int((old[:].max(2) == 0).sum()), 'black before, not after': int(((old[:].max(2) == 0) & (new[:].max(2) > 0)).sum()), 'black after, not before': int(((new[:].max(2) == 0) & (old[:].max(2) > 0)).sum())}
    print(json.dumps(out, indent=0))
    return out


def height(a):
    """Of each px, steps of 255: over six of eight at 3 and at 4 px, whichever is less; and over their middle. After qf-stripes/lost-specks.py."""
    v = cv2.GaussianBlur(np.clip(S.without((np.float32(a) / 65535) ** 1.1), 0, 1) ** (1 / 1.1) * 255, (0, 0), .5).max(2)
    at = np.stack([np.roll(v, (int(round(r * np.sin(t))), int(round(r * np.cos(t)))), (0, 1)) for t, r in TURN])
    return v, v - np.maximum(np.sort(at[:8], 0)[5], np.sort(at[8:], 0)[5]), v - np.median(at, 0)


def fallen(old, new, least=LEAST):
    """(x, y, height before, after) in the finished picture, the largest loss first, over every px that moved by over 1 step."""
    moved = np.zeros(old.shape[:2], np.uint8)
    for y in range(0, len(moved), 512):
        moved[y:y + 512] = np.abs(np.asarray(old[y:y + 512], np.float32) - new[y:y + 512]).max(2) > STEP
    n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(moved, np.ones((9, 9), np.uint8)))
    got, seen = [], 0
    for i in range(1, n):
        x, y, w, h = (int(q) for q in box[i, :4])
        s = np.s_[max(y - 16, 0):y + h + 16, max(x - 16, 0):x + w + 16]
        (v, sharp, p), (_, _, q) = height(old[s]), height(new[s])
        here = (sharp >= least) & (v == cv2.dilate(v, np.ones((5, 5)))) & (lab[s] == i)
        seen += int(here.sum())
        q = cv2.dilate(q, np.ones((3, 3)))
        got += [(int(b) + s[1].start, int(a) + s[0].start, round(float(p[a, b]), 1), round(float(q[a, b]), 1)) for a, b in np.argwhere(here & (q < KEPT * p))]
    print('px that moved by over 1 step', int(moved.sum()), 'in', n - 1, 'patches; lights in them', seen, '; fell', len(got), flush=True)
    return sorted(got, key=lambda g: g[3] - g[2])


def in_the_shots(t, some, name):
    """For each of [(x, y, ...)] the height that the sharp shot of that very px has through the same finish, the best within 1 px; None where no window holds it."""
    parts, plane = [], {}
    for window_ in WINDOWS:
        w = opened(window_)
        (x0, y0), (h, wide) = w.where(0, 0), w.shape
        mine = [(x, y - Y) for x, y, *_ in some if x0 + 20 <= x < x0 + wide - 20 and y0 + 20 <= y - Y < y0 + h - 20]
        if not mine:
            continue
        from mend import Shots
        s = Shots(w, [(x, y, 4) for x, y in mine])
        for q, (x, y) in enumerate(mine):
            b = s.box[q]
            i, j = y - y0 - b[0].start, x - x0 - b[1].start
            p = np.zeros(s.green[q].shape[1:], np.float32)
            p[max(i - 4, 0):i + 5, max(j - 4, 0):j + 5] = 1
            plane[x, y + Y] = s.sharpest(q, p)
        v, m = np.zeros((h, wide, 3), np.float32), np.zeros((h, wide), np.float32)
        for k in sorted({plane[x, y + Y] for x, y in mine}):
            p = w.planes[k]
            for x, y in mine:
                if plane[x, y + Y] == k:
                    c = np.s_[max(y - y0 - 14, 0):y - y0 + 15, max(x - x0 - 14, 0):x - x0 + 15]
                    v[c], m[c] = p[c], 1
        parts.append((w, v, m))
    if not parts:
        return [None] * len(some)
    a, out = laid(t, name, parts, keep=False).codes, []
    for x, y, *_ in some:
        c = np.s_[y - 20:y + 21, x - 20:x + 21]
        out.append(round(float(height(a[c])[2][19:22, 19:22].max()), 1) if (x, y) in plane else None)
    return out


def lights():
    old, new = file('newer'), np.array(file('candidate'))
    m, who, rows = every_part(old.shape[:2])
    t, lot = newer(), np.random.default_rng(20261228)
    # twenty lights of the newer final that lie in the mended parts and still stand in the candidate and in its shots: wiped by hand
    shot, found = file('shots'), []
    for n in lot.permutation(len(rows)):
        c = cut(who, n, 20)
        (v, sharp, p), (_, _, q), (_, _, z) = height(old[c]), height(new[c]), height(shot[c])
        good = (sharp >= LEAST) & (v == cv2.dilate(v, np.ones((5, 5)))) & (who[c] == n) & (q >= KEPT * p) & (z >= .5 * p)
        good[:12], good[-12:], good[:, :12], good[:, -12:] = 0, 0, 0, 0
        at = np.argwhere(good)
        if len(at):
            i, j = at[lot.integers(len(at))]
            found.append((int(j) + c[1].start, int(i) + c[0].start))
        if len(found) == 20:
            break
    wiped = new.copy()
    for x, y in found:
        c = np.s_[y - 9:y + 10, x - 9:x + 10]
        i, j = np.mgrid[-9:10, -9:10]
        d = np.hypot(i, j)
        a = np.asarray(new[c], np.float32)
        level = np.median(a[(d > 4) & (d < 7)], 0)
        soft = np.clip((4.5 - d) / 2 + .5, 0, 1)[..., None]
        wiped[c] = (a + soft * (np.minimum(a, level) - a)).astype(np.uint16)
    named = fallen(old, wiped)
    hit = [any(np.hypot(x - g[0], y - g[1]) < 3 for g in named) for x, y in found]
    print('wiped by hand', len(found), 'named', sum(hit), 'not named', [f for f, h in zip(found, hit) if not h], flush=True)
    del wiped
    got = fallen(old, new)
    there = in_the_shots(t, got, 'lights')
    out = [{'x': x, 'y': y - Y, 'before': a, 'after': b, 'shot': s, 'mend': int(who[y, x]), 'in the shots': s is not None and s >= a / 2} for (x, y, a, b), s in zip(got, there)]
    for r in out:
        print(r)
    print('fell and in the shots', sum(r['in the shots'] for r in out), 'of', len(out))
    page = []
    for r in out:
        c = np.s_[r['y'] + Y - 20:r['y'] + Y + 20, r['x'] - 20:r['x'] + 20]
        tile = np.hstack([(np.asarray(a[c]) // 257).astype(np.uint8).repeat(5, 0).repeat(5, 1) for a in (file('lights'), old, new)])
        tile = np.pad(tile, ((18, 2), (0, 6), (0, 0)))
        cv2.putText(tile, f'{r["x"]},{r["y"]} {r["before"]} > {r["after"]} shot {r["shot"]}   shot | newer | candidate', (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
        page.append(tile)
    for at in range(0, len(page), 15):
        some = page[at:at + 15]
        some += [some[0] * 0] * (-len(some) % 3)
        cv2.imwrite(str(OUT / f'fell-{at // 15}.png'), np.vstack([np.hstack(some[k:k + 3]) for k in range(0, len(some), 3)])[..., ::-1])
    return {'wiped': len(found), 'named': int(sum(hit)), 'fell': out}


def cells():
    """The cells of 16 px in which the merge of the newer final keeps a half or more of what the planes draw, and the merge with the mends does not."""
    out = {}
    for name in WINDOWS:
        w, v = opened(name), base(name)
        light, m, _, _ = state(name)
        before, after = (lost(w, at='grid', master=a, most=None).cells for a in (v, v + (m > 0)[..., None] * (light - v)))
        had = {c[:2] for c in before}
        out[name] = {'lost before': len(before), 'lost after': len(after), 'newly lost': [[round(float(q), 2) for q in c] for c in after if c[:2] not in had]}
        print(name, out[name], flush=True)
    return out


def seams():
    """Along the edge of each part, the difference across 2 px in the candidate over the same in the newer final and in the shots; and the grain in what lies flat."""
    old, new, shot = file('newer'), file('candidate'), file('shots')
    _, who, rows = every_part(old.shape[:2])
    out = []
    for n, r in enumerate(rows):
        c = cut(who, n)
        p = (who[c] == n).astype(np.uint8)
        rim = (cv2.dilate(p, np.ones((3, 3), np.uint8)) - cv2.erode(p, np.ones((3, 3), np.uint8))) > 0
        g = []
        for a in (old, new, shot):
            v = np.asarray(a[c], np.float32).max(2) / STEP
            g.append(float(np.hypot(cv2.Sobel(v, cv2.CV_32F, 1, 0), cv2.Sobel(v, cv2.CV_32F, 0, 1))[rim].mean() / 4))
        out.append({'window': r['window'], 'x': r['x'], 'y': r['y'], 'slope at the edge: newer, candidate, shot': [round(q, 2) for q in g]})
    s = np.array([r['slope at the edge: newer, candidate, shot'] for r in out])
    print('slope at the edges, steps a px, middle over the mends: newer, candidate, shot', np.median(s, 0), '; most over the newer', round(float((s[:, 1] - s[:, 0]).max()), 2), out[int((s[:, 1] - s[:, 0]).argmax())])
    return out


if __name__ == '__main__':
    for what in sys.argv[1:]:
        (OUT / f'check-{what}.json').write_text(json.dumps({'nearer': nearer, 'nearer-whole': lambda: nearer('-whole'), 'still': still, 'lights': lights, 'cells': cells, 'seams': seams}[what](), indent=0))

"""The search for fallen lights, colour by colour: python -B colours.py control | search | same | lines

Red, green and blue each by itself, for a green speck beside a red band is not the brightest of the three. A light is a px whose colour, the mean within 1.3 px less the
mean of the ring from 2.8 to 5.6 px, is the highest within 1 px and stands 4 steps or more; it fell if under four fifths is left within 1 px, or under three fifths at the px itself.
control: it must name the three specks of the review in the first candidate, and 20 points of one colour wiped by hand in this one.
search: every place that fell, with the shot through the finish and the plane, of all, in which that colour stands clearest as a point; out/colours-candidate.json and sheets.
same: how far each mend is from its shot, before and after the second round, and the five added parts. lines: the hairs, in each colour."""
from check import *                                                             # noqa: F403
i_, j_ = np.mgrid[-6:7, -6:7]
far_ = np.hypot(i_, j_)
near_, ring_ = far_ < 1.3, (far_ > 2.8) & (far_ < 5.6)
POINT = np.float32(near_ / near_.sum() - ring_ / ring_.sum())
LEAST_, H = 4., 16


def height_of(a):
    """Of each px and colour, steps over the ring."""
    return cv2.filter2D(np.asarray(a, np.float32), cv2.CV_32F, POINT)


def point_of(a):
    """Over six of the eight places at 3 px and at 4 px: a point stands there on all sides, and the rim of a blurred glint only on two."""
    v = cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), .6)
    at = np.stack([np.roll(v, (int(round(r * np.sin(t))), int(round(r * np.cos(t)))), (0, 1)) for t, r in TURN])
    return v - np.maximum(np.sort(at[:8], 0)[6], np.sort(at[8:], 0)[6])


def wide(a):
    return cv2.dilate(a, np.ones((3, 3), np.uint8))


def fell(old, new, least=LEAST_, kept=.8):
    """[(x, y in the finished picture, colour, height before, after)], every px that moved by over half a step is asked."""
    moved = np.zeros(old.shape[:2], np.uint8)
    for y in range(0, len(moved), 512):
        moved[y:y + 512] = np.abs(np.asarray(old[y:y + 512], np.float32) - new[y:y + 512]).max(2) > STEP / 2
    n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(moved, np.ones((9, 9), np.uint8)))
    out, seen = [], 0
    for i in range(1, n):
        x, y, w, h = (int(q) for q in box[i, :4])
        s = np.s_[max(y - 8, 0):y + h + 8, max(x - 8, 0):x + w + 8]
        a, b = (height_of(np.asarray(v[s], np.float32) / STEP) for v in (old, new))
        top = (a >= least) & (a == wide(a)) & (lab[s] == i)[..., None]
        seen += int(top.sum())
        was, b = b, wide(b)                                                     # on a slope the flank beside a light that is gone stands in for it: so the very px is asked too
        out += [(int(q) + s[1].start, int(p) + s[0].start, int(c), round(float(a[p, q, c]), 1), round(float(b[p, q, c]), 1)) for p, q, c in np.argwhere(top & ((b < kept * a) | (was < .6 * a)))]
    print('px that moved by over half a step', int(moved.sum()), 'in', n - 1, 'patches; lights of one colour in them', seen, '; fell', len(out), flush=True)
    return out


def joined(some):
    """Of tops within 2 px of each other, whatever their colour, the highest; with every colour of theirs."""
    out = []
    for x, y, c, a, b in sorted(some, key=lambda g: -g[3]):
        q = next((q for q in out if abs(q['x'] - x) < 3 and abs(q['y'] - y) < 3), None)
        if q is None:
            out.append(q := {'x': x, 'y': y, 'fell': {}})
        q['fell'].setdefault('rgb'[c], [a, b])
    return out


def control(seed=12281):
    old, first, new = file('newer'), np.load(G / 'round-1/finished-candidate.npy', mmap_mode='r'), np.array(file('candidate'))
    got = joined(fell(old, first))
    for x, y in ((3184, 1486), (3166, 1486), (3642, 2225)):
        print('the review\'s', (x, y), 'named:', [g for g in got if np.hypot(g['x'] - x, g['y'] - Y - y) < 3])
    m, who, rows = every_part(old.shape[:2])
    lot, found = np.random.default_rng(seed), []
    for n in lot.permutation(len(rows)):
        c = cut(who, n, 20)
        a, b = (height_of(np.asarray(v[c], np.float32) / STEP) for v in (old, new))
        good = (a >= 4) & (a <= 20) & (a == wide(a)) & (b >= .9 * a) & (who[c] == n)[..., None]
        good[:12], good[-12:], good[:, :12], good[:, -12:] = 0, 0, 0, 0
        at = np.argwhere(good)
        if len(at):
            p, q, k = at[lot.integers(len(at))]
            found.append((int(q) + c[1].start, int(p) + c[0].start, int(k), round(float(a[p, q, k]), 1)))
        if len(found) == 20:
            break
    for x, y, k, _ in found:                                                    # that colour alone is brought to the level of its ring
        c = np.s_[y - 6:y + 7, x - 6:x + 7]
        a = np.asarray(new[c][..., k], np.float32)
        soft = np.clip((3.4 - far_) / 2 + .5, 0, 1)
        new[c + (k,)] = (a + soft * (np.minimum(a, a[ring_].mean()) - a)).astype(np.uint16)
    named = fell(old, new)
    hit = [any(k == g[2] and np.hypot(x - g[0], y - g[1]) < 3 for g in named) for x, y, k, _ in found]
    print('wiped in one colour', len(found), 'heights', sorted(f[3] for f in found), 'named', sum(hit), 'not named', [f for f, h in zip(found, hit) if not h])


def search(which='candidate', more=(), only=None, new=None):
    old, new, shot = file('newer'), file(which) if new is None else new, file('shots-whole')
    _, who, rows = every_part(old.shape[:2])
    out = only if only is not None else joined(fell(old, new)) + [{'x': x, 'y': y + Y, 'fell': {}} for x, y in more]
    left = list(range(len(out)))
    for name in WINDOWS:
        w = opened(name)
        (x0, y0), (h, side) = w.where(0, 0), w.shape
        mine = [q for q in left if x0 + H <= out[q]['x'] < x0 + side - H and y0 + H <= out[q]['y'] - Y < y0 + h - H]
        left = [q for q in left if q not in mine]
        v = np.zeros((len(mine), len(w.numbers), 2 * H + 1, 2 * H + 1, 3), np.float16)
        for k in range(len(w.numbers)):
            p = w.planes[k]
            for z, q in enumerate(mine):
                i, j = out[q]['y'] - Y - y0, out[q]['x'] - x0
                v[z, k] = np.sqrt(np.maximum(np.asarray(p[i - H:i + H + 1, j - H:j + H + 1], np.float32), 0))
        for z, q in enumerate(mine):
            r, a = out[q], v[z].astype(np.float32)
            c = 'rgb'.index(max(r['fell'], key=lambda k: r['fell'][k][0])) if r['fell'] else int(height_of(np.asarray(old[r['y'] - 6:r['y'] + 7, r['x'] - 6:r['x'] + 7], np.float32))[6, 6].argmax())
            f = np.array([np.ascontiguousarray(a[max(d - 1, 0):d + 2].mean(0)[..., c]) for d in range(len(a))])
            f = np.array([point_of(q) for q in f])
            grain = np.array([1.4826 * np.median(np.abs(np.diff(q[..., c], axis=1))) for q in a]) / 2.6 + .02     # of a mean of three planes, blurred like a point; 1 = a plain field's
            u = f[:, H - 1:H + 2, H - 1:H + 2].reshape(len(f), -1).max(1)
            d = int((u / grain).argmax())
            side_ = [round(float(u[e] / grain[e]), 1) if 0 <= e < len(u) else None for e in (d - 8, d + 8)]
            tall = lambda g: round(float(wide(point_of(np.asarray(g[r['y'] - 8:r['y'] + 9, r['x'] - 8:r['x'] + 9, c], np.float32) / STEP))[8, 8]), 1)
            r |= {'colour': 'rgb'[c], 'plane': w.numbers[d], 'z': round(float(u[d] / grain[d]), 1), 'eight planes off': side_, 'mend': int(who[r['y'], r['x']]), 'as a point': [tall(old), tall(new), tall(shot)]}
            r['shot'] = [round(float(e), 1) for e in wide(height_of(np.asarray(shot[r['y'] - 8:r['y'] + 9, r['x'] - 8:r['x'] + 9], np.float32) / STEP))[8, 8]]
            r['newer'], r['candidate'] = ([round(float(e), 1) for e in wide(height_of(np.asarray(g[r['y'] - 8:r['y'] + 9, r['x'] - 8:r['x'] + 9], np.float32) / STEP))[8, 8]] for g in (old, new))
            r['tiles'] = [a[max(e - 1, 0):e + 2].mean(0) if 0 <= e < len(a) else a[0] * 0 for e in (d - 8, d, d + 8)]
        del v
        print(name, 'read', flush=True)
    out = sorted((r for r in out if 'z' in r), key=lambda r: -r['z'])
    print('places', len(out), '; held by no window', len(left), [(q, ) for q in left[:9]])
    h, big, tiles = 9, 5, []
    for n, r in enumerate(out):
        c = np.s_[r['y'] - h:r['y'] + h + 1, r['x'] - h:r['x'] + h + 1]
        a = [np.asarray(g[c], np.float32) / STEP for g in (old, new, shot)]
        some = [t[H - h:H + h + 1, H - h:H + h + 1] for t in r.pop('tiles')]
        gain = a[0].reshape(-1, 3).mean(0) / np.maximum(some[1].reshape(-1, 3).mean(0), 1e-3)
        lift = min(3., 200 / max(float(np.percentile(a[0], 97)), 1))             # one gain for the whole row
        t = np.hstack([np.pad(np.uint8(np.clip(e * lift, 0, 255)).repeat(big, 0).repeat(big, 1), ((14, 2), (1, 1), (0, 0))) for e in (*a, *(e * gain for e in some))])
        k = 'rgb'.index(r['colour'])
        cv2.putText(t, f'{n}: {r["x"]},{r["y"] - Y} {r["colour"]} {r["newer"][k]:.0f}>{r["candidate"][k]:.0f} shot {r["shot"][k]:.0f}  p{r["plane"]} z{r["z"]} [{r["eight planes off"][0]} {r["eight planes off"][1]}] point {r["as a point"]}', (2, 11), 0, .4, (255,) * 3, 1, cv2.LINE_AA)
        tiles.append(t)
    for f in OUT.glob(f'colours-{which}-*.png'):
        f.unlink()
    for at in range(0, len(tiles), 54):
        some = tiles[at:at + 54]
        some += [some[0] * 0] * (-len(some) % 3)
        cv2.imwrite(str(OUT / f'colours-{which}-{at // 54:02d}.png'), np.vstack([np.hstack(some[k:k + 3]) for k in range(0, len(some), 3)])[..., ::-1])
    for r in out:
        r['y'] -= Y
    (OUT / f'colours-{which}.json').write_text(json.dumps(out, default=float))
    print('sheets', (len(tiles) + 53) // 54)


def same():
    """Each mend's distance from its shot through the whole finish, before and after the round, over all that it covers after it; the five added parts alone; and the lines in each colour."""
    old, was, new, shot = file('newer'), np.load(G / 'round-1/finished-candidate.npy', mmap_mode='r'), file('candidate'), file('shots-whole')
    from choose import CARRY, CUT
    _, who, rows = every_part(old.shape[:2])
    out, five = [], []
    for n, r in enumerate(rows):
        c = cut(who, n)
        d = [far_from(a[c], shot[c], who[c] == n) for a in (old, was, new)]
        out.append({'window': r['window'], 'x': r['x'], 'y': r['y'], 'newer, first, second': [round(e, 3) for e in d]})
    turned = [r for r in out if r['newer, first, second'][1] < r['newer, first, second'][0] <= r['newer, first, second'][2]]
    more = sorted(((round(r['newer, first, second'][2] / r['newer, first, second'][1], 4), r['x'], r['y'], r['newer, first, second']) for r in out), reverse=True)
    print('mends', len(out), '; nearer than the newer final, before', sum(r['newer, first, second'][1] < r['newer, first, second'][0] for r in out), 'after', sum(r['newer, first, second'][2] < r['newer, first, second'][0] for r in out),
          '; nearer before and farther after', turned, '; at .90 or less after', sum(r['newer, first, second'][2] <= .9 * r['newer, first, second'][0] for r in out), '; most, second over first', more[:12])
    for (x, y), mend in ((k, v) for name in CUT for k, v in CUT[name].items()):
        m = cv2.fillPoly(np.zeros(who.shape, np.uint8), [np.int32(CARRY[x, y]) + [x, y + Y]], 1)
        n = next(i for i, r in enumerate(rows) if (r['x'], r['y']) == mend)
        c = np.s_[y + Y - 60:y + Y + 60, x - 60:x + 60]
        p = (m[c] > 0) & (who[c] == n) & (np.abs(np.asarray(new[c], np.float32) - was[c]).max(2) > 0)
        d = [far_from(a[c], shot[c], p) for a in (old, was, new)]
        five.append({'x': x, 'y': y, 'px': int(p.sum()), 'newer, first, second': [round(e, 2) for e in d], 'second over newer': round(d[2] / d[0], 3)})
        print('added part', five[-1])
    return {'mends': out, 'added': five}


def lines(which='candidate', least=4., long=4, kept=.7, new=None):
    """Lines of `long` px or more that a colour draws `least` steps or more over both its flanks in the newer final, and under seven tenths of it are left within 1 px."""
    old, new, shot = file('newer'), file(which) if new is None else new, file('shots-whole')
    u, turn = np.arange(-9, 10), []
    for k in range(16):
        a, (i, j) = np.pi * k / 16, np.meshgrid(u, u, indexing='ij')
        along, off = j * np.cos(a) + i * np.sin(a), i * np.cos(a) - j * np.sin(a)
        end = np.exp(-(along / 4.5) ** 4)
        mid, left, right = (end * np.exp(-(off - s) ** 2 / 1.2) for s in (0, 3.4, -3.4))
        turn.append([np.float32(q / q.sum()) for q in (mid, left, right)])

    def drawn(a):                                                               # over the higher of its flanks, so that the rim of a glint is none
        a = np.ascontiguousarray(a)
        return np.max([cv2.filter2D(a, cv2.CV_32F, m) - np.maximum(cv2.filter2D(a, cv2.CV_32F, p), cv2.filter2D(a, cv2.CV_32F, q)) for m, p, q in turn], 0)
    moved = np.zeros(old.shape[:2], np.uint8)
    for y in range(0, len(moved), 512):
        moved[y:y + 512] = np.abs(np.asarray(old[y:y + 512], np.float32) - new[y:y + 512]).max(2) > STEP / 2
    n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(moved, np.ones((9, 9), np.uint8)))
    out, seen = [], 0
    for i in range(1, n):
        x, y, w, h = (int(q) for q in box[i, :4])
        s = np.s_[max(y - 14, 0):y + h + 14, max(x - 14, 0):x + w + 14]
        for c in range(3):
            a, b, z = (drawn(np.asarray(v[s][..., c], np.float32) / STEP) for v in (old, new, shot))
            ridge = (a >= least) & ((a == cv2.dilate(a, np.ones((1, 3), np.uint8))) | (a == cv2.dilate(a, np.ones((3, 1), np.uint8)))) & (lab[s] == i)
            for m, there in ((ridge, 0), (ridge & (wide(b) < kept * a), 1)):
                k, l, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
                for q in range(1, k):
                    if max(st[q, 2], st[q, 3]) >= long:
                        if not there:
                            seen += 1
                            continue
                        e = np.nonzero(l == q)
                        o = len(e[0]) // 2
                        out.append({'x': int(e[1][o]) + s[1].start, 'y': int(e[0][o]) + s[0].start - Y, 'colour': 'rgb'[c], 'px': int(max(st[q, 2], st[q, 3])), 'newer, candidate, shot': [round(float(np.median(v[e])), 1) for v in (a, wide(b), wide(z))]})
    print('lines', seen, '; under seven tenths', len(out), '; of these the shot holds seven tenths or more at', sum(r['newer, candidate, shot'][2] >= .7 * r['newer, candidate, shot'][0] for r in out))
    if which == 'candidate':
        out.sort(key=lambda r: -r['newer, candidate, shot'][2] / r['newer, candidate, shot'][0])
        tiles = []
        for r in out:
            c = np.s_[r['y'] + Y - 16:r['y'] + Y + 17, r['x'] - 16:r['x'] + 17]
            v = [np.asarray(g[c], np.float32) / STEP for g in (old, new, shot)]
            k = 'rgb'.index(r['colour'])
            lo, hi = np.percentile(np.stack(v)[..., k], [2, 98])
            v += [np.repeat(np.clip((q[..., k] - lo) / max(hi - lo, 1) * 235, 0, 255)[..., None], 3, 2) for q in v]
            lift = min(3., 215 / max(float(np.percentile(v[0], 98)), 1))
            t = np.hstack([np.pad(np.uint8(np.clip(q * (lift if z < 3 else 1), 0, 255)).repeat(4, 0).repeat(4, 1), ((14, 2), (1, 1), (0, 0))) for z, q in enumerate(v)])
            cv2.putText(t, f'{r["x"]},{r["y"]} {r["colour"]} {r["px"]} px {r["newer, candidate, shot"]}  newer, candidate, shot; that colour alone', (2, 11), 0, .4, (255,) * 3, 1, cv2.LINE_AA)
            tiles.append(t)
        for at in range(0, len(tiles), 28):
            some = tiles[at:at + 28]
            some += [some[0] * 0] * (len(some) % 2)
            cv2.imwrite(str(OUT / f'lines-{at // 28}.png'), np.vstack([np.hstack(some[k:k + 2]) for k in range(0, len(some), 2)])[..., ::-1])
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'control':
        control(*(int(v) for v in sys.argv[2:]))
    elif sys.argv[1] == 'search':
        search(more=[(3576, 2218), (4110, 5296), (2374, 2767), (2030, 3399), (3325, 1846)])
    else:
        (OUT / f'colours-{sys.argv[1]}.json').write_text(json.dumps({'same': same, 'lines': lines}[sys.argv[1]](), indent=0))

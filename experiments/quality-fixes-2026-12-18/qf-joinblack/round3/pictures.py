"""The finished arms through Develop, and what an eye can see of their differences.
    python -B pictures.py develop <scarab|dragonfly>             every arm at three displays: as developed, 2.5 stops darker, 2 stops brighter
    python -B pictures.py seen <scarab|dragonfly> <arm> <arm>    places where the two pictures differ as shown (8 bit, any display): 9 px joined, each off by 20 of 255 or more
    python -B pictures.py blind <scarab|dragonfly> <arm> <arm> <n> | tell <...> <answers>    n of these places at random, sides hidden, the single shot beside them where one is
    python -B pictures.py places <scarab|dragonfly> <out.png> <x,y> ...    these glints: the single shot and every arm
    python -B pictures.py noises dragonfly                       Q6: places over four noises apart in the finished light, the twelve largest on a sheet
The scarab at its owner's settings, the dragonfly at Strehl's plain ones: no person's are known."""
import shutil

import cv2
from scipy import ndimage as nd

from fin import *

H_ = OUT / 'home'
H_.mkdir(parents=True, exist_ok=True)
os.environ['BENCH_STORE'], os.environ['BENCH_PROGRAM'] = str(H_), PROGRAM
MASTER = {'scarab': 'G:/strehl-work/qf-glintring/out/unset-gs/master.tiff', 'dragonfly': 'G:/strehl-work/qf-glintring/out/unset-dfly/master.tiff'}
what, name, *args = sys.argv[1:]
OWN = {'scarab': .5, 'dragonfly': 0.}[name]
TONES = {'as developed': OWN, 'dark': OWN - 2.5, 'bright': OWN + 2.}
TRIM = 112
EDGE = 500                                                                        # nothing nearer to a cut side is judged: a merge folded anew is not true there
X, Y = upright(name, 0, 0)[0], None
_, _, W, H = (2 * v for v in head(name)['rect'])
Y = upright(name, 0, W - 1)[1]                                                    # upright: x from X over H px, y from Y over W px
file = lambda a, t: OUT / name / 'seen' / ('%s-%s.npy' % (slug(a), slug(t)))


def laid(cuts):
    """A function of the photograph's light with these upright cuts laid in: x, y, light."""
    def light(p):
        o = p.light.copy()
        px, py = p.at
        for x, y, a in cuts:
            h, w = a.shape[:2]
            x0, y0, x1, y1 = max(px, x), max(py, y), min(px + o.shape[1], x + w), min(py + o.shape[0], y + h)
            if x0 < x1 and y0 < y1:
                o[y0 - py:y1 - py, x0 - px:x1 - px] = a[y0 - y:y1 - y, x0 - x:x1 - x]
        return o
    return light


def photograph():
    import bench
    entry = {'renders': [MASTER[name]], 'turn': 1}
    if name == 'scarab':
        shutil.copyfile('G:/strehl-work/tb3-eye-and-hand/gs/owner-edits.json', H_ / 'scarab-edits.json')
        entry['settings'] = str(H_ / 'scarab-edits.json')
    (H_ / 'stacks.json').write_text(json.dumps({'stacks': {name: entry}}))
    return bench.stack(name)


def drawn(S, light, box, ev):
    from bench import develop
    return (np.asarray(develop(light, {'exposure': ev}, like=S).crop(box)) / 257).round().astype(np.uint8)


def develop_all():
    S = photograph()
    file('x', 'x').parent.mkdir(exist_ok=True)
    with render.held('develop-' + name, 14):
        for a in args or ARMS[name]:
            u = np.rot90(arm(name, a))[TRIM:-TRIM, TRIM:-TRIM]
            for t, ev in TONES.items():
                np.save(file(a, t), drawn(S, laid([(X + TRIM, Y + TRIM, u)]), (X, Y, H, W), ev))
            print(a, flush=True)


def spots(a, b, least=20, joined=9):
    """Places where two arms differ as shown: middle x, y of the window, px, most, and in which display."""
    d = np.stack([np.abs(np.load(file(a, t)).astype(int) - np.load(file(b, t))).max(2) for t in TONES])
    m = d.max(0) >= least
    m[:EDGE] = m[-EDGE:] = m[:, :EDGE] = m[:, -EDGE:] = False
    lab, n = nd.label(m, np.ones((3, 3)))
    size = nd.sum_labels(m, lab, np.arange(n + 1))
    keep = nd.binary_dilation((size >= joined)[lab] & m, np.ones((3, 3)), 4)      # places closer than 8 px are one
    lab, n = nd.label(keep)
    out = []
    for k, s in enumerate(nd.find_objects(lab), 1):
        w = np.where(lab[s] == k, d.max(0)[s], 0)
        y, x = np.average(np.indices(w.shape).reshape(2, -1), axis=1, weights=w.ravel() * (w.ravel() >= least))
        out.append((int(s[1].start + x), int(s[0].start + y), int((w >= least).sum()), int(w.max()), list(TONES)[int(np.array([np.where(lab[s] == k, e[s], 0).sum() for e in d]).argmax())]))
    return sorted(out, key=lambda q: -q[2] * q[3])


def cutout(im, x, y, half, z=3):
    p = np.pad(im[max(y - half, 0):y + half, max(x - half, 0):x + half], ((max(half - y, 0), 0), (max(half - x, 0), 0), (0, 0)))
    p = np.pad(p, ((0, 2 * half - p.shape[0]), (0, 2 * half - p.shape[1]), (0, 0)))
    return p.repeat(z, 0).repeat(z, 1)


def words(im, text, size=.45, colour=(255, 255, 0)):
    im = im.copy()
    cv2.putText(im, text, (4, 14), 0, size, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(im, text, (4, 14), 0, size, colour, 1, cv2.LINE_AA)
    return im


def shots_shown(S, where_, half=30):
    """Developed cuts of the single shot of the glint nearest to each upright x, y of the picture (or None): in one go."""
    m = np.load(OUT / name / 'measured.npz')
    up = np.array([upright(name, i, j) for i, j, _ in m['P']])
    out = []
    for x, y in where_:
        k = np.hypot(up[:, 0] - x, up[:, 1] - y).argmin()
        if np.hypot(*(up[k] - (x, y))) > 24:
            out.append(None)
            continue
        c = np.rot90(m['cuts'][k])
        gx, gy = up[k]
        light = laid([(gx - 48, gy - 47, c)])
        out.append([drawn(S, light, (x - half, y - half, 2 * half, 2 * half), ev) for ev in TONES.values()])
    return out


def sheet(places, a, b, out, hidden, half=30):
    """Each place: the single shot (black where there is none), then the two arms, at three displays."""
    r, key, rows = np.random.default_rng(613), [], []
    S = photograph()
    with render.held('blind-' + name, 14):
        shown = shots_shown(S, [(X + x, Y + y) for x, y, *_ in places], half)
    L = {q: [np.load(file(q, t)) for t in TONES] for q in (a, b)}
    for n, ((x, y, *_), s) in enumerate(zip(places, shown), 1):
        order = [a, b] if not hidden or r.random() < .5 else [b, a]
        key.append([int(X + x), int(Y + y), *order])
        cells = []
        for t in range(3):
            cells += [np.zeros((6 * half, 6 * half, 3), 'u1') if s is None else s[t].repeat(3, 0).repeat(3, 1)] + [cutout(L[q][t], x, y, half) for q in order] + [np.full((6 * half, 8, 3), 90, 'u1')]
        rows.append(np.pad(words(np.hstack(cells), '%d' % n if hidden else '%d  %d,%d' % (n, X + x, Y + y)), ((0, 6), (0, 0), (0, 0)), constant_values=90))
    for k in range(0, len(rows), 6):
        cv2.imwrite(str(out) + '-%d.png' % (k // 6 + 1), np.vstack(rows[k:k + 6])[..., ::-1])
    return key


if what == 'develop':
    develop_all()
elif what == 'seen':
    s = spots(*args[:2])
    print('%s: %s against %s: %d places where the shown pictures differ, %d px; by the display where most: %s' % (
        name, *args[:2], len(s), sum(q[2] for q in s), {t: sum(q[4] == t for q in s) for t in TONES}))
    u = np.abs(np.load(file(args[0], 'as developed')).astype(int) - np.load(file(args[1], 'as developed'))).max(2)[EDGE:-EDGE, EDGE:-EDGE] >= 20
    lab, n = nd.label(nd.binary_dilation(nd.binary_opening(u, np.ones((2, 2))), np.ones((3, 3)), 4))
    print('   as developed alone: %d places' % n)
    for x, y, n, most, t in s[:12]:
        print('   %d,%d  %d px, most %d of 255, %s' % (X + x, Y + y, n, most, t))
elif what == 'places':
    out, *at = args
    at = [tuple(map(int, q.split(','))) for q in at]
    S = photograph()
    with render.held('places-' + name, 14):
        shown = shots_shown(S, at, 24)
    L = {q: [np.load(file(q, t)) for t in TONES] for q in ARMS[name]}
    rows = []
    for (x, y), s in zip(at, shown):
        bars = [np.hstack([np.zeros((144, 144, 3), 'u1') if s is None else s[t].repeat(3, 0).repeat(3, 1), *[cutout(L[q][t], x - X, y - Y, 24) for q in ARMS[name]]]) for t in range(3)]
        rows.append(np.pad(words(np.vstack(bars), '%d,%d' % (x, y)), ((0, 8), (0, 8), (0, 0)), constant_values=90))
    across = 2 if name == 'dragonfly' else 1
    rows += [np.zeros_like(rows[0])] * (-len(rows) % across)
    cv2.imwrite(out, np.vstack([np.hstack(rows[k:k + across]) for k in range(0, len(rows), across)])[..., ::-1])
    print('columns: the single shot,', ', '.join(ARMS[name]), '| rows:', ', '.join(TONES))
elif what in ('blind', 'tell'):
    a, b, n = args[:3]
    stem = OUT / name / ('blind-%s-%s' % (slug(a), slug(b)))
    if what == 'blind':
        s = spots(a, b)
        k = np.random.default_rng(2026).choice(len(s), min(int(n), len(s)), replace=False)
        pathlib.Path(str(stem) + '-key.json').write_text(json.dumps(sheet([s[i] for i in sorted(k)], a, b, stem, True)))
        print(len(s), 'places,', len(k), 'on the sheets', stem)
    else:
        key, said = json.loads(pathlib.Path(str(stem) + '-key.json').read_text()), n
        count = {}
        for (x, y, *order), c in zip(key, said, strict=True):
            v = 'alike' if c == '=' else 'better: ' + order['AB'.index(c)]
            count[v] = count.get(v, 0) + 1
            print('%d,%d %s' % (x, y, v))
        print(count)
elif what == 'noises':
    a, b = args[:2] if args else ('today', 'round 2')
    A, B_ = (np.rot90(arm(name, q)) for q in (a, b))
    dn = np.maximum(np.maximum(A, B_)[..., 1], 0) * 14848
    s = np.sqrt(1.7795560359954834 + .40400001406669617 * dn) / 14848              # one plane's noise by the injected model
    m = (np.abs(A - B_).max(2) > 4 * s)
    m[:EDGE] = m[-EDGE:] = m[:, :EDGE] = m[:, -EDGE:] = False
    whole = m.mean()
    m = nd.binary_dilation(nd.binary_opening(m, np.ones((2, 2))), np.ones((3, 3)), 4)
    lab, n = nd.label(m)
    d = np.stack([np.abs(np.load(file(a, t)).astype(int) - np.load(file(b, t))).max(2) for t in TONES]).max(0)
    total = nd.sum_labels(d, lab, np.arange(1, n + 1))
    mid = nd.center_of_mass(d * m, lab, np.arange(1, n + 1))
    first = np.argsort(-total)[:12]
    places = [(int(mid[k][1]), int(mid[k][0])) for k in first]
    print('%s: %d places over four noises apart, %.3f %% of the picture\'s px' % (name, n, 100 * whole))
    sheet(places, a, b, OUT / name / 'noises', False)
    for k, (x, y) in zip(first, places):
        print('   %d,%d  shown difference summed %d' % (X + x, Y + y, total[k]))

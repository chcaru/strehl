"""Places chosen by rule, seen through Develop, and the sheets.
    python -B places.py develop <subject>     every arm at three displays
    python -B places.py pick <subject>        the twelve largest differences between the rule with the guard and the rule without the layer; and eighteen at random where today and these two differ by over four noises. Writes picks.json
    python -B places.py sheets <subject>      the twelve with their names; the eighteen with the arms hidden as A, B, C, and the key
    python -B places.py show <subject> <out.png> <x,y> ...    these places, every arm (needs the cuts of shots.py)
    python -B places.py tell <subject> <answers.json>         the judge's words, the key put to them
Displays: as developed, 2.5 stops darker, 2 stops brighter. The scarab at its owner's settings, the others at Strehl's plain ones."""
import shutil

import cv2
from scipy import ndimage as nd

from fin import *

H_ = OUT / 'home'
H_.mkdir(parents=True, exist_ok=True)
os.environ['BENCH_STORE'], os.environ['BENCH_PROGRAM'] = str(H_), PROGRAM
MASTER = {'scarab': 'G:/strehl-work/qf-glintring/out/unset-gs/master.tiff', 'dragonfly': 'G:/strehl-work/qf-glintring/out/unset-dfly/master.tiff', 'beetle': 'G:/strehl-work/qf-pitfloor/masters/be-off/master.tiff'}
OWN = {'scarab': .5, 'dragonfly': 0., 'beetle': 0.}
TONES = {'as developed': 0., 'dark': -2.5, 'bright': 2.}
TRIM, EDGE = 112, 500
BLIND = ('today', 'rule, guard', 'rule, no layer')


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


def photograph(name):
    import bench
    entry = {'renders': [MASTER[name]], 'turn': 1}
    if name == 'scarab':
        shutil.copyfile('G:/strehl-work/tb3-eye-and-hand/gs/owner-edits.json', H_ / 'scarab-edits.json')
        entry['settings'] = str(H_ / 'scarab-edits.json')
    (H_ / 'stacks.json').write_text(json.dumps({'stacks': {name: entry}}))
    return bench.stack(name)


def drawn(name, S, light, box, tone):
    from bench import develop
    return (np.asarray(develop(light, {'exposure': OWN[name] + TONES[tone]}, like=S).crop(box)) / 257).round().astype(np.uint8)


seen = lambda name, a, t: np.load(OUT / name / 'seen' / ('%s-%s.npy' % (slug(a), slug(t))))
noise = lambda v: np.sqrt(1.7795560359954834 + .40400001406669617 * np.maximum(v, 0) * 14848) / 14848


def square(im, x, y, half, z):
    p = np.pad(im, ((half, half), (half, half), (0, 0)))[y:y + 2 * half, x:x + 2 * half]
    return p.repeat(z, 0).repeat(z, 1)


def words(im, t, at=(4, 14), size=.45):
    cv2.putText(im, t, at, 0, size, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(im, t, at, 0, size, (255, 255, 0), 1, cv2.LINE_AA)
    return im


def shown_shots(name, S, at, half):
    """Each place's sharp shot at the three displays, and its plane. Inside a hold."""
    out = []
    for x, y in at:
        z = np.load(OUT / name / 'cuts' / ('%d-%d.npz' % (x, y)))
        light = laid([(x - 75, y - 75, z['cut'])])
        out.append(({t: drawn(name, S, light, (x - half, y - half, 2 * half, 2 * half), t) for t in TONES}, int(z['plane'])))
    return out


def block(name, L, shot, x, y, cols, labels, half, z):
    """One place: a row a display, a column a picture."""
    X, Y = corner(name)
    rows = []
    for t in TONES:
        cells = [shot[t].repeat(z, 0).repeat(z, 1)] + [square(L[a][t], x - X, y - Y, half, z) for a in cols]
        rows.append(np.hstack([np.pad(c, ((0, 3), (0, 3), (0, 0)), constant_values=90) for c in cells]))
    im = np.vstack(rows).copy()
    for k, t in enumerate(labels):
        words(im, t, (4 + k * (2 * half * z + 3), 14))
    return im


def develop_all(name):
    S = photograph(name)
    X, Y = corner(name)
    _, _, w, h = (2 * v for v in head(name)['rect'])
    (OUT / name / 'seen').mkdir(exist_ok=True)
    with render.held('develop-' + name, 14):
        for a in ARMS[name]:
            u = up(arm(name, a))[TRIM:-TRIM, TRIM:-TRIM]
            for t in TONES:
                np.save(OUT / name / 'seen' / ('%s-%s.npy' % (slug(a), slug(t))), drawn(name, S, laid([(X + TRIM, Y + TRIM, u)]), (X, Y, h, w), t))
    print(name, 'developed', flush=True)


def regions(name, some):
    """Places where any two of these arms differ by over four noises of one plane at that light: middle x, y; ranked by the difference as shown, summed over the three displays' greatest."""
    A = [up(arm(name, a)) for a in some]
    s = noise(np.max([a[..., 1] for a in A], 0))
    far = np.zeros(s.shape, bool)
    d = np.zeros(s.shape, int)
    L = [[seen(name, a, t).astype(int) for t in TONES] for a in some]
    for i in range(len(A)):
        for j in range(i):
            far |= np.abs(A[i] - A[j]).max(2) > 4 * s
            d = np.maximum(d, np.max([np.abs(p - q).max(2) for p, q in zip(L[i], L[j])], 0))
    far[:EDGE] = far[-EDGE:] = far[:, :EDGE] = far[:, -EDGE:] = False
    share = far.mean()
    m = nd.binary_dilation(nd.binary_opening(far, np.ones((2, 2))), np.ones((3, 3)), 4)
    lab, n = nd.label(m)
    k = np.arange(1, n + 1)
    total, mid = nd.sum_labels(d, lab, k), nd.center_of_mass(d * m + 1e-6 * m, lab, k)
    # A long joined area is shown at its greatest difference, not at a middle that may lie outside it.
    size, spot = nd.sum_labels(m, lab, k), nd.maximum_position(nd.uniform_filter(d.astype('f4'), 9) * m, lab, k)
    X, Y = corner(name)
    out = [[int(X + q[1]), int(Y + q[0]), int(t), int(z)] for (c, p, t, z) in zip(mid, spot, total, size) for q in [p if z > 1500 else c]]
    print('%s: %s: %d places over four noises apart, %.3f %% of the window\'s px' % (name, ' / '.join(some), n, 100 * share), flush=True)
    return sorted(out, key=lambda q: -q[2])


if __name__ == '__main__':
    what, name, *args = sys.argv[1:]
    file = OUT / name / 'picks.json'
    if what == 'develop':
        develop_all(name)
    elif what == 'pick':
        first = regions(name, ('rule, guard', 'rule, no layer'))[:12]
        r = regions(name, BLIND)
        k = np.random.default_rng(1225).choice(len(r), min(18, len(r)), replace=False)
        file.write_text(json.dumps({'twelve': first, 'random': [r[i] for i in sorted(k)]}))
        for w, some in json.loads(file.read_text()).items():
            print(' ', w, ' '.join('%d,%d' % tuple(p[:2]) for p in some))
    elif what in ('sheets', 'show'):
        half, z = 30, 3
        L = {a: {t: seen(name, a, t) for t in TONES} for a in ARMS[name]}
        S = photograph(name)
        if what == 'show':
            out, *at = args
            sets = {None: [tuple(map(int, p.split(','))) for p in at]}
        else:
            sets = {w: [tuple(p[:2]) for p in v] for w, v in json.loads(file.read_text()).items()}
        with render.held('places-' + name, 14):
            shots = {w: shown_shots(name, S, at, half) for w, at in sets.items()}
        key, rng = [], np.random.default_rng(77)
        for w, at in sets.items():
            blocks = []
            for n, ((x, y), (shot, q)) in enumerate(zip(at, shots[w]), 1):
                if w == 'random':
                    cols = [BLIND[i] for i in rng.permutation(3)]
                    key.append([x, y, *cols])
                    blocks.append(block(name, L, shot, x, y, cols, ['%d  single shot' % n, 'A', 'B', 'C'], half, 4))
                else:
                    cols = [a for a in ARMS[name] if a != REF] if w == 'twelve' else list(ARMS[name])
                    blocks.append(block(name, L, shot, x, y, cols, ['%d  %d,%d  shot %d' % (n, x, y, q), *cols], half, z))
            per = {'random': 2, 'twelve': 2, None: 2}[w]
            for k in range(0, len(blocks), per):
                b = [np.pad(v, ((0, 14), (0, 0), (0, 0))) for v in blocks[k:k + per]]
                to = {'random': OUT / name / ('blind-%d.png' % (k // per + 1)), 'twelve': OUT / name / ('twelve-%d.png' % (k // per + 1))}.get(w) or pathlib.Path(args[0]).with_stem(pathlib.Path(args[0]).stem + '-%d' % (k // per + 1))
                cv2.imwrite(str(to), np.vstack(b)[..., ::-1])
        if key:
            (OUT / name / 'blind-key.json').write_text(json.dumps(key))
        print(name, 'sheets written', flush=True)
    elif what == 'tell':
        key, said = json.loads((OUT / name / 'blind-key.json').read_text()), json.loads(pathlib.Path(args[0]).read_text())
        said = said[name] if name in said else said
        best, worst = {}, {}
        for n, (x, y, *cols) in enumerate(key, 1):
            v = said[str(n)]
            b, w = ([cols['ABC'.index(c)] for c in v[k]] for k in ('best', 'worst'))
            for d, some in ((best, b), (worst, w)):
                for a in some or ['all alike']:
                    d[a] = d.get(a, 0) + 1
            print('%2d %d,%d  best: %s | worst: %s | %d px from a side | %s' % (n, x, y, ' + '.join(b) or '-', ' + '.join(w) or '-', cut_edge(name, x, y), v.get('why', '')))
        print(name, 'best', best, '| worst', worst)

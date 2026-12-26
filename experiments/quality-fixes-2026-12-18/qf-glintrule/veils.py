"""Veils: a copy, for three arms and three subjects, of the reviewer's measure (reviews/qf-joinblack/round3/truth.py and colour.py), which is written for his own folder.
    python -B veils.py <subject> [again]
For each arm of the rule: every patch of 25 px or more whose smoothed colour it changes by over 25 of 255 against today. The truth is the kept plane with the most fine detail round the patch, developed as the pictures are.
  veil added       the arm lies over 25 of 255 above that plane there, today at most 12
  veil taken away  the other way round
His ten places of the dragonfly are read apart, for every arm over the same px.
From a plane's light to the master's: a 3 x 3 matrix fitted on this subject's single sharp shots against their own planes.
Checks: on the scarab and the dragonfly the arm without the layer must give the reviewer's counts; patches with a sharp shot of their own are judged by it too; and twelve made veils laid on today's picture in the dark must all be found."""
import collections

sys_ = __import__('sys')
exec(open(__import__('pathlib').Path(__file__).with_name('places.py'), encoding='utf-8').read().split("if __name__ == '__main__':")[0])
from mine import guard                                                           # noqa: E402

name, again = sys.argv[1], 'again' in sys.argv
RULES = ('rule', 'rule, guard', 'rule, no layer')
SHOWN = ('today', 'today, guard', *RULES, REF)
TEN_ = [(2720, 3514), (1670, 1956), (2826, 3564), (2824, 3484), (2726, 3584), (2722, 2874), (1706, 2590), (2690, 2874), (2814, 3428), (2392, 4741)]
guard(6)
H0 = head(name)
_, _, w_, h_ = H0['rect']
X0, Y0 = corner(name)
WIDE, HIGH = 2 * h_, 2 * w_
full = lambda a: cv2.GaussianBlur(np.asarray(a, 'f4'), (0, 0), 2)
col = lambda a: full(a) - full(a).mean(2, keepdims=True)


def three(fr, f):
    """A plane's own colours on the merge's grid, upright: red, the two greens' mean, blue."""
    a, n = [], w_ * h_
    for at, listed, _ in fr['blocks'][:4]:
        f.seek(at)
        if listed > n:
            v = np.frombuffer(f.read(4 * n), '<f4')
        else:
            b = f.read(2 * n + 8 * listed)
            v = np.frombuffer(b, '<u2', n).astype('f4')
            v[np.frombuffer(b, '<u4', listed, 2 * n)] = np.frombuffer(b, '<f4', listed, 2 * n + 4 * listed)
        a.append(v.reshape(h_, w_))
    return np.rot90(np.stack([a[0], .5 * (a[1] + a[2]), a[3]], -1))


def glints():
    if name == 'beetle':
        z = np.load(OUT / name / 'glints.npz')
        P, cuts = z['P'], z['cuts']
    else:
        P = np.load(R3 / name / 'found.npz')['P']
        cuts = np.zeros((len(P), 96, 96, 3), 'f4')
        for f in (R3 / name / 'part').glob('*.npz'):
            z = np.load(f)
            if len(z['which']):
                cuts[z['which']] = z['cuts']
    return np.array([(*upright(name, i, j), q) for i, j, q in P]), np.rot90(cuts, axes=(1, 2))


def patches(v, base):
    lab, _ = nd.label(np.abs(col(v) - base).max(2) > 25)
    size = np.bincount(lab.ravel())
    box, out = nd.find_objects(lab), []
    for i in np.argsort(-size[1:]) + 1:
        if size[i] < 25:
            break
        yy, xx = np.nonzero(lab[box[i - 1]] == i)
        x, y = int(np.median(xx)) + box[i - 1][1].start, int(np.median(yy)) + box[i - 1][0].start
        out.append((min(max(x, 42), WIDE - 42), min(max(y, 42), HIGH - 42), int(i), int(size[i])))
    return lab, out


V = {a: seen(name, a, 'as developed') for a in SHOWN}
base = col(V['today'])
made = V['today'].copy()
dark = nd.maximum_filter(full(V['today']).max(2), 41) < 60
rng, laid_at = np.random.default_rng(12), []
yy, xx = np.nonzero(dark[60:-60, 60:-60])
for k in rng.permutation(len(xx)):
    x, y = int(xx[k]) + 60, int(yy[k]) + 60
    if len(laid_at) < 12 and all(np.hypot(x - a, y - b) > 90 for a, b in laid_at):
        laid_at.append((x, y))
        r = np.hypot(*np.mgrid[-24:25, -24:25])
        c = made[y - 24:y + 25, x - 24:x + 25]
        c[:] = np.clip(c + np.exp(-(r / 14) ** 4)[..., None] * (0, 90, 110), 0, 255).astype('u1')
V['made veils'] = made
G_, C_ = glints()
found = {a: patches(V[a], base) for a in (*RULES, 'made veils')}
L = sorted({p[:2] for _, some in found.values() for p in some})
pick = [k for k in np.random.default_rng(3).permutation(len(G_)) if 60 < G_[k][0] - X0 < WIDE - 60 and 60 < G_[k][1] - Y0 < HIGH - 60][:60]
c = OUT / name / 'veils.npz'
if not c.exists() or again:
    cube, pairs = np.zeros((len(H0['frames']), len(L), 40, 40, 3), 'f4'), []
    with open(KEPT[name] / 'planes.bin', 'rb') as f:
        for i, fr in enumerate(H0['frames']):
            g = three(fr, f)
            for j, (x, y) in enumerate(L):
                cube[i, j] = g[y // 2 - 20:y // 2 + 20, x // 2 - 20:x // 2 + 20]
            for k in pick:
                x, y, q = G_[k]
                if q == fr['plane']:
                    ax, ay = x - 48 - X0, y - 47 - Y0                             # the cut's corner in the window
                    ox, oy = ax % 2, ay % 2
                    s = C_[k][oy:oy + 94, ox:ox + 94].reshape(47, 2, 47, 2, 3).mean((1, 3))
                    pairs.append((g[(ay + oy) // 2:(ay + oy) // 2 + 47, (ax + ox) // 2:(ax + ox) // 2 + 47].reshape(-1, 3), s.reshape(-1, 3)))
    a, b = (np.concatenate(v).astype('f8') for v in zip(*pairs))
    w = 1 / (a.sum(1) + 300)
    for _ in range(8):
        M = np.linalg.lstsq(a * w[:, None], b * w[:, None], rcond=None)[0]
        e = np.abs(b - a @ M).sum(1) / (a.sum(1) + 300)
        w = 1 / (a.sum(1) + 300) / (1 + (e / np.median(e)) ** 2)
    np.savez(c, cube=cube, L=np.array(L), M=M)
    print(name, 'the matrix times 1e5', np.round(M * 1e5, 2).tolist(), 'typical error %.3f of the light' % np.median(np.abs(b - a @ M).sum(1) / np.abs(b).sum(1)), 'from', len(pairs), 'shots', flush=True)
z = np.load(c)
cube, M = z['cube'], z['M']
assert [tuple(p) for p in z['L']] == L
S = photograph(name)
truth = {}


def sharp(x, y, q):
    """The plane that is sharp round the patch q (80 px box), and its smoothed picture."""
    if (x, y) not in truth:
        j = L.index((x, y))
        g = cube[:, j, ..., 1]
        hp = np.stack([v - cv2.blur(v, (5, 5)) for v in g]) / np.sqrt(np.maximum(g, 0) + 50)
        near = nd.binary_dilation(q[::2, ::2], iterations=8)
        k = int(nd.gaussian_filter1d(np.array([np.percentile(np.abs(v[near]), 90) for v in hp]), 1.5).argmax())
        ex, ey = x - x % 2, y - y % 2
        box = (ex + X0 - 40, ey + Y0 - 40, 80, 80)
        im = drawn(name, S, laid([(*box[:2], (cube[k, j] @ M).astype('f4').repeat(2, 0).repeat(2, 1))]), box, 'as developed')
        truth[x, y] = H0['frames'][k]['plane'], full(im), im
    return truth[x, y]


told, worst = {}, {}
with render.held('veils-' + name, 14):
    for a, (lab, some) in found.items():
        n, judged = collections.Counter(), collections.Counter()
        worst[a], wrong = [], []
        for x, y, i, size in some:
            ex, ey = x - x % 2, y - y % 2
            s = np.s_[ey - 40:ey + 40, ex - 40:ex + 40]
            q = lab[s] == i
            if not q.any():
                continue
            k, t, _ = sharp(x, y, q)
            off = {b: float(np.median(np.abs(full(V[b][s]) - t).max(2)[q])) for b in {a, *SHOWN}}
            over = {b: float(np.median(full(V[b][s]).mean(2)[q]) - np.median(t.mean(2)[q])) for b in {a, *SHOWN}}
            v = 'nearer' if off[a] < off['today'] - 8 else 'farther' if off[a] > off['today'] + 8 else 'alike'
            n[v] += 1
            n[v + ' px'] += size
            if v == 'farther':
                wrong.append((size * (off[a] - off['today']), x + X0, y + Y0, size, k, {b: '%.0f %+.0f' % (off[b], over[b]) for b in off}, cut_edge(name, x + X0, y + Y0)))
            if over[a] > 25 and over['today'] <= 12:
                n['veils added'] += 1
                n['veils added px'] += size
                worst[a].append((size * over[a], x + X0, y + Y0, size, k, {b: '%+.0f' % u for b, u in over.items()}, cut_edge(name, x + X0, y + Y0)))
            if over[a] <= 12 and over['today'] > 25:
                n['veils taken away'] += 1
                n['veils taken away px'] += size
            d = np.hypot(G_[:, 0] - x - X0, G_[:, 1] - y - Y0)
            g = int(d.argmin())
            if a == 'rule, no layer' and d[g] < 30:
                gx, gy = G_[g][0] - 48 - X0, G_[g][1] - 47 - Y0
                if gx >= 0 and gy >= 0 and gx + 96 <= WIDE and gy + 96 <= HIGH:
                    m = lab[gy:gy + 96, gx:gx + 96] == i
                    if m.sum() >= 15:
                        o = full(drawn(name, S, laid([(gx + X0, gy + Y0, C_[g])]), (gx + X0, gy + Y0, 96, 96), 'as developed'))
                        e = [float(np.median(np.abs(full(V[b][gy:gy + 96, gx:gx + 96]) - o).max(2)[m])) for b in ('today', a)]
                        judged[v, 'nearer' if e[1] < e[0] - 8 else 'farther' if e[1] > e[0] + 8 else 'alike'] += 1
        print('%s, %s: %d patches %s' % (name, a, len(some), dict(n)), flush=True)
        for _, *p in sorted(worst[a], reverse=True):
            print('   veil added at %d,%d, %d px; sharp plane %d; lighter than it: %s; %d px from a side' % tuple(p))
        for _, *p in sorted(wrong, key=lambda p: -p[0])[:24]:
            print('   farther at %d,%d, %d px; sharp plane %d; off it, lighter than it: %s; %d px from a side' % tuple(p))
        if judged:
            print('   planes against single shots:', dict(judged))
        told[a] = worst[a]
    if name == 'dragonfly':
        lab, some = found['rule, no layer']
        for x, y in TEN_:
            u = x - X0, y - Y0
            p = min(some, key=lambda p: np.hypot(p[0] - u[0], p[1] - u[1]))
            ex, ey = p[0] - p[0] % 2, p[1] - p[1] % 2
            s = np.s_[ey - 40:ey + 40, ex - 40:ex + 40]
            q = lab[s] == p[2]
            k, t, _ = sharp(*p[:2], q)
            print('ten: %d,%d (%d px, plane %d, found %.0f px off): off the sharp plane, lighter than it: ' % (x, y, p[3], k, np.hypot(p[0] - u[0], p[1] - u[1])), ' | '.join('%s %.0f %+.0f' % (b, np.median(np.abs(full(V[b][s]) - t).max(2)[q]), np.median(full(V[b][s]).mean(2)[q]) - np.median(t.mean(2)[q])) for b in SHOWN), flush=True)
json.dump({a: [[*p[1:5]] for p in sorted(v, reverse=True)] for a, v in told.items()}, open(OUT / name / 'veils.json', 'w'))
print(name, 'made veils laid at', [(x + X0, y + Y0) for x, y in laid_at])

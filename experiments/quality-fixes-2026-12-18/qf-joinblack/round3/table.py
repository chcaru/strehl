"""The arms of a subject in one table, from the finished pictures. Green, as the window lane measured.
    python -B table.py <scarab|dragonfly>
Must fail: the arms "made: ..." below."""
import cv2
from scipy import ndimage as nd

from fin import *

name = sys.argv[1]
here = OUT / name
F = np.load(here / 'found.npz')
P, ok, near, own = (F[k] for k in ('P', 'ok', 'near', 'own'))
b3 = lambda g: cv2.blur(np.ascontiguousarray(g), (3, 3))
cuts, C, S, shot = np.zeros((len(P), 96, 96, 3), 'f4'), {}, {}, {}
arms = list(ARMS[name])
K = 24
h_, v_ = own.shape
cut = lambda a: a[:h_ * K, :v_ * K].reshape(h_, K, v_, K).mean((1, 3), dtype=np.float64)
cov = lambda a, b: cut(a * b) - cut(a) * cut(b)


def fine(a, floor=20 / 14848):
    g = lambda s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s)
    b = g(2.5)
    return (g(.7) - b) / (np.maximum(b, 0) + floor)


F_ = {a: fine(arm(name, a)[..., 1]) for a in arms} if name == 'scarab' else {}
V_ = {a: cov(f, f) for a, f in F_.items()}
for a in arms:
    C[a], S[a] = np.zeros(own.shape), np.zeros(own.shape)
for f in (here / 'part').glob('*.npz'):
    d = np.load(f)
    q, m = int(f.stem), own == int(f.stem)
    if len(d['which']):
        cuts[d['which']] = d['cuts']
    if F_:
        z = d['fine'].astype('f4')
        va = cov(z, z)
    for a in arms:
        if F_:
            c = cov(F_[a], z)
            C[a][m], S[a][m] = (c / np.sqrt(np.maximum(va * V_[a], 1e-30)))[m], (c / np.maximum(va, 1e-30))[m]
        elif 'alike ' + a in d.files:
            C[a][m], S[a][m] = d['alike ' + a], d['size ' + a]
        else:
            C.pop(a, None)
    for k in d.files:
        if k.startswith('line '):
            shot[k[5:]] = d[k], q
A = {a: arm(name, a) for a in arms}
made = A['today'].copy()                                                          # must fail: every glint's core held to half its top
for i, j, _ in P:
    c = made[i - 8:i + 9, j - 8:j + 9]
    np.minimum(c, c.max() / 2, out=c)
A['made: cores cut to half'] = made
top = lambda m: b3(m[..., 1])[42:54, 42:54].max()
root = lambda v: np.sqrt(np.clip(v, 0, None))
base = np.array([top(c) for c in cuts])
at = lambda v: [v[i - 48:i + 48, j - 48:j + 48] for i, j, _ in P]


def area(m, lev=None):
    m = b3(m[..., 1])
    z = m[42:54, 42:54]
    a, b = np.unravel_index(z.argmax(), z.shape)
    lab, _ = nd.label(m >= z.max() / 2)
    return (lab == lab[42 + a, 42 + b]).sum()


tops, light, far, wide, dark = {}, {}, {}, {}, {}
for a, v in A.items():
    c = at(v)
    tops[a] = np.array([top(m) for m in c])
    s = np.s_[36:61, 36:61]
    light[a] = np.array([m[s][..., 1].sum() / q[s][..., 1].sum() for m, q in zip(c, cuts)])
    far[a] = np.array([np.sqrt(np.mean((root(m[s]) - root(q[s])) ** 2) / np.mean(root(q[s]) ** 2)) for m, q in zip(c, cuts)])
    wide[a] = np.array([area(m) for m in c]) / np.array([area(q) for q in cuts])
    e, k = np.s_[200:-200, 200:-200], []
    for c in range(3):
        z = v[..., c]
        n = np.stack([np.roll(z, 1, 0), np.roll(z, -1, 0), np.roll(z, 1, 1), np.roll(z, -1, 1)]).min(0)
        k.append(int(((z < .4 * n) & (n > 500 / 14848))[e].sum()))
    dark[a] = k
print('%s: %d glints; single shots as today joins them, restored without a layer' % (name, len(P)))
print('%-26s | top over the shot\'s: middle, 5 %%, under 0.7 at | dimmer by over a tenth than today, brighter | light in 12 px: middle, 5 %% | distance of the roots: middle, 95 %% | nearer than today, farther (by 0.02) | area over the shot\'s | tiles that fail near glints, elsewhere | dark specks R G B' % 'arm')
for a in A:
    r, t = tops[a] / base, tops[a] / tops['today']
    bad = ((C[a] < .5) | (S[a] < .5)) & ok if a in C else None
    print('%-26s | %.2f %.2f %3d | %3d %3d | %.2f %.2f | %.3f %.3f | %3d %3d | %.2f | %s | %s' % (
        a, np.median(r), np.quantile(r, .05), (r < .7).sum(), (t < .9).sum(), (t > 1.1).sum(), np.median(light[a]), np.quantile(light[a], .05), np.median(far[a]), np.quantile(far[a], .95),
        (far[a] < far['today'] - .02).sum(), (far[a] > far['today'] + .02).sum(), np.median(wide[a]), '-' if bad is None else '%d, %d' % ((bad & near).sum(), (bad & ~near).sum()), dark[a]))
np.savez(here / 'measured.npz', P=P, base=base, **{'top ' + a: v for a, v in tops.items()}, **{'far ' + a: v for a, v in far.items()}, **{'light ' + a: v for a, v in light.items()}, cuts=cuts)
i, j = where(name, *LOST[name])
z, q = shot['lost glint']
s = np.s_[i - 9:i + 10, j - 9:j + 10]
most = lambda m: 65535 * b3(m[..., 1])[1:-1, 1:-1].max()
print('\nthe glint that today wipes out, %d,%d, plane %d, %d px from the nearest side: brightest 3 x 3 px in 65535ths of white, and over the shot\'s %.0f: ' % (*LOST[name], q, cut_edge(name, *LOST[name]), most(z[66:85, 66:85])), ' | '.join('%s %.0f %.2f' % (a, most(A[a][s]), most(A[a][s]) / most(z[66:85, 66:85])) for a in arms))
if name == 'scarab':
    print('\nthe window lane\'s ten places: green within 12 px over the shot\'s / distance of the roots')
    print('%-12s' % 'place', ' | '.join(arms))
    for x, y in TEN:
        q = np.load(B / ('fin/first/scarab/shot-%d-%d.npy' % (x, y)))
        X, Y = 3584, 3916
        cy, cx = min(75, y - Y), min(75, x - X)
        q = q[cy - 12:cy + 13, cx - 12:cx + 13]
        row = []
        for a in arms:
            p = np.rot90(A[a])[y - Y - 12:y - Y + 13, x - X - 12:x - X + 13]
            row.append('%.2f / %.2f' % (p[..., 1].sum() / q[..., 1].sum(), np.sqrt(np.mean((root(p) - root(q)) ** 2) / np.mean(root(q) ** 2))))
        print('%-12s' % ('%d,%d' % (x, y)), ' | '.join(row), '| %d px from the nearest side' % cut_edge(name, x, y))
else:
    hp = lambda p, i, j: (lambda q: q - nd.gaussian_filter(q, 1.5))(p[i - 30:i + 31, j - 30:j + 31, 1].astype(float))[24:37, 24:37]
    print('\nfine structure within 6 px: share of the picture without the layer | share of the single shot')
    for word, (x, y) in LINES.items():
        i, j = where(name, x, y)
        o, (z, q) = hp(A['today, layer off'], i, j), shot[word]
        z = hp(z, 75, 75)
        print(word, (x, y), 'plane %d, %d px from the nearest side:' % (q, cut_edge(name, x, y)), ' | '.join('%s %.2f %.2f' % (a, (hp(A[a], i, j) * o).sum() / (o * o).sum(), (hp(A[a], i, j) * z).sum() / (z * z).sum()) for a in arms))
    worst = np.argsort(np.log(tops['round 2, layer off'] / base))[:8]
    print('the worst glints of round 2 without the layer, by top over the shot\'s:')
    for k in worst:
        print('  ', upright(name, *P[k, :2]), 'plane', P[k, 2], cut_edge(name, *upright(name, *P[k, :2])), 'px from a side', ' | '.join('%s %.2f' % (a, tops[a][k] / base[k]) for a in arms))

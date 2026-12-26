"""The brief's measures by arm, for one subject, from the finished arrays. Green.
    python -B table.py <scarab|dragonfly|beetle>        needs arms.py, and the cuts of shots.py
Must fail: "made: cores cut to half" for the tops."""
import cv2
from scipy import ndimage as nd

from fin import *

name = sys.argv[1]
b3 = lambda g: cv2.blur(np.ascontiguousarray(g), (3, 3))
A = {a: arm(name, a) for a in ARMS[name]}
if name == 'beetle':
    d = np.load(OUT / name / 'glints.npz')
    P, cuts = d['P'], d['cuts']
else:
    P = np.load(R3 / name / 'found.npz')['P']
    cuts = np.zeros((len(P), 96, 96, 3), 'f4')
    for f in (R3 / name / 'part').glob('*.npz'):
        z = np.load(f)
        if len(z['which']):
            cuts[z['which']] = z['cuts']
made = A['today'].copy()
for i, j, _ in P:
    c = made[i - 8:i + 9, j - 8:j + 9]
    np.minimum(c, c.max() / 2, out=c)
A['made: cores cut to half'] = made
top = lambda m: b3(m[..., 1])[42:54, 42:54].max()
root = lambda v: np.sqrt(np.clip(v, 0, None))
base = np.array([top(c) for c in cuts])
ok = base > 0
s = np.s_[36:61, 36:61]
T = {}
print('%s: %d glints. Top over the sharp shot\'s: middle, lowest 5 %%, under 0.7 | dimmer than today by over a tenth, brighter | light within 12 px | distance of the roots | lone dark px R G B' % (name, ok.sum()))
for a, v in A.items():
    c = [v[i - 48:i + 48, j - 48:j + 48] for i, j, _ in P]
    T[a] = np.array([top(m) for m in c])
    r, t = (T[a] / base)[ok], (T[a] / T['today'])[ok]
    light = np.array([m[s][..., 1].sum() / q[s][..., 1].sum() for m, q in zip(c, cuts)])[ok]
    far = np.array([np.sqrt(np.mean((root(m[s]) - root(q[s])) ** 2) / np.mean(root(q[s]) ** 2)) for m, q in zip(c, cuts)])[ok]
    dark = []
    for k in range(3):
        z = v[..., k]
        n = np.stack([np.roll(z, 1, 0), np.roll(z, -1, 0), np.roll(z, 1, 1), np.roll(z, -1, 1)]).min(0)
        dark.append(int(((z < .4 * n) & (n > 500 / 14848))[200:-200, 200:-200].sum()))
    print('%-24s | %.2f %.2f %3d | %3d %3d | %.2f | %.3f | %s' % (a, np.median(r), np.quantile(r, .05), (r < .7).sum(), (t < .9).sum(), (t > 1.1).sum(), np.median(light), np.median(far), dark))
np.savez(OUT / name / 'tops.npz', P=P, base=base, **T)
del A['made: cores cut to half']
show = lambda f: ' | '.join('%s %s' % (a, f(v)) for a, v in A.items())


def shot(x, y):
    z = np.load(OUT / name / 'cuts' / ('%d-%d.npz' % (x, y)))
    return z['cut'], int(z['plane'])


def cut(v, x, y, r):
    X, Y = corner(name)
    return up(v)[y - Y - r:y - Y + r + 1, x - X - r:x - X + r + 1]


hp = lambda c: (lambda q: q - nd.gaussian_filter(q, 1.5))(c[..., 1].astype(float))[24:37, 24:37]
for word, (x, y) in LINES[name].items():
    z, q = shot(x, y)
    o, z = hp(cut(A[REF], x, y, 30)), hp(z[45:106, 45:106])
    print('line %s %d,%d plane %d, %d px from a side; share of the no-layer picture of today, of the sharp shot: ' % (word, x, y, q, cut_edge(name, x, y)), show(lambda v: '%.2f %.2f' % ((hp(cut(v, x, y, 30)) * o).sum() / (o * o).sum(), (hp(cut(v, x, y, 30)) * z).sum() / (z * z).sum())))


def light(v, o):
    """The glint lane's measure: green over the ground (30th percentile within 24 px of the no-layer picture), within 7 px."""
    b, m = np.percentile(o[..., 1], 30), np.s_[17:32, 17:32]
    return np.clip(v[..., 1][m] - b, 0, None).sum() / np.clip(o[..., 1][m] - b, 0, None).sum()


if name in LOST:
    x, y = LOST[name]
    z, q = shot(x, y)
    z, o = z[51:100, 51:100], cut(A[REF], x, y, 24)
    print('lost glint %d,%d plane %d, %d px from a side; light over the no-layer picture\'s, over the shot\'s, top over the shot\'s: ' % (x, y, q, cut_edge(name, x, y)), show(lambda v: '%.2f %.2f %.2f' % (light(cut(v, x, y, 24), o), light(cut(v, x, y, 24), z), b3(cut(v, x, y, 24)[..., 1])[16:33, 16:33].max() / b3(z[..., 1])[16:33, 16:33].max())))
if name in PRICE:
    x, y = PRICE[name]
    z, q = shot(x, y)
    disc = np.hypot(*np.mgrid[-24:25, -24:25]) <= 5
    at = lambda c: c[..., 1][disc].sum()
    z, o = z[51:100, 51:100], cut(A[REF], x, y, 24)
    print('price %d,%d plane %d, %d px from a side; the spot\'s light within 5 px over the no-layer picture\'s, over the shot\'s, over today\'s: ' % (x, y, q, cut_edge(name, x, y)), show(lambda v: '%.2f %.2f %.2f' % (at(cut(v, x, y, 24)) / at(o), at(cut(v, x, y, 24)) / at(z), at(cut(v, x, y, 24)) / at(cut(A['today'], x, y, 24)))))
for x, y in NOLAYER.get(name, []):
    i, j = where(name, x, y)
    k = np.hypot(P[:, 0] - i, P[:, 1] - j).argmin()
    m = np.s_[42:54, 42:54]
    ink = lambda c: '%.2f:%.2f' % tuple(c[m][..., k3].max() / c[m][..., 1].max() for k3 in (0, 2))
    c = lambda v: v[P[k, 0] - 48:P[k, 0] + 48, P[k, 1] - 48:P[k, 1] + 48]
    print('no layer %d,%d plane %d, %d px from a side; top over the shot\'s, red:blue over green (shot %s): ' % (x, y, P[k, 2], cut_edge(name, x, y), ink(cuts[k])), show(lambda v: '%.2f %s' % (top(c(v)) / base[k], ink(c(v)))))

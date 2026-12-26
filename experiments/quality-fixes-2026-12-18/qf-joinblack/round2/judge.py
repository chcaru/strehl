"""The review's measures on any lights: line G (tops of its 311 glints), failing tiles near glints and elsewhere, specks, areas.
    python -B judge.py <name>=<light.npy|engine:<window>> ...     the first is today's fold: what the others are held against"""
import cv2
from scipy import ndimage as nd

from merge import *
from mine import guard
import win

guard(6)
REV = 'G:/strehl-work/qf-review-joinblack/'
b3 = lambda g: cv2.blur(np.ascontiguousarray(g), (3, 3))


def laid(v):
    out = np.empty((2 * v.shape[1], 2 * v.shape[2], 3), '<f4')
    for p, (dx, dy, c) in zip(v, win.SITES):
        out[dy::2, dx::2, c] = p
    return out


A = {}
for a in sys.argv[1:]:
    k, f = a.split('=')
    A[k] = laid(engine(f[7:]) if f.startswith('engine:') else np.load(f))
first = next(iter(A))
P = np.load(REV + 'glints-mend.npy')
T = np.load(REV + 'tiles-mend.npz')
s = np.zeros(len(P))
own = np.zeros((len(P), 96, 96), 'f4')
for q, p in win.planes('mend', only=set(P[:, 2].tolist()), colour=1):
    for k in np.flatnonzero(P[:, 2] == q):
        own[k] = p[P[k, 0] - 48:P[k, 0] + 48, P[k, 1] - 48:P[k, 1] + 48]
        s[k] = b3(own[k])[42:54, 42:54].max()
tops = {n: np.array([b3(v[i - 20:i + 20, j - 20:j + 20, 1])[14:26, 14:26].max() for i, j, _ in P]) for n, v in A.items()}
blob = lambda m, at, level: (lambda lab: lab == lab[at] if lab[at] else np.zeros(m.shape, bool))(nd.label(m >= level)[0])
H, V, _ = A[first].shape
K = 24
h_, v_ = H // K, V // K
g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
cut = lambda a: a[:h_ * K, :v_ * K].reshape(h_, K, v_, K).mean((1, 3), dtype=np.float64)
fine = lambda a: (lambda b: (g(a, .7) - b) / (np.maximum(b, 0) + 20))(g(a, 2.5))
cov = lambda a, b: cut(a * b) - cut(a) * cut(b)
F_ = {k: fine(np.ascontiguousarray(a[..., 1])) for k, a in A.items()}
vf = {k: cov(a, a) for k, a in F_.items()}
C, S = ({k: np.zeros((h_, v_)) for k in A} for _ in range(2))
for q, p in win.planes('mend', only=set(np.unique(T['own']).tolist()), colour=1):
    f, m = fine(p), T['own'] == q
    va = cov(f, f)
    for k in A:
        c = cov(F_[k], f)
        C[k][m], S[k][m] = (c / np.sqrt(np.maximum(va * vf[k], 1e-20)))[m], (c / np.maximum(va, 1e-20))[m]
ok, near = T['ok'], T['near']
print('%-12s | line G: dimmer by over 10 %%, brighter; top over the sharp one, middle | nearer to it than today, farther | tiles that fail near glints, elsewhere | area over half its own top, over 3000 DN | dark, bright specks R G B' % '')
for n, v in A.items():
    t = tops[n]
    d, e = np.abs(np.log(t / s)), np.abs(np.log(tops[first] / s))
    bad = ((C[n] < .5) | (S[n] < .5)) & ok
    area = []
    for lev in (None, 3000):
        r = []
        for k, (i, j, _) in enumerate(P):
            a, b = b3(own[k]), b3(v[i - 48:i + 48, j - 48:j + 48, 1])
            x, y = [np.unravel_index(z[43:54, 43:54].argmax(), (11, 11)) for z in (a, b)]
            x, y = (x[0] + 43, x[1] + 43), (y[0] + 43, y[1] + 43)
            r.append(blob(b, y, lev or b[y] / 2).sum() / max(blob(a, x, lev or a[x] / 2).sum(), 1))
        area.append(np.median(r))
    speck = []
    for c in range(3):
        a = v[..., c]
        z = np.stack([np.roll(a, 1, 0), np.roll(a, -1, 0), np.roll(a, 1, 1), np.roll(a, -1, 1)])
        lo, hi, inn = z.min(0), z.max(0), np.s_[200:-200, 200:-200]
        speck.append('%d %d' % (((a < .4 * lo) & (lo > 500))[inn].sum(), ((a > 2.5 * np.maximum(hi, 1)) & (a > 1500))[inn].sum()))
    print('%-12s | %3d (%.1f %%), %3d; %.2f | %3d, %3d | %4d, %4d | %.2f, %.2f | %s' % (
        n, (t < .9 * tops[first]).sum(), 100 * (t < .9 * tops[first]).mean(), (t > 1.1 * tops[first]).sum(), np.median(t / s), (d < e - .02).sum(), (e < d - .02).sum(), (bad & near).sum(), (bad & ~near).sum(), *area, ', '.join(speck)), flush=True)
print('peak %.2f' % guard.peak)

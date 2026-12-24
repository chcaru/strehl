"""Count again, by the reviewer's own reader: which px of the engine's fold stand at the least of all planes, to the bit.

    python -B least.py <window> [name:ux,uy ...]

One pass over the window's planes. Written: out/least-<window>.npz (all green, picture px): least value and the plane that has it, greatest, the light of every plane at the places,
and per 48 px cell the pair of neighbouring planes with the most common fine grain (own reference, never the fold), with kept against each plane of the pair.
Printed for each place, 48 px window, every px, no mask."""
import sys
import numpy as np
import own

name, places = sys.argv[1], [(q.split(':')[0], *map(int, q.split(':')[1].split(','))) for q in sys.argv[2:]]
W, C = own.opened(name), 48
lo = hi = None
H, V = W.h, W.w
rows, cols = H // C, V // C
cell = lambda a: a[:rows * C, :cols * C].reshape(rows, C, cols, C).mean((1, 3))      # noqa: E731
F = np.stack([own.pic(W.fold, c) for c in range(3)])
fb = own.dog(F[1]).astype(np.float32)
fd = own.dog(F[1], rel=False).astype(np.float32)
prev, best = None, {k: np.full((rows, cols), -1.) for k in ('cov',)}
keep = {k: np.zeros((rows, cols)) for k in ('pair', 'r', 'ka', 'kb', 'aa', 'ab', 'abs', 'light', 'far')}
bands = []
win = {q: [] for q, *_ in places}
at = {}
for q, ux, uy in places:
    r, c = W.at(ux, uy)
    at[q] = np.s_[r - 24:r + 24, c - 24:c + 24]


def cov(a, b):
    return cell(a * b) - cell(a) * cell(b)


vf, vfd = cov(fb, fb), None
for j in range(W.n):
    p = W.plane(j)
    P = np.stack([own.pic(p, c) for c in range(3)])
    if lo is None:
        lo, hi, who = P.copy(), P.copy(), np.zeros(P.shape, np.int16)
    else:
        m = P < lo
        who[m] = j
        lo = np.minimum(lo, P)
        hi = np.maximum(hi, P)
    for q in at:
        win[q].append(P[(slice(None),) + at[q]].copy())
    b, d = own.dog(P[1]).astype(np.float32), own.dog(P[1], rel=False).astype(np.float32)
    if prev is not None:
        a, da, la = prev
        c = cov(a, b)
        va, vb = cov(a, a), cov(b, b)
        m = c > best['cov']
        cd = cov(da, d)
        for k, v in dict(pair=np.full(c.shape, j - 1), r=c / np.sqrt(va * vb), ka=cov(fb, a) / c, kb=cov(fb, b) / c, aa=cov(fb, a) / np.sqrt(vf * c.clip(1e-12)), ab=cov(fb, b) / np.sqrt(vf * c.clip(1e-12)),
                         abs=cov(fd, da) / cd, light=cell(la)).items():
            keep[k][m] = v[m]
        best['cov'][m] = c[m]
    prev = (b, d, P[1])
ls, gr = F == lo, F == hi
np.savez('%sout/least-%s.npz' % (own.OUT, name.replace('/', '-')), lo=lo, who=who, hi=hi[1], F=F, **{'cell_' + k: v for k, v in (keep | best).items()}, cell_least=np.stack([cell(v.astype(np.float32)) for v in ls]),
         cell_greatest=cell(gr[1].astype(np.float32)), **{'win_' + q: np.stack(v) for q, v in win.items()})
print(name, 'whole window: at the least, red green blue %.3f %.3f %.3f; at the greatest %.3f' % (*(v.mean() for v in ls), gr[1].mean()))
for q, ux, uy in places:
    s = at[q]
    v = np.stack(win[q])[:, 1].astype(np.float64)
    b = [own.dog(z)[4:-4, 4:-4] for z in v]
    cc = [np.mean((b[j] - b[j].mean()) * (b[j + 1] - b[j + 1].mean())) for j in range(W.n - 1)]
    A = int(np.argmax(cc))
    r = np.corrcoef(b[A].ravel(), b[A + 1].ravel())[0, 1]
    w = who[(slice(None),) + s]
    own_least = np.mean(v[A] == lo[1][s]), np.mean(v[A + 1] == lo[1][s])
    f = F[1][s]
    nearmin = v[max(A - 4, 0):A + 6].min(0)
    fz = own.dog(f)[4:-4, 4:-4]
    k = np.mean((fz - fz.mean()) * (b[A] - b[A].mean())) / cc[A]
    T = [W.took(kk) for kk in range(5)] if name != 'beF' else []
    tt = []
    for kk, t in enumerate(T):
        z = t[(s[0].start // 2) >> kk:((s[0].stop // 2 - 1) >> kk) + 1, (s[1].start // 2) >> kk:((s[1].stop // 2 - 1) >> kk) + 1]
        tt.append('%d: %d (right %.2f, none %.2f)' % (kk, np.median(z), np.mean(np.abs(z - A - .5) <= 4.5), np.mean(z < 0)))
    print('%-4s %d,%d pair %d r %.2f | at the least %s, greatest %.2f | the least is on a plane within 4 of the pair %.2f | plane A itself is the least %.2f %.2f | kept %.2f | fold light over A %.2f, least of near ten over A %.2f'
          % (q, ux, uy, A, r, ' '.join('%.2f' % ls[i][s].mean() for i in range(3)), gr[1][s].mean(), np.mean(np.abs(w[1] - A - .5) <= 4.5), *own_least, k, np.median(f) / np.median(v[A]), np.median(nearmin) / np.median(v[A])))
    print('      red over green: plane A %.2f, fold %.2f | took  %s' % (np.median(win[q][A][0]) / np.median(v[A]), np.median(F[0][s]) / np.median(f), '  '.join(tt)))

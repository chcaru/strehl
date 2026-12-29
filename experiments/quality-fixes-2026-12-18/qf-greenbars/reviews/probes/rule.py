"""What does the camera write at a listed place, and how wrong is it? The truth of a px is its blue in the planes before and behind (three on each side, for a row stays under a place from plane to plane) where it lies on rows that are not listed.
Only px that lie nearly on a sensor px, and only where blue has detail. A regression says what the written value follows. By kind; and the size of the miss."""
from base import *
import sys
A, Y, K = [], [], []; P = {}; FAR = int(sys.argv[1]) if len(sys.argv) > 1 else 3
def get(i):
    if i not in P:
        for k in [k for k in P if k < i - 2 * FAR]: del P[k]
        P[i] = plane(i)
    return P[i]
for i in range(FAR, len(NUM) - FAR, 2):
    p = get(i); row, col = sensor(NUM[i], True); near = (abs(row - np.rint(row)) < .2)[None, :] & (abs(col - np.rint(col)) < .2)[:, None]; k = kind(row); B, G, R = p[..., 2], p[..., 1], p[..., 0]
    parts = []
    for o in (-FAR, FAR):                                                        # one before and one behind, so that a change of focus falls out
        t = get(i + o); kt = kind(sensor(NUM[i + o], True)[0]); parts.append((t, kt != 0))
    both = parts[0][1] & parts[1][1]; Tr = (parts[0][0][..., 2] + parts[1][0][..., 2]) / 2; Tg = (parts[0][0][..., 1] + parts[1][0][..., 1]) / 2
    rl = lambda a, d, ax: np.roll(a, d, ax); BV = (rl(Tr, 2, 1) + rl(Tr, -2, 1)) / 2; GH, GV = (rl(G, 1, 0) + rl(G, -1, 0)) / 2, (rl(G, 1, 1) + rl(G, -1, 1)) / 2; GW = sum(rl(rl(G, a, 0), b, 1) for a in (-2, 0, 2) for b in (-2, 0, 2)) / 9
    lo, hi = np.minimum(parts[0][0][..., 2], parts[1][0][..., 2]), np.maximum(parts[0][0][..., 2], parts[1][0][..., 2]); TH = (rl(Tr, 2, 0) + rl(Tr, -2, 0)) / 2
    c = near & both[None, :] & (Tr > 400) & (Tr < 9000) & (hi < 1.4 * lo) & (abs(Tg - G) < .15 * G) & (abs(Tr - (TH + BV) / 2) > .1 * Tr); c[:8] = c[-8:] = False; c[:, :8] = c[:, -8:] = False
    I, J = np.nonzero(c); A.append(np.stack([Tr[I, J], TH[I, J], BV[I, J], G[I, J], GH[I, J], GV[I, J], GW[I, J], R[I, J]], 1)); Y.append(B[I, J]); K.append(k[J])
A, Y, K = np.concatenate(A), np.concatenate(Y), np.concatenate(K); s = 1 / np.sqrt(4 + .4 * A[:, 0] + (.05 * A[:, 0]) ** 2); names = ('true blue here', 'blue 2 along the row', 'blue 2 across', 'green here', 'green 1 along', 'green 1 across', 'green around', 'red here')
print('sites', [int((K == e).sum()) for e in range(3)]); print('what the value in the plane follows (weights; error of a weight from halves)'); rng = np.random.default_rng(1)
for e, nm in enumerate(('filled', 'same rest, not filled', 'others')):
    m = np.nonzero(K == e)[0]; f = lambda q: np.linalg.lstsq(A[q] * s[q, None], Y[q] * s[q], rcond=None)[0]; h = np.array([f(rng.permutation(m)[:len(m) // 2]) for _ in range(12)]); print(f'{nm:22}', ', '.join(f'{n} {v:+.2f}({z:.2f})' for n, v, z in zip(names, f(m), h.std(0))))
E = (Y - A[:, 0]) / A[:, 0]; hp = (A[:, 0] - (A[:, 1] + A[:, 2]) / 2) / A[:, 0]; gp = (A[:, 3] - A[:, 6]) / A[:, 3]
print('miss of blue, parts of the true blue: where blue is a peak / a dip by over .2 ; and by whether green peaks too')
for e, nm in enumerate(('filled', 'same', 'others')):
    o = []
    for q in (hp > .2, hp < -.2, (hp > .2) & (gp < .1), (hp > .2) & (gp > .2), abs(hp) < .12): z = E[(K == e) & q]; o.append('%d: middle %+.3f, 5 %% %+.2f, 95 %% %+.2f, spread %.3f' % (len(z), np.median(z), *np.percentile(z, [5, 95]), 1.48 * np.median(abs(z - np.median(z)))))
    print(nm, '\n    peak ', o[0], '\n    dip  ', o[1], '\n    peak, green flat', o[2], '\n    peak, green too ', o[3], '\n    little detail', o[4])
np.savez(OUT / 'rule.npz', A=A, Y=Y, K=K)

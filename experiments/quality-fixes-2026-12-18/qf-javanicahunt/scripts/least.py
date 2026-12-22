"""In blocks that lost their fine texture: does the finish follow the least light over all planes, or the plane that is sharp there?

    python least.py <raw folder> <x,y> ...
For the crop round each place, in log2 light, pixels of textured blocks (kept.py) with kept < 0.3 (lost) or > 0.8 (held). Printed, for
the green light, against the sharp plane S and the least of all planes N (each plane blurred 1 px first, so noise does not make it):
the correlation of the medium detail (blur 1.5 less blur 6), and the median and quartiles of finish - S and finish - N, in stops.
A held block must follow S, not N: that is the control.
"""
import sys

import cv2
import numpy as np

A = sys.argv[1:]
sys.argv = ['kept.py', '-']
sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
import kept as K  # noqa: E402
import tifffile  # noqa: E402

z = np.load(A[0] + '/crops.npz')
C, places, o = z['base'], z['places'], np.argsort(z['planes'])
m = tifffile.memmap(K.MAS, mode='r')
G = lambda q, s: cv2.GaussianBlur(q, (0, 0), s)  # noqa: E731
tot = {'lost': [], 'held': []}
for a in A[1:]:
    i = int(np.argmin(np.abs(places - [int(v) for v in a.split(',')]).sum(1)))
    x, y = places[i]
    x0, y0 = min(max(x // 2 - 64, 0), 4752 - 128), min(max(y // 2 - 64, 0), 3168 - 128)
    M = np.asarray(m[2 * y0:2 * y0 + 256, 2 * x0:2 * x0 + 256, 1], np.float32).reshape(128, 2, 128, 2).mean((1, 3)) / K.PER
    X = C[o][:, :, i, ..., 1].astype(np.float32)
    dm = K.det(M)
    r = [K.pq(v[0], v[1], dm) for v in X]
    k, p, kept, tex = K.judge(np.stack([v[0] for v in r]), np.stack([v[1] for v in r]))
    up = lambda q: np.repeat(np.repeat(q, 16, 0), 16, 1)  # noqa: E731
    F = np.stack([G(v.mean(0), 1) for v in X])
    lg = lambda q: np.log2(np.maximum(q, 1))  # noqa: E731
    N = lg(F.min(0))
    kk = up(k)
    yy, xx = np.indices(kk.shape)
    Sh = lg(F[kk, yy, xx])
    f = lg(G(M, 1))
    b = lambda q: G(q, 1.5) - G(q, 6)  # noqa: E731
    for n, w in (('lost', up(tex & (kept < .3))), ('held', up(tex & (kept > .8)))):
        if w.sum() < 512:
            continue
        c = [np.corrcoef(b(f)[w], b(q)[w])[0, 1] for q in (Sh, N)]
        d = [np.percentile((f - q)[w], (25, 50, 75)) for q in (Sh, N)]
        tot[n].append(c)
        print('%-10s %s %5d px  corr sharp %.2f least %.2f | finish-sharp %s | finish-least %s' % (a, n, w.sum(), *c, np.round(d[0], 2), np.round(d[1], 2)))

"""Controls 1 and 2 of measure.md: a made picture, with and without planted boxes, weaves and one seam."""
import scan                                                  # first: it brings in mat, which sets the thread limits
import cv2
import numpy as np


import steps as S

scan.mat.guard()
rng = np.random.default_rng(3)
N = 3000
big = np.zeros((N, N), 'f4')
lay = lambda s, k: cv2.GaussianBlur(rng.standard_normal((N, N)).astype('f4'), (0, 0), s) * s * k                                  # noqa: E731
v = 70 + lay(30, 60) + lay(6, 40) + lay(2, 14)
for i in range(1500):                                        # hairs and discs, hard, at every angle
    x, y = rng.integers(0, N, 2)
    c = float(rng.uniform(5, 220))
    if i % 2:
        a, L = rng.uniform(0, np.pi), rng.uniform(40, 200)
        cv2.line(v, (int(x), int(y)), (int(x + L * np.cos(a)), int(y + L * np.sin(a))), c, int(rng.integers(1, 12)), cv2.LINE_AA)
    else:
        cv2.circle(v, (int(x), int(y)), int(rng.integers(3, 40)), c, -1, cv2.LINE_AA)
v = cv2.GaussianBlur(v, (0, 0), .8)
clean = np.stack([v * k + rng.standard_normal((N, N)) * .7 for k in (.9, 1., .8)], -1).astype('f4')
bad = clean.copy()
at = [(int(x), int(y)) for y in range(100, N - 100, 200) for x in range(100, N - 100, 200)]
at = [at[i] for i in rng.permutation(len(at))]
boxes, wv = at[:100], at[100:196]
for x, y in boxes:
    w, h = rng.integers(8, 25, 2)
    bad[y:y + h, x:x + w] += rng.uniform(6, 30) * rng.choice([-1, 1])
for i, (x, y) in enumerate(wv):
    Y, X = np.mgrid[:16, :16]
    bad[y:y + 16, x:x + 16] += (rng.uniform(2, 6) * (1 - 2. * ([X, Y, X + Y][i % 3] % 2)))[..., None]
bad[:, 1723:] += 1

for name, p in (('clean', clean), ('planted', bad)):
    r = S.runs(p)
    m = S.merged(r)
    hit = [np.any((np.abs(m[:, 0] - x - 8) < 24) & (np.abs(m[:, 1] - y - 8) < 24)) for x, y in boxes]
    cor = m[m[:, 7] > 0]
    hc = [np.any((np.abs(cor[:, 0] - x - 8) < 24) & (np.abs(cor[:, 1] - y - 8) < 24)) for x, y in boxes]
    print(name, 'S: runs', len(r), 'places', len(m), 'cornered', len(cor), '| boxes found', sum(hit), 'cornered', sum(hc), 'of', len(boxes))
    print('   runs by gap modulo 8', np.bincount(r[:, 2].astype(int) % 8, minlength=8))
    for per, o in zip((2., 4., 16 / 7), scan.weave(p)):
        n, _, _, q = cv2.connectedComponentsWithStats((o[0] >= 2).astype('u1'))
        q = q[1:] * 4 + 2
        hit = [np.any((np.abs(q[:, 0] - x - 8) < 16) & (np.abs(q[:, 1] - y - 8) < 16)) for x, y in wv]
        print('   W period %.2f: places %d, planted found %d of %d' % (per, len(q), sum(hit), len(wv)))
    z = S.seams(p)
    for d in (0, 1):
        t = np.abs(z[d]) > 4
        long = np.zeros(z[d].shape[1], int)
        for g in np.flatnonzero(t.sum(0) >= 4):
            best = run = 0
            for k in range(len(z[d])):
                run = run + 1 if t[k, g] and (run == 0 or z[d][k, g] * z[d][k - 1, g] > 0) else int(t[k, g])
                best = max(best, run)
            long[g] = best
        print('   L', ('upright', 'level')[d], 'seams at', [(int(g), int(long[g])) for g in np.flatnonzero(long >= 4)][:20])

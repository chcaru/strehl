"""Rule C at the 65 lights of given.py in its own scale, steps of 255 of a finished picture, beside light and root; and what the clear 16 and 11 are made of. python -B scale.py
`newer` and `candidate` are the scarab's finished pictures without and with these mends, as the picture lane kept them. A step's fourth fifth is also read off the finishes themselves:
two levels close together in one picture, in the merge and in the finished picture, by how bright the finished one is, on the scarab and on the black beetle."""
import sys
from base import COL, IN, R, cv2, load, np, root
from bench import near
blur = lambda u: cv2.blur(np.ascontiguousarray(u, np.float32), (3, 3))
rng = np.random.default_rng(65)


def curve(which, v, f):
    """Median light and root ratio at which finished steps stand at .75 to .85, by the brighter step."""
    f, r = blur(f), blur(root(v))
    h, wide = f.shape[:2]
    i, j = rng.integers(20, h - 20, 1500000), rng.integers(20, wide - 20, 1500000)
    di, dj = rng.integers(-6, 7, (2, len(i)))
    for c in range(3):
        a, b, ra, rb = f[i, j, c], f[i + di, j + dj, c], r[i, j, c], r[i + di, j + dj, c]
        t = b / np.maximum(a, 1e-3)
        m = (t > .77) & (t < .83)
        out = []
        for lo, up in ((8, 25), (25, 60), (60, 120), (120, 235)):
            q = m & (a >= lo) & (a < up)
            if q.sum() > 200:
                x = rb[q] / ra[q]
                y = np.maximum(rb[q] ** 2 - 4.5, 0) / np.maximum(ra[q] ** 2 - 4.5, .1)
                out.append(f'{lo}-{up}: root {np.median(x):.2f} ({np.percentile(x, 10):.2f}-{np.percentile(x, 90):.2f}), light {np.median(y):.2f}, n {int(q.sum())}')
        print(f'  {which} {COL[c]:5s} four fifths of a step is, by the brighter step ', '; '.join(out), flush=True)


rows, N, C = [], np.load(IN / 'finished-newer.npy', mmap_mode='r'), np.load(IN / 'finished-candidate.npy', mmap_mode='r')
for which in ('one', 'two', 'three'):
    w, v, o, _ = load(which)
    with np.load(IN / f'mends-{which}-chosen.npz') as z:
        new, laid = z['light'], z['laid']
    (x0, y0), (h, wide) = w.where(0, 0), w.shape
    at = np.s_[y0 - 181:y0 - 181 + h, x0:x0 + wide]
    f0, f1 = np.float32(N[at]) / 257, np.float32(C[at]) / 257
    print(which, 'px that moved: in the merges', int((np.abs(new - v).max(2) > 0).sum()), ', in the finished', int((np.abs(f1 - f0).max(2) > .5).sum()), ', in both', int(((np.abs(new - v).max(2) > 0) & (np.abs(f1 - f0).max(2) > .5)).sum()))
    if which != 'one':
        curve('scarab ' + which, v, f0)
    sure, *_ = near._took(w, v, new, laid)
    for s in sorted(sure, key=lambda s: s.plane):
        p = w.planes[w.numbers.index(s.plane)]
        i, j, c = s.y - y0, s.x - x0, COL.index(s.colour)
        q = np.s_[i - 6:i + 7, j - 6:j + 7, c]
        a, b, t = (root(u[q]) for u in (v, new, p))
        d = lambda u, m: float(np.sqrt(((u - t)[m] ** 2).mean()))
        lev = lambda u: float(blur(u)[5:8, 5:8].max())
        ring = (R > 2.8) & (R <= 5)
        ratio = lev(b) / lev(a), max(lev(b) ** 2 - 4.5, 0) / max(lev(a) ** 2 - 4.5, .1), lev(f1[q]) / max(lev(f0[q]), 1e-3), lev(b) / lev(t)
        rows.append((which, s.x, s.y, s.colour, s.plane, d(a, R <= 5), d(b, R <= 5), d(a, R <= 1.5), d(b, R <= 1.5), d(a, ring), d(b, ring), *ratio, lev(f0[q]), lev(f1[q]), float((a - t)[ring].mean()), float((b - t)[ring].mean()), float((a - t)[R <= 1.5].mean()), float((b - t)[R <= 1.5].mean())))
w, v, o, _ = load('beetle')
curve('beetle', v, np.float32(o[..., :3]) / 257)
A = np.array([r[5:] for r in rows])
gain = A[:, 1] - A[:, 0]
print('rule C\'s first question, level under .8 of the old, over the 65: root', int((A[:, 6] < .8).sum()), 'light', int((A[:, 7] < .8).sum()), 'finished steps', int((A[:, 8] < .8).sum()))
for name, m in (('the 16, old clearly nearer', gain >= .25), ('the 11, mended clearly nearer', gain <= -.25)):
    q = A[m]
    print(f'== {name}: {int(m.sum())}. level ratio in the middle: root {np.median(q[:, 6]):.2f}, light {np.median(q[:, 7]):.2f}, finished {np.median(q[:, 8]):.2f}; under .8: {int((q[:, 6] < .8).sum())}, {int((q[:, 7] < .8).sum())}, {int((q[:, 8] < .8).sum())}')
    print('   the light alone, within 1.5 px: old nearer at', int((q[:, 2] < q[:, 3]).sum()), '; the ring alone, 2.8 to 5 px: old nearer at', int((q[:, 4] < q[:, 5]).sum()))
    for r in sorted((r for r, k in zip(rows, m) if k), key=lambda r: r[5] - r[6]):
        print('  ', r[0], r[1], r[2], r[3], 'plane', r[4], '| 5 px %.2f %.2f | light %.2f %.2f | ring %.2f %.2f | ratio root %.2f light %.2f finished %.2f, of the shot %.2f | steps %.0f %.0f | ring over shot %+.1f %+.1f, light over shot %+.1f %+.1f' % r[5:])
print('\nWhat the finish would make of each: the level of the mended light and of the shot, read off the old picture and its merge within 25 px, by a rising fit')
got = []
for which in ('one', 'two', 'three'):
    w, v, _, _ = load(which)
    with np.load(IN / f'mends-{which}-chosen.npz') as z:
        new = z['light']
    (x0, y0), (h, wide) = w.where(0, 0), w.shape
    f0, f1 = (np.float32(P[y0 - 181:y0 - 181 + h, x0:x0 + wide]) / 257 for P in (N, C))
    for n, r in enumerate(rows):
        if r[0] != which:
            continue
        i, j, c = r[2] - y0, r[1] - x0, COL.index(r[3])
        s = np.s_[max(i - 25, 0):i + 26, max(j - 25, 0):j + 26]
        X, Y = blur(root(v[s][..., c])).ravel(), blur(f0[s][..., c]).ravel()
        k = np.argsort(X)
        grid = np.quantile(X, np.linspace(0, 1, 60))
        ys = np.maximum.accumulate([np.median(Y[k][max(q - 15, 0):q + 16]) for q in np.searchsorted(X[k], grid).clip(0, len(X) - 1)])
        q = np.s_[i - 6:i + 7, j - 6:j + 7, c]
        lev = lambda u: float(blur(u)[5:8, 5:8].max())
        p = w.planes[w.numbers.index(r[4])]
        o, m, t = (float(np.interp(lev(root(u[q])), grid, ys)) for u in (v, new, p))
        moved = bool((np.abs(f1[q] - f0[q])[4:9, 4:9] > .5).any())
        got.append((r[6] - r[5], m / max(o, 1), t, o, m, lev(f0[q]), lev(f1[q]), moved, r[1], r[2], r[3], r[11]))
E = np.array([g[:8] for g in got], float)
is_ = E[:, 7] > 0
print('in the finished pair the light itself moved at', int(is_.sum()), 'of 65; there the fit says mended over old in the middle', np.round(np.median(E[is_, 1]), 2), 'and the file says', np.round(np.median(E[is_, 6] / E[is_, 5]), 2),
      ', apart by', np.round(np.percentile(np.abs(E[is_, 1] - E[is_, 6] / E[is_, 5]), (50, 90)), 2).tolist())
print('rule C by the fit gives back', int(((E[:, 1] < .8) & (E[:, 4] < .8 * E[:, 2])).sum()), 'of 65; under .9 of both', int(((E[:, 1] < .9) & (E[:, 4] < .9 * E[:, 2])).sum()))
spots = []
for g in got:
    if all(np.hypot(g[8] - a, g[9] - b) > 8 for a, b in spots):
        spots.append((g[8], g[9]))
print('separate places among the 65:', len(spots))
for g in sorted(got, key=lambda g: -g[0]):
    if abs(g[0]) >= .25:
        print(f'  {g[8]} {g[9]} {g[10]:5s} gain {g[0]:+6.2f} root ratio {g[11]:.2f} | steps by the fit: old {g[3]:.0f}, mended {g[4]:.0f}, shot {g[2]:.0f}, ratio {g[1]:.2f} | file: {g[5]:.0f} to {g[6]:.0f}', '' if g[7] else ', this light did not move in the file')

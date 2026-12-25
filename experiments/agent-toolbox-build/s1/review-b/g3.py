"""A second judge and the eye for the cells that `texture` counts though it is not sure. The judge: the plane with the most detail of 3 to 8 px in light bent by a square root (as `lost`), over 72 px round the cell; it knows no merge."""
import os, sys, numpy as np, bench, pathlib, cv2; H = pathlib.Path('G:/strehl-work/tb-review-s1b'); W = os.environ['WIN']; g = np.load(H / f'run/{W}/g.npz'); C = 24
w = bench.Window(H / 'store' / W, H / 'bin/strehl-merged.exe', H / 'store'); w = w if W == 'dragonfly' else w.wide; num = np.array(w.numbers); h, v = g['k'].shape; G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE); E = np.zeros((len(num), h, v), 'f4')
for q in range(len(num)):
    p = np.sqrt(np.maximum(np.ascontiguousarray(w.planes[q][..., 1]), 0) + 4.5); b = G(p, 1) - G(p, 2); c = (b[:h * C, :v * C] ** 2).reshape(h, C, v, C).mean((1, 3)); E[q] = cv2.blur(c.astype('f4'), (3, 3), borderType=cv2.BORDER_REPLICATE)
j = E.argmax(0); k, s1 = g['k'], g['s1']; r1 = np.abs(num[k] - s1) <= 5; r2 = np.abs(k - j) <= 5; wk = g['weak']; lft = g['fit'] & ~g['sure'] & ~g['un']; f = lambda m: '%5d cells: engine says right %.2f, second judge %.2f, either %.2f' % (m.sum(), r1[m].mean(), r2[m].mean(), (r1 | r2)[m].mean())
print('=====', W, 'the two judges agree within 5 in %.2f of lit cells' % (np.abs(num[j] - s1) <= 5)[g['fit']].mean())
for n, m in (('sure', g['sure']), ('sure, weak', g['sure'] & wk), ('counted, not sure', g['un']), ('counted, weak', g['un'] & wk), ('left out', lft), ('left out, weak', lft & wk)): print('  %-18s' % n, f(m))
A = np.load(H / f'run/{W}/f3.npz')['light']; rng = np.random.default_rng(8); rows = []; said = []
for n, m in (('counted', g['un'] & wk), ('left out', lft & wk)):
    c = np.argwhere(m); c = c[(c.min(1) > 2) & (c[:, 0] < h - 3) & (c[:, 1] < v - 3)]; c = c[rng.permutation(len(c))[:10]]
    for a, b in c:
        cut = np.s_[a * C - 24:a * C + 48, b * C - 24:b * C + 48]; ims = [A[cut]] + [np.asarray(w.planes[q])[cut] for q in (k[a, b], int(np.flatnonzero(num == s1[a, b])[0]) if s1[a, b] >= 0 else 0, g['s'][a, b])]; ref = np.percentile(ims[0][24:48, 24:48], 95) * 2.2 + 5
        o = []
        for x in ims: y = (np.clip(x * [2, 1, 1.6] / ref / [1, 1, 1], 0, 1) ** .45 * 255).astype('u1').repeat(3, 0).repeat(3, 1); cv2.rectangle(y, (70, 70), (145, 145), (255, 220, 0), 1); o += [y, np.full((216, 6, 3), 90, 'u1')]
        rows += [np.concatenate(o, 1), np.full((6, o[0].shape[1] * 4 + 24, 3), 90, 'u1')]; said.append((n, w.where(int(a * C + 12), int(b * C + 12)), 'named %d, engine %d, strong %d, second judge %d' % (num[k[a, b]], s1[a, b], num[g['s'][a, b]], num[j[a, b]])))
for i, x in enumerate(said): print(i + 1, *x)
half = len(rows) // 2; L, R = (np.concatenate(rows[a:b]) for a, b in ((0, half), (half, None))); n = max(len(L), len(R)); pad = lambda x: np.pad(x, ((0, n - len(x)), (0, 0), (0, 0)), constant_values=90)
cv2.imwrite(str(H / f'run/{W}-cells.png'), np.concatenate([pad(L), np.full((n, 30, 3), 255, 'u1'), pad(R)], 1)[..., ::-1])

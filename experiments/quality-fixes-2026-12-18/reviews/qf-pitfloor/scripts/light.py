"""A probe for the next step: under the haze rule, let the last clamp lift the LIGHT and leave the grain.    python -B light.py      (after judge.py, least.py; light)
x = (sum before the clamp) + Gaussian 4 px of (clamped less sum). Needs no depth and no second pass. From the lane's replay arms 'rule cf' and 'rule cf clamp off'. Printed: 16 px blocks still flat
(flat.py's measure), of those flat today; kept and alike over the lost cells; what it breaks: px under the least of all planes, by a rim and elsewhere, and px under zero. Crops: crops/light-x4.png,
today, haze rule, haze rule and held, haze rule and this probe, the captured plane; sheet.py's transform, green."""
import pathlib
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
import own
PL = {'cy/w0': [('P1', 3970, 3936), ('R2', 3180, 4470)], 'be/w0': [('P1', 4950, 3580), ('R3', 5276, 3958)], 'cy/w1': [], 'beF': [('F2', 2080, 2850)]}
rows = []
for tag, name in (('cyA', 'cy/w0'), ('cyB', 'cy/w1'), ('beP', 'be/w0'), ('beF', 'beF')):
    j = np.load(own.OUT + 'out/judge-%s.npz' % name.replace('/', '-'))
    E, L = np.load('G:/strehl-work/qf-pitfloor/stage/%s-edges.npz' % tag), np.load('G:/strehl-work/qf-pitfloor/stage/cells-%s.npz' % tag)
    W = own.opened(name)
    lo = np.load(own.OUT + 'out/least-%s.npz' % name.replace('/', '-'))['lo'][1]
    today = own.pic(W.fold)
    cf, raw = (E[k][1].astype(np.float64) for k in ('rule cf', 'rule cf clamp off'))
    X = {'today': today, 'haze': cf, 'haze, held': L['cf, least held'], 'haze, light only': raw + gaussian_filter(cf - raw, 4)}
    a, b = own.dog(j['A']), own.dog(j['B'])
    R, K = j['pair'].shape
    H, V = 48 * R, 48 * K

    def grid(q):
        c = lambda v: v[:H, :V].reshape(H // q, q, V // q, q).mean((1, 3), dtype=np.float64)      # noqa: E731
        return c, lambda p, r: c(p * r) - c(p) * c(r)
    c16, v16 = grid(16)
    c48, v48 = grid(48)
    s16, s48 = v16(a, b), v48(a, b)
    ok = (s16 > 0) & (s16 / np.sqrt(v16(a, a) * v16(b, b)) >= .7) & (c16(j['A']) > 5)
    ok[:6], ok[-6:], ok[:, :6], ok[:, -6:] = [False] * 4
    ok &= c16((np.abs(L['today'] - today) > .05 * np.maximum(today, 5)).astype(float)) < .05
    big = np.kron(j['engine today|fine'][0] < .7, np.ones((3, 3), bool))
    F = {k: own.dog(v) for k, v in X.items()}
    t = v16(F['today'], a) / np.maximum(s16, 1e-12) < .35
    lost = (j['engine today|fine'][0] < .7) & (j['r'] >= .5) & (j['light'] > 5) & (j['pair'] > 1)
    lost[:2], lost[-2:], lost[:, :2], lost[:, -2:] = [False] * 4
    rim = maximum_filter(gaussian_filter(today, 1), 49) > 10 * np.maximum(gaussian_filter(lo, 3), 5)
    inn = np.zeros(rim.shape, bool)
    inn[80:-80, 80:-80] = True
    print('%s: %d flat blocks today, %d lost cells' % (tag, (t & ok).sum(), lost.sum()))
    for k, v in X.items():
        f = v16(F[k], a) / np.maximum(s16, 1e-12) < .35
        q = v48(F[k], a) / s48
        r = q * np.sqrt(s48 / np.maximum(v48(F[k], F[k]), 1e-12))
        u = (lo - v) > .1 * np.maximum(lo, 5)
        print('   %-17s still flat %.2f, newly %3d | lost cells: kept %.2f alike %.2f | under the least by over 10 %%: by a rim %.3f, elsewhere %.3f; under zero %.5f' % (
            k, (f & t & ok).sum() / (t & ok).sum(), (f & ~t & ok).sum(), np.median(q[lost]), np.median(r[lost]), u[rim & inn].mean(), u[~rim & inn].mean(), (v < 0)[inn].mean()))
    for p, ux, uy in PL[name]:
        r, c = W.at(ux, uy)
        A = int(j['pair'][r // 48, c // 48])
        s = np.s_[r - 36:r + 36, c - 36:c + 36]
        v = [own.upright(q[s]) for q in (*X.values(), own.pic(W.plane(A)))]
        m = 5 * np.median(v[-1][16:56, 16:56])
        rows.append(np.hstack([np.pad((np.clip(q / m, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(4, 0).repeat(4, 1), 2, constant_values=255) for q in v]))
        print('   crop %s %s, upright origin (%d, %d), side 72, plane %d, white at %.0f DN' % (tag, p, ux - 36, uy - 36, A, m))
cv2.imwrite(str(pathlib.Path(__file__).parents[1] / 'crops/light-x4.png'), np.vstack(rows))

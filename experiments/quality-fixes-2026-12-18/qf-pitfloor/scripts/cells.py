"""The forms on places nobody chose: every cell of a window, judged by the captured planes.    python -B cells.py <tag>    on the card, under render.py cmd

A grid of 64 px cells, 80 px in from the border, none within 100 px of a place this record shows. In each the referee's measure (kept, alike): the pair of neighbouring planes with the
largest common grain, over the px of the cell that are not brighter than twice its median light (4 px off anything that is). A cell counts if the pair's r is 0.5 or more and its cov over
5 times the rms of the cov with planes 20 and more away. For each arm: the median, and in how many cells alike rises or falls by over 0.05 against the arm it is built on.
The cells are also split by how far the coarse depth used lies from the pair, and by whether a bright rim is near.
GROUND: px of the window that are under 25 DN in today's fold. The light each arm puts there, against the haze rule, and near a bright edge (within 24 px of 500 DN) by itself."""
import sys

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter

import fold
import stage

tag, C = sys.argv[1], 64
S = fold.opened(tag)
RCF, F5 = stage.RCF, dict(floor=stage.F5)
L, K = dict(hold=('depth', 0, 4), floorheld=1), dict(hold=('lead', 2, 2), floorheld=1)
A = {'today': {}, 'least held': L, 'lead, after': K, 'least held, 24 off': L | dict(hold=('depth', 24, 4)), 'rule cf': RCF, 'cf + F5': RCF | F5, 'cf, least held': RCF | L, 'cf, lead, after': RCF | K,
     'cf + F5, least held': RCF | F5 | L}
ON = {'least held': 'today', 'lead, after': 'today', 'least held, 24 off': 'today', 'rule cf': 'today', 'cf + F5': 'rule cf', 'cf, least held': 'rule cf', 'cf, lead, after': 'rule cf', 'cf + F5, least held': 'rule cf'}
clip, maps = {}, stage.depth(S)
D = np.kron(maps['depth'].cpu().numpy(), np.ones((2, 2)))
g = {n: fold.picture(v, 1).astype(np.float64) for n, v in fold.fold(S, A, maps | {'lead': stage.lead(S)}, clip=clip)[0].items()}
H, W = g['today'].shape
band = lambda v: ((lo := gaussian_filter(v, 3)), (gaussian_filter(v, .8) - lo) / np.maximum(lo, 1e-6))[1]      # noqa: E731
shown = [(9503 - uy - 2 * S.x, ux - 2 * S.y) for ux, uy in stage.PLACES[tag[:2]].values()]
at = [(y, x) for y in range(80, H - 80 - C, C) for x in range(80, W - 80 - C, C) if all(np.hypot(y + C / 2 - b, x + C / 2 - a) > 100 for a, b in shown)]
light = gaussian_filter(g['rule cf'], 3)
M = []
for y, x in at:
    c = np.s_[y:y + C, x:x + C]
    p = np.s_[y - 8:y + C + 8, x - 8:x + C + 8]
    M.append((~binary_dilation(light[p] > 2 * max(np.median(light[c]), 1), iterations=4))[8:-8, 8:-8])
cut = lambda w: [w[y:y + C, x:x + C][m] for (y, x), m in zip(at, M)]      # noqa: E731
cov = lambda a, b: float(np.mean((a - a.mean()) * (b - b.mean()))) if len(a) > 400 else 0.      # noqa: E731
w = [cut(band(fold.picture(S.raw(j)[:12], 1).astype(np.float64)).astype(np.float32)) for j in range(S.n)]
arms = {n: cut(band(v)) for n, v in g.items()}
cl = np.kron((clip['today'] < 0).mean(2), np.ones((2, 2)))
R, bright = [], gaussian_filter(g['today'], 1)
for i in range(len(at)):
    c = [cov(w[j][i], w[j + 1][i]) for j in range(S.n - 1)]
    j = int(np.argmax(c))
    a, b = w[j][i], w[j + 1][i]
    away = [cov(a, w[q][i]) for q in range(S.n) if abs(q - j) >= 20]
    if c[j] <= 0 or c[j] / np.sqrt(cov(a, a) * cov(b, b)) < .5 or c[j] < 5 * np.sqrt(np.mean(np.square(away))) or j in (0, S.n - 2):
        continue
    y, x = at[i]
    p = np.s_[max(y - 40, 0):y + C + 40, max(x - 40, 0):x + C + 40]
    near = distance_transform_edt(bright[p] < 10 * np.median(light[y:y + C, x:x + C][M[i]]))[min(y, 40):, min(x, 40):][:C, :C] < 40
    R.append((cl[y:y + C, x:x + C][M[i]].mean(), {n: (cov(v[i], a) / c[j], cov(v[i], a) / np.sqrt(max(cov(v[i], v[i]), 1e-30) * c[j])) for n, v in arms.items()},
              abs(float(np.median(D[y:y + C, x:x + C][M[i]])) - j - .5), near[M[i]].mean()))
print('%s: %d cells, %d can be judged, of these %d with half or more of the px at the least value today' % (tag, len(at), len(R), sum(q[0] >= .5 for q in R)))
for name, sel in (('all', lambda q: True), ('clamped half or more', lambda q: q[0] >= .5), ('clamped under a tenth', lambda q: q[0] < .1),
                  ('coarse depth within 4 planes of the pair', lambda q: q[2] <= 4), ('coarse depth over 8 planes off the pair', lambda q: q[2] > 8),
                  ('half or more of the px within 40 px of light 10 times the cell\'s own', lambda q: q[3] >= .5), ('the same, and clamped half or more', lambda q: q[3] >= .5 and q[0] >= .5)):
    T = [q[1] for q in R if sel(q)]
    if not T:
        continue
    print('  %s, %d cells: median kept/alike | alike better, worse by over 0.05 | worst fall' % (name, len(T)))
    for n in A:
        k = np.array([t[n] for t in T])
        d = k[:, 1] - np.array([t[ON.get(n, n)][1] for t in T])
        print('    %-22s %5.2f/%4.2f | %4d %4d | %5.2f   (against %s)' % (n, *np.median(k, 0), (d > .05).sum(), (d < -.05).sum(), d.min(), ON.get(n, '-')))
t = gaussian_filter(g['today'], 2)
dark = np.zeros((H, W), bool)
dark[80:-80, 80:-80] = t[80:-80, 80:-80] < 25
rim = dark & (distance_transform_edt(t < 500) < 24)
print('  ground: %d px, by a rim %d px; light DN, median and 99 %%, all then by a rim' % (dark.sum(), rim.sum()))
for n in A:
    if rim.sum() > 200:
        print('    %-22s %6.1f %6.1f   %6.1f %6.1f' % (n, *(np.percentile(g[n][m], q) for m in (dark, rim) for q in (50, 99))))
np.savez('G:/strehl-work/qf-pitfloor/stage/cells-%s.npz' % tag, **{n: v.astype(np.float32) for n, v in g.items()})

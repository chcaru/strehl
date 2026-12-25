"""The black ground beside the beetle, in rings out from its outline.    python -B ground.py      (light)
The outline is the review's 'grain' outline (ground2.py): read from fine detail on today's whole render, not from a light level. DN of the green, the engine's folds; two plants."""
import json
import numpy as np
import own
F = 'G:/strehl-work/qf-hazefine/folds/mine-beetle-'
x, y, w, h = json.load(open('G:/strehl-work/tb3-window/store2/beetle/window.json'))['rect']
g = {n: own.pic(np.fromfile(F + p + '/light-card.f32', '<f4').reshape(12, h, w)) for n, p in (('today', 'off'), ('rule of today', 'old'), ('NEW: from size 1', 'new'))}
g |= {'plant: rule + 0.5 DN': g['rule of today'] + np.float32(.5), 'plant: a copy': g['rule of today'].copy()}
far = np.array(np.load(own.OUT + 'gr/far-grain.npy', mmap_mode='r')[2 * y:2 * (y + h), 2 * x:2 * (x + w)], np.int32)
far[:32], far[-32:], far[:, :32], far[:, -32:] = [0] * 4
R = ((0, 5), (5, 20), (0, 20), (20, 60), (60, 150), (0, 150))
print('px: ' + ', '.join('%d to %d: %d' % (a, b, ((far > a) & (far <= b)).sum()) for a, b in R))
print('ring by ring: mean, median, 99 %, 99.9 %; mean less the rule of today\'s; share up and down by over 1 DN from it, %')
for n, v in g.items():
    print('  ' + n)
    for a, b in R:
        m = (far > a) & (far <= b)
        d = (v - g['rule of today'])[m]
        print('     %3d to %3d | %6.3f %5.2f %6.1f %6.1f | %+.3f | %5.2f %5.2f' % (a, b, v[m].mean(), np.median(v[m]), *np.percentile(v[m], (99, 99.9)), d.mean(), 100 * (d > 1).mean(), 100 * (d < -1).mean()))

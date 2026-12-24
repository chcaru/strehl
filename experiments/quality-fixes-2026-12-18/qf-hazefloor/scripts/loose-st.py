"""The dark beetle's loose blocks: is the gain that the floor gives up there a real one?   python -B loose-st.py <meas folder> <default> <rule> <floor>

Only inside the review's first rectangle, where its table names the greatest light of the planes near the skin's own depth (its guard-st0.npz). A block that the rule
makes brighter than every one of them has light of another depth; where the loose reference took that depth as well, E falls for the wrong reason."""
import sys

import numpy as np
import tifffile

O, *fs = sys.argv[1:]
a, b = (np.load('%s/whole-st-%s.npz' % (O, n)) for n in ('rule', 'floor'))
z = np.load('G:/strehl-work/qf-review-hazerule/out/guard-st0.npz')
X, Y = int(z['bx'].min()) // 32, int(z['by'].min()) // 32
h, w = z['tex'].shape
s = np.s_[Y:Y + h, X:X + w]
e = [np.minimum(v[s], 1.5) for v in (a['e0'], a['e1'], b['e1'])]
g = [np.asarray(tifffile.memmap(f, mode='r')[Y * 32:(Y + h) * 32, X * 32:(X + w) * 32, :3], np.float32).reshape(h, 32, w, 32, 3).mean((1, 3)) @ a['A'] * 15872 for f in fs]
top, ref = z['near'][1], a['mR'][s] * 15872
k = a['tex'][s] & (z['inner'] > 0) & (e[0] > .5) & np.isfinite(top)
gain, lost = e[0] - e[1], e[2] - e[1]
print('textured blocks where the default fails, in the rectangle: %d; the rule\'s gain in E, sum %.2f; given up by the floor %.2f (%.0f %%)' % (k.sum(), gain[k].sum(), lost[k].sum(), 100 * lost[k].sum() / gain[k].sum()))
for n, c in (('the rule brighter than every near plane', g[1] > top), ('by a tenth', g[1] > 1.1 * top), ('by half', g[1] > 1.5 * top), ('not brighter than the near planes', g[1] <= top)):
    q = k & c
    print('   %-40s %5d blocks | gain %.2f, given up %.2f, of all that is given up %.0f %% | reference over the near planes by a tenth in %.0f %% | light, medians: default %.0f, rule %.0f, floor %.0f, brightest near plane %.0f, reference %.0f DN' % (
        n, q.sum(), gain[q].sum(), lost[q].sum(), 100 * lost[q].sum() / lost[k].sum(), 100 * (ref[q] > 1.1 * top[q]).mean(), *(np.median(v[q]) for v in (*g, top, ref))))

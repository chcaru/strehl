"""Where is the floor worse than the DEFAULT?   python -B worse.py <meas folder> <tag> ...      from the author's whole-*.npz; seconds
Textured blocks, loose ones too: E higher than the default's by 0.1, or the light further off by 10 points; and whether the plain rule does it too."""
import sys

import numpy as np

for t in sys.argv[2:]:
    a, b = (np.load('%s/whole-%s-%s.npz' % (sys.argv[1], t, n)) for n in ('rule', 'floor'))
    tex, mR = a['tex'], a['mR'] * 15872
    e = [a['e0'], a['e1'], b['e1']]
    l = [np.abs(v) for v in (a['l0'], a['l1'], b['l1'])]
    n = tex.sum()
    r, f = tex & (e[1] - e[0] > .1), tex & (e[2] - e[0] > .1)
    lr, lf = tex & (l[1] - l[0] > .1), tex & (l[2] - l[0] > .1)
    br, bf = tex & (e[0] - e[1] > .1), tex & (e[0] - e[2] > .1)
    print('%-6s textured %5d | E worse than the default by 0.1: rule %3d, floor %3d (%.2f %%), floor alone %3d | better: rule %4d, floor %4d | light further off by 10 points: rule %3d, floor %3d, floor alone %3d' % (
        t, n, r.sum(), f.sum(), 100 * f.sum() / n, (f & ~r).sum(), br.sum(), bf.sum(), lr.sum(), lf.sum(), (lf & ~lr).sum()))
    d = np.where(f, e[2] - e[0], -9)
    for j in np.argsort(-d.ravel())[:8]:
        y, x = divmod(j, tex.shape[1])
        if d[y, x] > 0:
            print('      %d,%d E %.2f, %.2f, %.2f; light off %+.0f, %+.0f, %+.0f %%; %d DN%s' % (x * 32 + 16, y * 32 + 16, *(v[y, x] for v in e), *(100 * v[y, x] for v in (a['l0'], a['l1'], b['l1'])), mR[y, x], '' if r[y, x] else '  FLOOR ALONE'))

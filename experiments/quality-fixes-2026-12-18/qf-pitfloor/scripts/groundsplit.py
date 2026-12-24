"""What this lane had called ground, split by the outline of the animal, on the engine's masters.    python -B groundsplit.py      (light; after ground.py master)

The windows and the mask are cells.py's: px under 25 DN (Gauss 2 px) in today's render, 80 px in from the border. DN of the green, median and 99 %."""
import numpy as np
from scipy.ndimage import gaussian_filter

import choice
import fold
import ground

choice.light_only()
far = np.load(ground.G / 'stage/ground-mask.npz')['far']
d = {}
W = {}
for t in ('beF', 'beP'):
    S = fold.opened(t)
    W[t] = np.s_[2 * S.y:2 * (S.y + S.h), 2 * S.x:2 * (S.x + S.w)]
for n, c in ground.CELLS.items():
    v = ground.dn(c)
    d[n] = {t: v[w].copy() for t, w in W.items()}
    del v
for t, w in W.items():
    m = np.zeros(d['off'][t].shape, bool)
    m[80:-80, 80:-80] = gaussian_filter(d['off'][t], 2)[80:-80, 80:-80] < 25
    f = far[w]
    for name, z in (('all, as cells.py had it', m), ('inside the outline: dark skin', m & (f == 0)), ('outside, 30 px and more from it: ground', m & (f > 30))):
        print('%s %-42s %8d px (%.2f) | %s' % (t, name, z.sum(), z.sum() / m.sum(), ' | '.join('%s %5.1f %5.1f' % (n, *np.percentile(q[t][z], (50, 99))) if z.any() else '-' for n, q in d.items())))

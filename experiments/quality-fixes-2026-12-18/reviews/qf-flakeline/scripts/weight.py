"""What the switch does to a plane's rank, from the formulas of `fused_variance` and `evidence` (no picture read).

Energy E of a plane with relative contrast c at light r (parts of the pin) is c^2 r^2. The fold's rank above the gate is
E over the unit. A plane that is not replaced: unit r (r under 0.75). Replaced, ratio k: own unit k r.
`rank` with growth g: r (1 + g (r - 1)) for r over 1, 1 under it, never more than k r. Shot noise only.
Printed: how much finer (in contrast) the sharp plane at light r must be than a plane at light q to win."""
import numpy as np

rep = lambda r, k, g: k * r if g is None else min(k * r, max(r, 1) * (1 + g * (max(r, 1) - 1)))
rank = lambda r, k, g, replaced: r * r / (rep(r, k, g) if replaced else r)
for k in (6.2, 10, 50, 80):
    print('exposure ratio %g' % k)
    for q, isrep, what in ((.5, False, 'not replaced, light 0.5'), (.9, True, 'replaced, light 0.9'), (2, True, 'replaced, light 2')):
        for g in (None, 0, 1, 4):
            print('  against a plane %-24s %-9s' % (what, 'default' if g is None else 'growth %g' % g), ' '.join(
                'r %4.1f: %5.2f' % (r, np.sqrt(rank(q, k, g, isrep) / rank(r, k, g, True))) for r in (1, 1.5, 2, 4, 8, 13, 20, 30)))

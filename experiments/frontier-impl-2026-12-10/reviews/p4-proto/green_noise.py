"""Review: green noise of the kernel against the bound, for other supports and s2, on the worst groups.

  python green_noise.py <lane p4-proto dir>
"""
import sys

sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[:1] + [sys.argv[1], 'unused.json']
import numpy as np  # noqa: E402

import design  # noqa: E402
from common_p4 import ea  # noqa: E402

rng = np.random.default_rng(8)
st = ea.sites(design.pattern, 'green')
f = lambda v: ' / '.join('%.2f' % x for x in v)
for g in (18, 26, 28, 29, 5, 21, 23):
    d = design.POS[g]
    line = 'g%02d bound %.3f' % (g, ea.bound(d, design.pattern, 'green'))
    for s2, R in ((0.01, 2.5), (0.01, 3.5), (0.03, 2.5), (0.1, 2.5), (0.03, 3.5)):
        mc = design.mc_noise(d, st, R, 'prior@%g' % s2, rng)
        line += ' | s2 %g R %.1f: %s' % (s2, R, f(mc[:5]))
    print(line, flush=True)

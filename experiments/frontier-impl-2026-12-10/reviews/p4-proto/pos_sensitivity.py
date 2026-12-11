"""Review: the real-data score predicts a textured tile's noise from flat tiles. In kernel.py's real runs the
flat tiles use the group's memberstack position (d0) and the textured tiles their own per-tile fits. If a
design's noise depends steeply on position, the prediction and the textured tiles disagree and the score
reads the mismatch as excess. Monte Carlo noise (green) at d0 and at the fitted median, per group.

  python pos_sensitivity.py <lane p4-proto dir>
"""
import sys

sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[:1] + [sys.argv[1], 'unused.json']
import numpy as np  # noqa: E402

import design  # noqa: E402
from common_p4 import ea  # noqa: E402

rng = np.random.default_rng(12)
st = ea.sites(design.pattern, 'green')
d0s = ea.load_positions()
f = lambda v: ' / '.join('%.2f' % x for x in v)
for g in (18, 26, 28, 29, 5, 1, 3):
    for prior, R in (('prior@0.01', 2.5), ('flat', 2.5)):
        a = design.mc_noise(design.POS[g], st, R, prior, rng)[:5]
        b = design.mc_noise(d0s[g], st, R, prior, rng)[:5]
        print('g%02d %-11s R %.1f  noise at fitted %s | at memberstack d0 %s | ratio %s | |d0 - fitted| max %.3f' % (
            g, prior, R, f(a), f(b), f(np.array(a) / np.array(b)), np.abs(d0s[g] - design.POS[g]).max()), flush=True)

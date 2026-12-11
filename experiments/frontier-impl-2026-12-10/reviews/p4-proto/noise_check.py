"""Review, question 4: measured flat-tile noise of the kernel arm (kq25: prior@0.01, R 2.5) over the nominal arm,
pair by pair, against the white-noise Monte Carlo prediction through the same kernels at the positions the
flat tiles used (memberstack d0): predicted pair ratio = (n_i + n_j) / 2 per ring.

  python noise_check.py <lane p4-proto dir> <pairs-kq25.json>
"""
import json
import sys

sys.path.insert(0, sys.argv[1])
pairs_path = sys.argv[2]
sys.argv = sys.argv[:1] + [sys.argv[1], 'unused.json']
import numpy as np  # noqa: E402

import design  # noqa: E402
from common_p4 import ea  # noqa: E402

rng = np.random.default_rng(21)
d0s = ea.load_positions()
res = json.load(open(pairs_path))
f = lambda v: ' / '.join('%.3f' % x for x in v)
for colour in ('green', 'red'):
    st = ea.sites(design.pattern, colour)
    pred_g = np.array([design.mc_noise(d0s[g], st, 2.5, 'prior@0.01', rng, reps=3)[:5] for g in range(30)])
    A = {(r['i'], r['j']): np.array(r['pred']) for r in res['arms']['a-' + colour]}
    K = {(r['i'], r['j']): np.array(r['pred']) for r in res['arms']['kq25-' + colour]}
    meas = np.array([K[k] / A[k] for k in sorted(A)])
    pred = np.array([(pred_g[i] + pred_g[j]) / 2 for i, j in sorted(A)])
    r = meas / pred
    print('== %s: measured flat-tile noise kernel/nominal, median %s, max %s' % (colour, f(np.median(meas, 0)), f(meas.max(0))))
    print('   predicted (MC at d0)                         median %s, max %s' % (f(np.median(pred, 0)), f(pred.max(0))))
    print('   measured over predicted, per pair: median %s, 5th pct %s, 95th pct %s' % (
        f(np.median(r, 0)), f(np.percentile(r, 5, 0)), f(np.percentile(r, 95, 0))))
    print('   groups with the largest predicted noise:', [(g, np.round(pred_g[g], 2).tolist()) for g in np.argsort(-pred_g.mean(1))[:4]])

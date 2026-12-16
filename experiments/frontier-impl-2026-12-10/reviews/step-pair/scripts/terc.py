"""Review step-pair: window tiles (restoration off), T2 / T3 / rho2 by brightness third, each arm against WF1-off.

    python -I terc.py
"""
import pathlib

import numpy as np

AN = pathlib.Path('C:/strehl-scratch/impl/review-step-pair/an')
sel = {k: v for k, v in np.load(AN / 'select.npz').items()}
for X in ('WF2-off', 'WC1-off', 'WP-off', 'WF1k4-off', 'WF1s-off'):
    z = np.load(AN / 'pairs' / ('WF1-off__%s.npz' % X))
    use = z['use']
    w = sel['win'][use]
    mx = sel['mx'][use]
    terc = [w & (mx < sel['t1']), w & (mx >= sel['t1']) & (mx < sel['t2']), w & (mx >= sel['t2'])]
    print('%-10s n %s | T2 %s | T3 %s | rho2 p10 %s' % (
        X, [int(t.sum()) for t in terc], ' '.join('%.3f' % np.median(z['TB2'][t]) for t in terc),
        ' '.join('%.3f' % np.median(z['TB3'][t]) for t in terc),
        ' '.join('%.3f' % np.percentile(z['RB2'][t], 10) for t in terc)))

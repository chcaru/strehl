"""Fusion lane: what plane density buys. One table across run.py results of the same tiles at several steps.

  python decim.py <reference run.json> <run.json> [<run.json> ...]

Every estimator of every run is brought, ring by ring, to the delivered spectrum of the reference run's
REFERENCE estimator (the election of the reference run, or its engine fold when present), and its noise
there is given over the reference estimator's noise: one common scale across steps. Sums are per tile entry
(runs with several decimation phases pool them).
"""
import json
import sys

import numpy as np

import fz

RB = fz.BAND_OF_RING
SHOW = ['pyramid election', 'pyramid election p=2 on fine levels', 'pyramid election p=1 on fine levels', 'pyramid energy-matched',
        'pyramid energy-matched, checked', 'pyramid matched', 'matched, ring widths', 'mean of all', 'nearest plane',
        'engine fold (half stacks)', 'engine def (half stacks)']

ref_run = json.load(open(sys.argv[1]))
ref_label = 'engine fold (half stacks)' if 'engine fold (half stacks)' in ref_run['rows'] else 'pyramid election'
rr = ref_run['rows'][ref_label]
S_ref = np.array(rr['ring_signal']) / rr['n']
N_ref = np.array(rr['ring_noise']) / rr['n']
print('reference: %s of %s (step %d, %s split)' % (ref_label, sys.argv[1], ref_run['step'], ref_run['split']))
print('| step | estimator | noise at the reference spectrum, B1 / B2 / B3 | planes\' worth against the reference (1 / that) |')
print('| --- | --- | --- | --- |')
for path in sys.argv[1:]:
    R = json.load(open(path))
    for label in SHOW:
        if label not in R['rows']:
            continue
        r = R['rows'][label]
        s = np.array(r['ring_signal']) / r['n']
        n = np.array(r['ring_noise']) / r['n']
        good = (s > 0) & (S_ref > 0)
        nm = np.where(good, n * S_ref / np.where(good, s, 1), 0.0)
        v = np.array([nm[(RB == b) & good].sum() / N_ref[(RB == b) & good].sum() for b in range(3)])
        print('| %d (%s) | %s | %s | %s |' % (R['step'], R['split'], label, ' / '.join('%.3f' % x for x in v), ' / '.join('%.2f' % (1 / x) for x in v)))

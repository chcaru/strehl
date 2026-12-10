"""Fusion lane: markdown tables from run.py results.

  python tables.py widths <run.json> [...]        coherent widths and planes' worth per band, a few rings
  python tables.py est <run.json> [...]           estimators: noise at matched MTF against the election (or
                                                  the engine fold where present), and signal against it
"""
import json
import sys

import numpy as np

ORDER = ['engine fold (half stacks)', 'engine def (half stacks)', 'pyramid election', 'nearest plane', 'mean of 3 nearest', 'mean of all',
         'soft power 8, noise-free weights from B2', 'pyramid election p=2 on fine levels', 'pyramid election p=1 on fine levels',
         'pyramid energy-matched', 'pyramid energy-matched, checked', 'pyramid matched', 'pyramid matched normalised',
         'matched, band widths', 'matched, ring widths', 'placebo: matched, planes shuffled in depth']


def f3(v, fmt='%.2f'):
    return ' / '.join(fmt % x for x in v)


op = sys.argv[1]
for path in sys.argv[2:]:
    R = json.load(open(path))
    head = '%s, %s split, step %d, %d tiles' % (R['name'], R['split'], R['step'], len(R['tiles']))
    if op == 'widths':
        s = np.array(R['s_band'])
        s0 = np.array(R['s_band_unregistered'])
        f = np.array(R['ring_f'])
        sr = np.array(R['s_ring'], float)
        pick = [2, 4, 6, 9, 12, 15, 18, 21, 23]
        print('| %s | %s | %s | %s | %s |' % (head, f3(s), f3(1.7725 * s), f3(s0), ', '.join('%.2f: %.1f' % (f[i], 1.7725 * sr[i]) for i in pick)))
    else:
        rows = R['rows_vs_election'] if R.get('rows_vs_election') else R['rows']
        ref = 'engine fold (half stacks)' if 'engine fold (half stacks)' in rows else 'pyramid election'
        print('\n**%s** (reference: %s)\n' % (head, ref))
        print('| Estimator | signal B1 / B2 / B3 | noise as delivered | noise at matched MTF |')
        print('| --- | --- | --- | --- |')
        for label in ORDER:
            if label in rows:
                r = rows[label]
                print('| %s | %s | %s | %s |' % (label, f3(r['signal_rel']), f3(r['noise_rel']), f3(r['noise_at_matched_mtf'])))

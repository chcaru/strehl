"""Review step-pair: focus offsets between captures, from each render's own depth map.

    python -I depth.py

focus = Start + step x (fractional frame index) on each depth-map cell with contrast in both maps; the difference
against F1 over cells whose F1 focus lies 48 units or more inside the band. A capture whose lens lands at other
places for the same commanded positions (creep, a cold or warm body) shows a median offset; the spread shows the
depth maps' own error. Also, per arm, where its own depth map puts surfaces between its planes (the fractional part):
a uniform spread means no preference.
"""
import json
import pathlib

import numpy as np
import tifffile

READ = pathlib.Path('C:/strehl-scratch/impl/review-step-pair/m')
ARMS = {'F1': (24023, 8), 'F2': (24023, 8), 'C1': (24023, 12), 'P': (24023, 12), 'F1k3': (24023, 24),
        'F1k4-fit': (24023, 32)}


def load(tag):
    d = tifffile.imread(str(READ / tag / 'result.depth.tif')).astype(np.float64)
    meta = json.loads((READ / tag / 'result.depth.json').read_text())
    return d[0], d[1] > 0, meta


i1, c1, m1 = load('F1')
f1 = ARMS['F1'][0] + 8 * i1
inside = c1 & (f1 >= 24071) & (f1 <= 24455)
print('F1 depth meta', {k: m1[k] for k in m1 if not isinstance(m1[k], (list, dict))})
for tag, (st, step) in ARMS.items():
    if tag == 'F1' or not (READ / tag / 'result.depth.tif').exists():
        continue
    i, c, m = load(tag)
    if i.shape != i1.shape:
        print(tag, 'shape', i.shape, 'differs from', i1.shape)
        continue
    f = st + step * i
    ok = inside & c
    dd = (f - f1)[ok]
    frac = (i[ok] % 1.0)
    print('%-9s cells %6d | focus minus F1: median %+6.2f  p10 %+6.2f  p90 %+6.2f  mad %.2f | own fraction between '
          'planes: quartiles %s' % (tag, ok.sum(), np.median(dd), np.percentile(dd, 10), np.percentile(dd, 90),
                                    np.median(np.abs(dd - np.median(dd))),
                                    np.round(np.percentile(frac, [25, 50, 75]), 2).tolist()))

# the offset against F1's focus (does it grow through the run?)
for tag in ('F2', 'C1', 'P'):
    i, c, m = load(tag)
    st, step = ARMS[tag]
    f = st + step * i
    ok = inside & c
    bins = np.arange(24071, 24456, 48)
    row = []
    for lo in bins[:-1]:
        s = ok & (f1 >= lo) & (f1 < lo + 48)
        row.append('%d:%+.1f' % (lo, np.median((f - f1)[s])) if s.sum() > 50 else '%d:-' % lo)
    print('%-3s offset by F1 focus (48-unit bins): %s' % (tag, ' '.join(row)))

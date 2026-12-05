"""Print the twin-plane drift series from twins.json (twin-register.py).  python twin-summary.py <twins.json> [series.jsonl]"""
import json
import sys

import numpy as np

t = json.load(open(sys.argv[1]))
t0 = t['reference_began_unix']
marks = []
if len(sys.argv) > 2:
    for line in open(sys.argv[2]):
        r = json.loads(line)
        if r.get('label') in ('light', 'camera', 'camera-back', 'aperture'):
            marks.append((r['unix'] - t0, r))
print('positions', t['positions'])
print('control', {k: round(v, 3) for k, v in t['control']['read'].items() if k in ('ty', 'tx', 'scale_ppm', 'rot_urad', 'resid_rms')})
print('%-22s %7s %7s %7s %8s %8s %7s %6s | scale by position (ppm)' % ('pass', 'min', 'ty', 'tx', 'scale', 'rot', 'resid', 'flux'))
rows = []
for p in sorted(t['passes'], key=lambda p: p['began_unix']):
    f = [x for x in p['fits'] if x]
    m = lambda k: float(np.median([x[k] for x in f]))
    minutes = (p['began_unix'] - t0) / 60
    for when, r in marks:
        if r.get('_shown') is None and when / 60 < minutes:
            r['_shown'] = True
            print('   -- %6.1f min: %s' % (when / 60, {k: v for k, v in r.items() if k not in ('unix', '_shown')}))
    print('%-22s %7.1f %7.2f %7.2f %8.1f %8.1f %7.3f %6.3f | %s' % (
        p['label'], minutes, m('ty'), m('tx'), m('scale_ppm'), m('rot_urad'), m('resid_rms'), m('flux_ratio'),
        ' '.join('%5.0f' % x['scale_ppm'] for x in f)))
    rows.append((minutes, m('ty'), m('tx'), m('scale_ppm'), m('rot_urad')))

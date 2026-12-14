"""Lane frame-blur, round 14: summary of r14_abs.py's rows per block (and S-on's two halves).

  python r14_abs_summary.py <abs.json>
"""
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
rows = [dict(f, plane=p['plane']) for p in d['planes'] for f in p['frames']]
sets = [('S-on', lambda r: r['stack'] == 'S-on'), ('S-on planes 1-8', lambda r: r['stack'] == 'S-on' and r['plane'] <= 8),
        ('S-on planes 9-16', lambda r: r['stack'] == 'S-on' and r['plane'] > 8),
        ('S-after', lambda r: r['stack'] == 'S-after'), ('A2 (still null)', lambda r: r['stack'] == 'A2'),
        ('ordinary Start', lambda r: r['stack'] == 'ordinary')]
q = lambda v, f: float(np.percentile(v, f))
for name, sel in sets:
    rs = [r for r in rows if sel(r)]
    qa = np.array([r['Qa'] for r in rs])
    L = np.array([r['L_photosites'] for r in rs if 'L_photosites' in r])
    th = np.array([r['point_theta'] for r in rs if 'point_theta' in r])
    sm = qa < 0.970
    thq = np.array([r['theta'] for r in rs if r['Qa'] < 0.970])
    sy = np.array([r['shift_yx'][0] for r in rs]); sx = np.array([r['shift_yx'][1] for r in rs])
    print('%-18s frames %3d | Qa median %.3f p10 %.3f min %.3f, under 0.970: %d (%.2f) | spectral theta of the '
          'smeared %s | points: length %.2f photosites (p10 %.2f, p90 %.2f), direction %.1f deg (p10 %.1f, p90 %.1f) | '
          'shift sd y %.2f x %.2f lattice px' % (
              name, len(rs), np.median(qa), q(qa, 10), qa.min(), sm.sum(), sm.mean(),
              '%.1f' % np.median(thq) if len(thq) else '-', np.median(L), q(L, 10), q(L, 90), np.median(th),
              q(th, 10), q(th, 90), sy.std(), sx.std()))

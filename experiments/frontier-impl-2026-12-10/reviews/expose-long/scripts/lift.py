"""Review of lane expose-long: the restoration's lift per channel on each capture, same capture on over off,
textured tiles: amplitude sqrt(C(X-d, X-nr) / O(X-nr)) (what the restored render carries of the unrestored one's
content, per unit of it) and own power O(X-d) / O(X-nr). Same capture, so no session, focus or noise difference
enters; only the restoration."""
import json
import sys

import numpy as np

sys.path.insert(0, '.')
import measure as M

sel = json.loads((M.TIL / 'select.json').read_text())['tiles']
idx = np.array([i for i, r in enumerate(sel) if r['textured']])
out = {}
for X in ('B5', 'B6', 'B7'):
    d, n = np.asarray(M.tiles(X + '-d')[idx], np.float64), np.asarray(M.tiles(X + '-nr')[idx], np.float64)
    C = M.cross(n, d)
    On, Od = M.own_power(n), M.own_power(d)
    out[X] = {}
    for k in ('B1', 'B2', 'B3'):
        lift = np.median(C[k] / On[k], 0)
        pw = np.median(Od[k] / On[k], 0)
        out[X][k] = dict(cross_lift=lift.tolist(), power_lift=pw.tolist())
        print('%s %s  cross lift R %.3f G %.3f B %.3f   own power lift R %.3f G %.3f B %.3f' % ((X, k) + tuple(lift) + tuple(pw)))
for k in ('B1', 'B2', 'B3'):
    r = np.array(out['B7'][k]['cross_lift']) / (0.5 * (np.array(out['B5'][k]['cross_lift']) + np.array(out['B6'][k]['cross_lift'])))
    print('B7 lift over the 1 s lift %s  R %.3f G %.3f B %.3f' % ((k,) + tuple(r)))
(M.RES / 'lift.json').write_text(json.dumps(out, indent=1) + '\n')

"""Lane qf-veil-surface (b): score a surface against the hand readings, by the pass lines in the record.

    python -I score.py <points json> <hand json> <step n> <out.json> <surface npz for region 0> [region 1 npz ...]

Per point: the surface's depth D at the point (level-1 grid, the nearest coefficient; the 3 x 3 median of the
defined values when the point's own is undefined), alpha and the near-layer flag. Surface points pass if D lies in
[lo - n, hi + n]; ground points pass if alpha there is under 0.5; unreadable points (null) are listed, not scored.
Also reported: the signed distance of D in front of the hand range (D - hi when D > hi), in frames and in T.
"""
import json
import sys

import numpy as np

pts = json.load(open(sys.argv[1]))['points']
hand = json.load(open(sys.argv[2]))
n = float(sys.argv[3])
outp = sys.argv[4]
surf = [np.load(p) for p in sys.argv[5:]]
rows, ok_s, ok_g, n_s, n_g = [], 0, 0, 0, 0
for p in pts:
    s = surf[p['region']]
    c1 = s['cut1']
    j, i = int(round(p['y'] / 4)) - c1[1], int(round(p['x'] / 4)) - c1[0]
    D, A = s['D'], s['alpha']
    dv = float(D[j, i])
    if not np.isfinite(dv):
        win = D[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2]
        win = win[np.isfinite(win)]
        dv = float(np.median(win)) if win.size else float('nan')
    a = float(A[j, i])
    r = dict(id=p['id'], cat=p['cat'], D=round(dv, 1) if np.isfinite(dv) else None, alpha=round(a, 2),
             near=bool(s['near'][j, i]), T=round(float(s['T']), 2))
    h = hand.get(p['id'], 'absent')
    if p['cat'] == 'ground':
        r['pass'] = a < 0.5
        n_g += 1
        ok_g += r['pass']
    elif h is None or h == 'absent':
        r['pass'] = 'unreadable'
    else:
        lo, hi = h
        r['hand'] = h
        r['pass'] = bool(np.isfinite(dv) and lo - n <= dv <= hi + n)
        r['in_front_frames'] = round(dv - hi, 1) if np.isfinite(dv) and dv > hi else 0.0
        r['in_front_T'] = round(r['in_front_frames'] / float(s['T']), 2)
        n_s += 1
        ok_s += r['pass']
    rows.append(r)
res = dict(surface_points=n_s, surface_pass=ok_s, surface_share=round(ok_s / max(n_s, 1), 3), ground_points=n_g,
           ground_pass=ok_g, points=rows)
json.dump(res, open(outp, 'w'), indent=1)
for r in rows:
    print(r)
print('surface', ok_s, '/', n_s, 'ground', ok_g, '/', n_g)

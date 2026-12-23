"""Question 1: the real hot sites over 15 DN that the new map leaves out, and why.   python missed.py MATCH.npz LEFT.json

Eight four-shot groups of pass B, spread as the program spreads them. For each site: its excess over the second highest of its ring in units of the model's sigma (least of the four shots), the level round it, whether anything the light test reads is clipped, group by group."""
import json
import sys

import numpy as np

from common import B, hs, peak

z = np.load(sys.argv[1])
left = {(r['x'], r['y']): r for r in json.load(open(sys.argv[2]))}
k = (z['B_e'] > 15) & ~z['B_in']
P = list(zip(z['B_x'][k].tolist(), z['B_y'][k].tolist(), z['B_e'][k].tolist()))
gs = [g for g in hs.groups(B) if g['tier'] == 'base']
n = len(gs)
at = [(i * (n - 1) + 3) // 7 for i in range(8)]
RB = [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
GR = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]
rows = {p[:2]: [] for p in P}
for g in at:
    acc = {p[:2]: [] for p in P}
    for f in hs.frames(B, gs[g]['files'], workers=1):
        for x, y, _ in P:
            o = GR if (x + y) % 2 else RB
            r = sorted(int(f[y + a, x + b]) for a, b in o if 0 <= y + a < 6336 and 0 <= x + b < 9504)
            w = f[max(y - 3, 0):y + 4, max(x - 3, 0):x + 4]
            acc[x, y].append(((int(f[y, x]) - r[-2]) / float(hs.sigma(max(r[-2], 0))), int(f[y, x]) - r[len(r) // 2], r[len(r) // 2], int(w.max()) >= .95 * 14848))
    for q, v in acc.items():
        rows[q].append((round(min(a[0] for a in v), 1), round(np.mean([a[1] for a in v])), round(np.mean([a[2] for a in v])), any(a[3] for a in v)))
for x, y, e in P:
    r = left.get((x, y), {})
    print((x, y), 'dark %.0f DN' % e, 'in the picture off %s new %s at level %s' % (r.get('off_score'), r.get('new_score'), r.get('level')))
    print('    least sigma over the 2nd of the ring', [v[0] for v in rows[x, y]], 'excess', [v[1] for v in rows[x, y]], 'level', [v[2] for v in rows[x, y]], 'clipped near', sum(v[3] for v in rows[x, y]))
print('peak GB %.1f' % peak[0])

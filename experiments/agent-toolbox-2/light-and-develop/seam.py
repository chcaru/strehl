"""Would the join between two light settings show? A mirror shows the lamp's own brightness, so where both settings fill a cell's lobe there is no step.

    python seam.py OUT.json

For two runs of planes: every cut and every pair of elevations (panels left and right). shown: wing cases lit in their own run. both: of the cells within 3 planes of the cut, the
share that is lit, or dark, under both settings alike. Also: how much of the body has no plane that is sharp (contrast 0 in the depth map), the places with nothing measured."""
import json
import sys

import numpy as np

from sources import panel
from shape import SCALE, mirror, surface

s = surface(8)
e = s['elytra']
r, z = mirror(s['n'])[e], (s['z'] / SCALE)[e]
lens = np.degrees(np.arccos(r[:, 2].clip(-1, 1))) < 14
L = {}
for up in range(20, 85, 5):
    q = np.vstack([panel(200, up, 300, 200, 1), panel(200, up, 300, 200, -1)])
    c = np.zeros(len(r), bool)
    for i in range(0, len(q), 400):
        c |= (r @ q[i:i + 400].T).max(1) > np.cos(np.radians(7))
    L[up] = c & ~lens
rows = []
for cut in np.arange(75, 111, 2.5):
    lo, near = z < cut, np.abs(z - cut) < 3
    for a in L:
        for b in L:
            rows.append((float((np.where(lo, L[a], L[b])).mean()), float((L[a] == L[b])[near].mean()), float(cut), a, b))
rows.sort(reverse=True)
out = dict(best=rows[:3])
for lim in (.8, .9, .95):
    out['best with %.2f alike at the cut' % lim] = next(q for q in rows if q[1] >= lim)
b = s['body']
out['no sharp plane'] = {k: float((s['contrast'][q] == 0).mean()) for k, q in (('body', b), ('wing cases', e), ('thorax', b & ~e))}
for k, v in out.items():
    print(k, v)
json.dump(out, open(sys.argv[1], 'w'), indent=1)

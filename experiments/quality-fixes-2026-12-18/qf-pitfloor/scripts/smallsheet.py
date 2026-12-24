"""The worst losses of small.py as crops.    python -B smallsheet.py <tag> <bright|dark> <out.png>     rows: the 6 worst; 40 px a panel, 4 x
Panels: the haze rule; the rule with F5; the rule with the lower limit held; the plane that shows the thing best; today's fold."""
import json
import sys

import cv2
import numpy as np

import fold
import sheet

tag, kind, out = sys.argv[1:4]
D = 'G:/strehl-work/qf-pitfloor/stage/small-%s' % tag
z, r = np.load(D + '.npz'), json.load(open(D + '.json'))
S = fold.opened(tag)
rows = []
for n, (y, x, j, k, px) in [q for q in r.items() if q[0].startswith(kind)][:6]:
    c = np.s_[y - 20:y + 20, x - 20:x + 20]
    p = fold.picture(S.raw(j)[:12], 1)[c]
    g = .6 / np.percentile(z['rule cf'][c], 90)
    rows.append(np.hstack([sheet.tile(np.rot90(q), g, 4, t) for t, q in ((n, z['rule cf'][c]), ('F5 %.2f' % k, z['cf + F5'][c]), ('least held', z['cf, least held'][c] if 'cf, least held' in z.files else z['rule cf'][c] * 0),
                                                                        ('plane %d' % j, p), ('today', z['today'][c]))]))
    ux, uy = 2 * S.y + y, 9503 - 2 * S.x - x
    print(n, 'upright', ux, uy, 'plane', j, 'F5 keeps', round(k, 2), 'px', px)
h = max(q.shape[1] for q in rows)
a, b = np.vstack(rows[:3]), np.vstack(rows[3:])
cv2.imwrite(out, np.hstack([a, b]))

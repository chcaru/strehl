"""The forms at the places shown, green, one gain a row.    python -B formsheet.py <tag> <place,place,...> <out.png> <half> <times>
Panels: today; lower end held; the haze rule; the rule with the lower end held; the rule, F5 and the lower end held; the captured plane that holds the place."""
import json
import sys

import cv2
import numpy as np

import fold
import sheet

tag, places, out, half, times = sys.argv[1], sys.argv[2].split(','), sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
z = np.load('G:/strehl-work/qf-pitfloor/stage/cells-%s.npz' % tag)
j = json.load(open('G:/strehl-work/qf-pitfloor/stage/%s-depth.json' % tag))
S = fold.opened(tag)
rows = []
for q in places:
    y, x = j['here'][q]
    c = np.s_[y - half:y + half, x - half + 1:x + half + 1]
    p = fold.picture(S.raw(j['best'][q])[:12], 1)[c]
    g = .45 / np.median(p)
    rows.append(np.hstack([sheet.tile(np.rot90(v), g, times, n) for n, v in (('today', z['today'][c]), ('least held', z['least held'][c]), ('rule cf', z['rule cf'][c]), ('cf, least held', z['cf, least held'][c]),
                                                                             ('cf + F5, held', z['cf + F5, least held'][c]), ('plane %d' % j['best'][q], p))]))
cv2.imwrite(out, np.vstack(rows))

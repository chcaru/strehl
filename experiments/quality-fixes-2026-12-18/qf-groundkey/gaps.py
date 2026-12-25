"""Every hole of the outline that is large enough to matter, on lifted native crops, to be called skin or true gap by eye.

    python gaps.py SUBJECT [LEAST_PX]     look/SUBJECT-holes-N.png ; the hole's edge in red ; its centre and size underneath
"""
import sys

import cv2
import numpy as np

import common as K
import outline as O
from common import W

s, least = sys.argv[1], int((sys.argv + ['2000'])[2])
_, _, lab, st, holes, _ = O.animal(s, True)
rows, n = [], 0
for px, i in [h for h in holes if h[0] >= least]:
    x, y, w, h = st[i, :4] * O.C
    m = lab == i
    iy, ix = np.nonzero(m)
    k = np.argmax(cv2.distanceTransform(m[y // 4:(y + h) // 4, x // 4:(x + w) // 4].astype(np.uint8).copy(), cv2.DIST_L2, 3))
    cy, cx = np.unravel_index(k, (h // 4, w // 4))
    cx, cy = x + cx * 4 + 2, y + cy * 4 + 2
    n2 = 300
    a, b = int(np.clip(x + w // 2 - n2 // 2, 0, K.WD - n2)), int(np.clip(y + h // 2 - n2 // 2, 0, K.HT - n2))
    q = K.lift(K.crop8(s, 'off', a, b, n2), 5).copy()
    t = cv2.resize(m[b // 4:(b + n2) // 4 + 1, a // 4:(a + n2) // 4 + 1].astype(np.uint8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
    t = t[b % 4:, a % 4:][:n2, :n2]
    cs, _ = cv2.findContours(t, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(q, cs, -1, (255, 0, 0), 1)
    rows.append(('%d,%d  %d px' % (cx, cy, px), q))
rows = [rows[i:i + 5] for i in range(0, len(rows), 5)]
for i in range(0, len(rows), 4):
    K.sheet(rows[i:i + 4], W / 'look' / ('%s-holes-%d.png' % (s, i // 4)))
print(s, sum(map(len, rows)), 'holes')

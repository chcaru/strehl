"""One scarab at four angles, from one capture: `like` (two handfuls of touches: this is shell, that is not) and `tilt`.
    python turned.py OUT-DIR"""
import math
import sys

import cv2
import numpy as np

import kit
from colour import dominant, tilt
from like import edge, like, traits_of

out = sys.argv[1]
g, k = kit.small('gs', 2), kit.keep('gs', 2)
g = np.maximum(np.rot90(g[90:3170, 200:4520]) - 4.6e-4, 0).copy()          # head up; the ground's level taken off
k = np.rot90(k[90:3170, 200:4520]).copy()
YES = [(1850, 1700, 12), (1400, 2000, 12), (1500, 770, 12), (2470, 2460, 8), (850, 2990, 5), (830, 3400, 8), (879, 370, 6), (2528, 2400, 10), (640, 3040, 6)]
NO = [(620, 3005, 3), (575, 2950, 5), (705, 3065, 3), (632, 2964, 3), (1234, 545, 8), (1200, 590, 6), (2538, 2692, 4), (2388, 2720, 2)]
F, names = traits_of(g)
m, why = like(F, names, YES, NO)
print('shell and not dust because:', '; '.join(why))
m = edge(m, g)
del F
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))      # noqa: E731
w, p = dominant(cv2.GaussianBlur(g, (0, 0), 1.2))
warm = np.where(np.isfinite(w), np.clip((w - 572) / 10, 0, 1), 1)
am = (S(.12, .35, p) * (1 - warm) + S(.45, .72, p) * warm) * np.clip(m * 5, 0, 1)
am = cv2.GaussianBlur(am.astype(np.float32), (0, 0), 1.5)
rows = []
for a in (0, 30, 45, 60):
    f = math.sqrt(1 - (math.sin(math.radians(a)) / 1.6) ** 2)
    v = np.vstack([tilt(b, f, q) if a else b for b, q in zip(np.array_split(g, 8), np.array_split(am, 8))])
    im = kit.show(v, .20, k)
    kit.save(im, f'{out}/turned-{a:02d}.jpg', 95)
    rows.append((f'computed: slid as from square on to {a} deg (x{f:.3f})' if a else 'the capture, untouched', im))
s = [cv2.resize(im, None, fx=.30, fy=.30, interpolation=cv2.INTER_AREA) for _, im in rows]
kit.save(np.hstack(s), f'{out}/turned-row.jpg', 93)
C = dict(shell=(1850, 1650), leg=(330, 2850), neck=(1250, 800), head=(1150, 350))
kit.sheet([[(f'{a}; ({x},{y})', im[y:y + 400, x:x + 400]) for a, im in rows] for n, (x, y) in C.items()], f'{out}/turned-crops.jpg')

M = np.repeat((am * 255).astype(np.uint8)[..., None], 3, 2)            # what was called shell; and the touches that said so
Q = rows[0][1].copy()
for pts, c in ((YES, (0, 255, 0)), (NO, (255, 0, 255))):
    for x, y, r in pts:
        cv2.circle(Q, (x, y), r + 26, c, 7)
kit.save(cv2.resize(np.hstack([Q, M]), None, fx=.36, fy=.36, interpolation=cv2.INTER_AREA), f'{out}/turned-selection.jpg', 92)

"""Places by eye before any development: the sharp shot, today, the rule, `bounded`, each with and without the glint layer. Root of the light, the same for every picture, 3 times enlarged by whole px.
    python -B eye.py <subject> <out.png> <half side> <x,y> ..."""
import sys

import cv2

from fin import *
name, to, r, *spots = sys.argv[1:]
r = int(r)
X, Y = corner(name)
rows = []
for s in spots:
    x, y = map(int, s.split(','))
    f = OUT / name / 'cuts' / ('%d-%d.npz' % (x, y))
    row = []
    if f.exists():
        c = np.load(f)['cut']
        m = c.shape[0] // 2
        row.append(c[m - r:m + r, m - r:m + r])
    else:
        row.append(np.zeros((2 * r, 2 * r, 3), 'f4'))
    for a in ('today', 'rule', 'bounded', 'today, no layer', 'rule, no layer', 'bounded, no layer'):
        row.append(up(arm(name, a))[y - Y - r:y - Y + r, x - X - r:x - X + r])
    top = max(np.percentile(row[1], 99.5), 1e-3)
    rows.append(np.concatenate([np.pad(np.clip(np.maximum(v, 0) / top, 0, 1) ** (1 / 2.2), ((2, 2), (2, 2), (0, 0))) for v in row], 1))
v = (255 * np.concatenate(rows)).astype('u1')
cv2.imwrite(to, np.repeat(np.repeat(v, 3, 0), 3, 1)[:, :, ::-1])

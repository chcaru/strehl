"""python armsheet.py <subject> <list.npy or x,y> <out.jpg> <n> [size] [zoom] [stops]: the sharp shot, today, the rule, at +stops;
then as developed today and with the rule, and the chosen picture."""
import sys

import lines as L
from lines import mat
import cv2
import numpy as np

mat.guard()
s, q, path, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
size, zoom, st = (float(v) for v in (sys.argv[5:] + ['56', '5', '3'][len(sys.argv) - 5:]))
size, zoom = int(size), int(zoom)
at = [tuple(map(int, p.split(','))) for p in q.split()] if ',' in q else [(int(v[1]), int(v[2])) for v in np.load(q)[:n]]
X, Y = mat.corner(s)
H, W = mat.shape(s)
rows = []
for x, y in at:
    x0 = min(max(x - size // 2, X), X + W - size)
    y0 = min(max(y - size // 2, Y), Y + H - size)
    c = np.s_[y0 - Y:y0 - Y + size, x0 - X:x0 - X + size]
    k = mat.sharp(s, x, y)
    cells = [mat.show(mat.shot(s, k, x0, y0, size, size), st), mat.show(np.array(mat.finished(s)[c]), st), mat.show(np.array(mat.finished(s, 'rule')[c]), st),
             np.array(mat.seen(s)[c]), np.array(mat.seen(s, 'rule')[c])]
    t = [f'{x},{y} plane {k} +{st:.0f}', f'today +{st:.0f}', f'rule +{st:.0f}', 'today, developed', 'rule, developed']
    if s in mat.FINAL:
        fx, fy = mat.frame(s)
        cells.append((mat.final(s, x0 - fx, y0 - fy, size, size) / 257. + .5).astype('u1'))
        t.append('chosen')
    rows.append(mat.row(cells, t, zoom))
cv2.imwrite(path, np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])

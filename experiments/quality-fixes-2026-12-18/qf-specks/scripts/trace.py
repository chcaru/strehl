"""qf-specks: what all shots of a four-shot capture hold at one place of the master.

    python -I trace.py <picture> <X> <Y>

Every shot of every group (highlight companions too, through their base plane's own map), placed by the render's map:
the brightest site within 6 px of the place over the median of the 17 x 17 round it, the ten highest, with patches."""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic
import sp

name, X, Y = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
folder = sp.STACKS[name]
pl = pic.Place(name)
order = sorted(sp.base(folder))
idx = {o: i for i, o in enumerate(order)}
J = [(g['ordinal'], g['shutter'], m, f) for g in sp.groups(folder) if len(g['files']) == 4 and g['ordinal'] in idx for m, f in enumerate(g['files'])]


def one(j):
    o, sh, m, f = j
    a = sp.decode(folder, f)
    x, y = pl.to_sensor(idx[o], np.array([X]), np.array([Y]))
    x, y = int(round(float(x[0]))), int(round(float(y[0])))
    c = a[max(y - 8, 0):y + 9, max(x - 8, 0):x + 9].astype(int)
    k = c[2:15, 2:15]
    return k.max() - np.median(c), o, sh, m + 1, x, y, c[5:12, 5:12]


with ThreadPoolExecutor(4) as ex:
    R = sorted(ex.map(one, J), key=lambda r: -r[0])
print(name, (X, Y), len(J), 'shots; the ten highest over their own median:')
for r in R[:10]:
    print('  %6.0f DN plane %d, %.4g s, shot %d, site near (%d, %d)' % r[:6])
for r in R[:2]:
    print(r[6])

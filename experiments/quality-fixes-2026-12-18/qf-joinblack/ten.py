"""Ten faulty pixels followed through the joining: the three furthest under and the two furthest over what the shots hold, in noises, at each of two places.
    python -B ten.py <folder> <plane> <folder with the mend> [<folder> <plane> <folder with the mend>]"""
import sys

from ways import *

a = sys.argv[1:]
print('each: colour and place in the cut; the long exposure: its four samples round the site (DN over black), its pull; the brightest raw code of those four, and the clipped one that the window finds and how far; '
      'the weight; the short exposure: its four samples in whole steps, its pull, times the ratio; what is written; with the mend')
for f, k, m in zip(a[::3], a[1::3], a[2::3]):
    P, M = Plane(f, int(k)), Plane(m, int(k))
    w, short, long = P.weight(), P.pulled(1, P.short.light), P.pulled(0, P.base.light)
    under, over = P.faults(P.today)
    down, up = np.where(under, (P.low - P.today) / P.under, 0), np.where(over, (P.today - np.where(over, P.high, 0)) / P.over, 0)
    pick = [np.unravel_index(i, down.shape) for i in np.argsort(down.ravel())[::-1][:3]] + [np.unravel_index(i, up.shape) for i in np.argsort(up.ravel())[::-1][:2]]
    print('%s, plane %s, ratio %.1f' % (pathlib.Path(f).name, k, P.ratio))
    for p, y, x in pick:
        dx, dy, c = P.sites[p]
        (X, Y), (U, V) = [(P.at[g][0][p, y, x], P.at[g][1][p, y, x]) for g in (0, 1)]
        fx, fy, sx, sy = [int(np.floor(v)) for v in (X, Y, U, V)]
        four = lambda q, a, b: ' '.join('%.0f' % q[b + j, a + i] for j in (0, 1) for i in (0, 1))
        box = P.base.raw[fy - 6:fy + 8, fx - 6:fx + 8] >= PIN
        q = np.argwhere(box)
        far = np.hypot(q[:, 1] + fx - 6 - X, q[:, 0] + fy - 6 - Y).min()
        print('  %-5s %3d,%3d  long %s pull %.0f | raw %d, clipped %.1f px away | weight %.2f | short %s pull %.2f, x ratio %.0f | written %.0f | mend %.0f' % (
            ('red', 'green', 'blue')[c], 2 * x + dx, 2 * y + dy, four(P.base.bare[c], fx, fy), long[p, y, x], max(P.base.raw[fy + j, fx + i] for j in (0, 1) for i in (0, 1)), far,
            w[p, y, x], four(P.short.bare[c], sx, sy), short[p, y, x], P.ratio * short[p, y, x], P.today[p, y, x], M.today[p, y, x]))

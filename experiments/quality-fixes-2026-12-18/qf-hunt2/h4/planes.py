"""Which placed planes carry a lattice pattern at a place? python planes.py <subject> <x> <y> [half]
For each plane: the signed mean of dx, dy and dc for red, green, blue over the square, in thousandths of white (linear), and
the plane's mean light there; and the same for the merge before the finish, and finished."""
import sys

import lines as L
from lines import mat
import numpy as np


def rows(s, x, y, half):
    X, Y = mat.corner(s)
    sl = np.s_[y - Y - half - 4:y - Y + half + 4, x - X - half - 4:x - X + half + 4]
    M = np.array(mat.MATRIX[s], 'f4').T
    def one(a):
        o = []
        for c in range(3):
            d = L.modes(np.ascontiguousarray(a[..., c]).astype('f4'), x - half - 4, y - half - 4)
            o += [float(d[m][4:-4, 4:-4].mean()) for m in ('dx', 'dy', 'dc')]
        return np.array(o) * 1000, a[4:-4, 4:-4].mean((0, 1)) * 1000
    yield 'whole', one((np.asarray(mat._window(s).whole[sl]) / mat.WHITE) @ M)
    yield 'nolayer', one(np.array(mat.finished(s, 'today-no-layer')[sl]))
    yield 'merge', one(np.array(mat.finished(s)[sl]))
    for k in range(mat.count(s)):
        yield k, one((mat.plane(s, k)[sl] / mat.WHITE) @ M)


if __name__ == '__main__':
    mat.guard()
    s, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    r = list(rows(s, x, y, int(sys.argv[4]) if len(sys.argv) > 4 else 12))
    print('                Rx     Ry     Rc     Gx     Gy     Gc     Bx     By     Bc   | light R G B, thousandths of white')
    big = sorted(r[3:], key=lambda q: -np.abs(q[1][0]).max())[:14]
    for k, (o, l) in r[:3] + sorted(big):
        print('%8s' % k, ' '.join('%6.2f' % v for v in o), '|', ' '.join('%6.1f' % v for v in l))
    print('median of |.| over all planes', np.median([np.abs(o) for _, (o, _) in r[3:]], 0).round(2))

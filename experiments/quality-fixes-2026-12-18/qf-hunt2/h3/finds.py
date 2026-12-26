"""The crop rows of the finds.   python finds.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import cv2                                                                                                                      # noqa: E402
import numpy as np                                                                                                              # noqa: E402

mat.guard()
HERE = pathlib.Path(__file__).resolve().parent / 'crops'


def chosen(s, x, y, n):
    fx, fy = mat.frame(s)
    return (mat.final(s, x - n // 2 - fx, y - n // 2 - fy, n, n) / 257 + .5).astype('u1')


def lin(s, x, y, n, stops):
    return mat.show(mat.linear(s, x - n // 2, y - n // 2, n, n), stops)


def write(name, rows):
    w = max(r.shape[1] for r in rows)
    cv2.imwrite(str(HERE / name), np.vstack([np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])


# 1. the weave: five places of the chosen green scarab, 4 times; then one place 1 : 1
P = [(3738, 3135), (2138, 4683), (3346, 2911), (3710, 2051), (2090, 5495)]
write('weave-chosen.jpg', [mat.row([chosen('scarab', x, y, 64) for x, y in P], ['%d,%d' % p for p in P], 4)])
write('weave-native.jpg', [mat.row([chosen('scarab', 3738, 3135, 300), chosen('scarab', 2138, 4683, 300)], ['3738,3135 at 1 : 1', '2138,4683 at 1 : 1'], 1)])

# 2. where it comes from: one place of the window through the steps
s, M = 'scarab', np.array(mat.MATRIX['scarab'], 'f4').T
X, Y = mat.corner(s)
rows = []
for x, y in ((4338, 5303), (3906, 4867)):
    n = 64
    a, b = y - n // 2 - Y, x - n // 2 - X
    arm = lambda f: mat.show(np.load(mat.G / 'qf-scarabfaults/arr' / f, mmap_mode='r')[a:a + n, b:b + n] / mat.WHITE @ M, 1.)         # noqa: E731
    k = mat.sharp(s, x, y)
    c = [mat.show(mat.shot(s, k, x - n // 2, y - n // 2, n, n), 1.), arm('fold-haze_nolift.npy'), arm('fold-haze.npy'),
         mat.show(np.array(mat.finished(s, 'today-no-layer')[a:a + n, b:b + n]), 1.), chosen(s, x, y, n)]
    rows.append(mat.row(c, ['%d,%d shot %d' % (x, y, k), 'fold, lift off', 'fold, as today', 'restored, no layer', 'chosen'], 4))
write('weave-steps.jpg', rows)

# 3. the filled fields of the chosen black jewel beetle
rows = [mat.row([lin('beetle', 601, 5360, 200, 1.5), chosen('beetle', 601, 5360, 200)], ['601,5360 master', 'chosen'], 2)]
for x, y in ((1095, 4850), (5727, 4923), (463, 8116)):
    rows.append(mat.row([lin('beetle', x, y, 100, 1.5), chosen('beetle', x, y, 100)], ['%d,%d master' % (x, y), 'chosen'], 4))
write('fields-chosen.jpg', rows)
write('fields-native.jpg', [mat.row([chosen('beetle', 640, 5360, 390)], ['640,5360 chosen, 1 : 1'], 1)])

"""Does any single placed plane hold the weave? At the twelve strongest weave places inside the scarab's window: the strength (codes) in the merge without
the glint layer, in the two folds (lift off, as today), and the most in any of the window's planes, with the same display.   python planes.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402

import pick                                                                                                                     # noqa: E402
import scan                                                                                                                     # noqa: E402
import steps as S                                                                                                               # noqa: E402

mat.guard()
X, Y = mat.corner('scarab')
M = np.array(mat.MATRIX['scarab'], 'f4').T
q, _ = pick.places('nolayer-scarab', 'W', 12)
n = 96


def most(a):                                                 # the strongest weave within 16 px of the middle
    o = scan.weave(np.ascontiguousarray(a))[0][0]
    return float(o[n // 8 - 4:n // 8 + 4, n // 8 - 4:n // 8 + 4].max())


cut = lambda a, x, y: np.array(a[y - 48 - Y:y + 48 - Y, x - 48 - X:x + 48 - X])                                                     # noqa: E731
fin = mat.finished('scarab', 'today-no-layer')
off, on = (np.load(mat.G / 'qf-scarabfaults/arr' / f, mmap_mode='r') for f in ('fold-haze_nolift.npy', 'fold-unset.npy'))
best = np.zeros((len(q), mat.count('scarab')))
for k in range(mat.count('scarab')):
    p = mat.plane('scarab', k)
    for i, (x, y, _) in enumerate(q):
        best[i, k] = most(S.codes(cut(p, x, y) / mat.WHITE @ M))
    del p
for i, (x, y, _) in enumerate(q):
    print('%d,%d: finished %.1f, fold with the lift off %.1f, fold as today %.1f, most in any of %d planes %.1f, planes with 2 or more: %d'
          % (x, y, most(S.codes(cut(fin, x, y))), most(S.codes(cut(off, x, y) / mat.WHITE @ M)), most(S.codes(cut(on, x, y) / mat.WHITE @ M)), best.shape[1], best[i].max(), (best[i] >= 2).sum()))

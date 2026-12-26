"""The test that would kill the cause: is the 2 px grid only where the merge changes plane between neighbouring blocks of 2 px?

qf-scarabfaults kept the winning plane of each px at eight sizes (win-0 finest) for its fold `haze_win`. For each tile of 16 px: the mean jump of
the winner (in planes, cut at 20) over the even gaps, at sizes 0 to 2; then E / O (quad.py) of the fold in bins of that jump. If tiles without a
jump hold the grid too, the cause is dead."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402

mat.guard()
D = mat.G / 'qf-scarabfaults/arr'
z = np.load('G:/strehl-work/qf-hunt2/h3/arm-haze-quad.npz')
E, O, (cx, cy) = z['E'], z['O'], z['corner']
X, Y = mat.corner('scarab')
i, j, (h, w) = cy - Y, cx - X, E.shape
J = []
for s in range(3):
    a = np.load(D / ('win-%d.npy' % s), mmap_mode='r')
    print('size', s, a.shape)
    a = np.array(a[i:i + h * 16, j:j + w * 16], 'f4')[::2, ::2]
    q = np.zeros(a.shape, 'f4')
    q[:, 1:] += np.minimum(np.abs(np.diff(a, axis=1)), 20)
    q[1:] += np.minimum(np.abs(np.diff(a, axis=0)), 20)
    J.append((q / 2).reshape(h, 8, w, 8).mean((1, 3)))
k = (E + O) / 2 >= 3
for s, q in (('0', J[0]), ('1', J[1]), ('0 to 2, the largest', np.max(J, 0))):
    for a, b in ((0, .02), (.02, .3), (.3, 1), (1, 2), (2, 4), (4, 7), (7, 21)):
        m = k & (q >= a) & (q < b)
        print('winner of size %-20s jump %4.2f to %5.2f: tiles %5d, E/O %.3f, tiles with E > 1.5 O %.2f %%' % (s, a, b, m.sum(), E[m].sum() / max(O[m].sum(), 1e-9), 100 * (E > 1.5 * O)[m].mean() if m.any() else 0))

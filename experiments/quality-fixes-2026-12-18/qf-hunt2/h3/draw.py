"""Twenty weave places of the chosen green scarab drawn by lot, for the hit rate of the whole list and not only of its top.   python draw.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402

import look                                                                                                                     # noqa: E402

mat.guard()
w = np.load('G:/strehl-work/qf-hunt2/h3/final-scarab.npz')['w2']
print('strength of all', np.percentile(w[:, 2], (10, 50, 90)).round(1), 'px each', np.percentile(w[:, 4], (10, 50, 90)))
q = w[np.random.default_rng(7).permutation(len(w))[:20]]
for a in q:
    print(int(a[0]), int(a[1]), round(a[2], 1), int(a[4]))
for i in (0, 10):
    cells = [look.cells('scarab', int(a[0]), int(a[1]), 64, 0.)[-1][1] for a in q[i:i + 10]]
    rows = [mat.row(cells[j:j + 5], ['%d %d,%d A%.1f' % (i + j + k + 1, b[0], b[1], b[2]) for k, b in enumerate(q[i + j:i + j + 5])], 4) for j in (0, 5)]
    import cv2
    cv2.imwrite('G:/strehl-work/qf-hunt2/h3/draw-%d.png' % i, np.vstack(rows)[..., ::-1])

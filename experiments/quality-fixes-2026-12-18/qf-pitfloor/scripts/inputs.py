"""The made stack's inputs, read off the dumps: noise line (variance = A light + B) and beta by level.    python -B inputs.py <dump tag>"""
import sys

import numpy as np

import fold

S = fold.opened(sys.argv[1])
X, Y = [], []
for j in range(0, S.n, max(S.n // 10, 1)):
    v = S.raw(j)
    X.append(v[1:3].mean(0)[::16, ::16].ravel())
    Y.append(v[12][::16, ::16].ravel())
X, Y = np.concatenate(X), np.concatenate(Y)
k = (X > 3) & (X < 3000)
w = 1 / np.maximum(Y[k], 1)
print(sys.argv[1], 'variance = %.3f light + %.2f' % tuple(np.linalg.lstsq(np.stack([X[k], np.ones(k.sum())], 1) * w[:, None], Y[k] * w, rcond=None)[0]), 'beta, p of plane 0:', S.fr[0])

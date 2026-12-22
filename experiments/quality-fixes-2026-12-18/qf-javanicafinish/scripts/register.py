"""Where a place of picture A lies in picture B: two stacks of one animal with different anchors and coverage.

    python register.py <A .avif or .npy> <B .avif or .npy> <out json>

Luminance in PQ code, blocks of 512 px on a grid of 384 px, phase correlation with a Hann window after a first look at a
quarter of the size. An affine map A to B is fitted (least squares, three rounds, blocks over 1 px off dropped). The residuals say
how far the two pictures bend against each other. Control: A against itself moved by (3, -2) px must give that move.
"""
import json
import sys

import cv2
import numpy as np

import pairsheet as Q
import pairs as P

N = 512


def lum(f):
    return P.pq_enc(np.asarray(Q.load(f)) @ P.LUM).astype(np.float32)


def shifts(a, b, guess):
    w = cv2.createHanningWindow((N, N), cv2.CV_32F)
    out = []
    for y in range(64, a.shape[0] - N - 64, 384):
        for x in range(64, a.shape[1] - N - 64, 384):
            g = guess @ np.array([x + N / 2, y + N / 2, 1])
            u, v = int(round(g[0] - N / 2)), int(round(g[1] - N / 2))
            if u < 0 or v < 0 or u + N > b.shape[1] or v + N > b.shape[0]:
                continue
            p = a[y:y + N, x:x + N]
            if p.std() < .01:
                continue
            (dx, dy), r = cv2.phaseCorrelate(p, b[v:v + N, u:u + N], w)
            out.append((x + N / 2, y + N / 2, u + N / 2 + dx, v + N / 2 + dy, r))
    return np.array(out)


def fit(s):
    k = np.ones(len(s), bool)
    for _ in range(3):
        X = np.c_[s[:, :2], np.ones(len(s))]
        m = np.linalg.lstsq(X[k], s[k, 2:4], rcond=None)[0].T
        e = np.hypot(*(s[:, 2:4] - X @ m.T).T)
        k = e < 1
    return m, e, k


if __name__ == '__main__':
    a, b = lum(sys.argv[1]), lum(sys.argv[2])
    I = np.array([[1, 0, 0], [0, 1, 0]], float)
    m, e, k = fit(shifts(a, np.roll(a, (-2, 3), (0, 1)), I))
    print('control, moved by (3, -2): at the middle (%.3f, %.3f), %d of %d blocks' % (*(m @ [a.shape[1] / 2, a.shape[0] / 2, 1] - [a.shape[1] / 2, a.shape[0] / 2]), k.sum(), len(k)))
    f = 8
    sa, sb = cv2.resize(a, None, fx=1 / f, fy=1 / f, interpolation=cv2.INTER_AREA), cv2.resize(b, None, fx=1 / f, fy=1 / f, interpolation=cv2.INTER_AREA)
    warp = np.eye(2, 3, dtype=np.float32)
    cc, warp = cv2.findTransformECC(sa, sb, warp, cv2.MOTION_AFFINE, (3, 300, 1e-7), None, 5)
    g = warp.astype(float)
    g[:, 2] = g[:, 2] * f + (f - 1) / 2 - g[:, :2] @ np.full(2, (f - 1) / 2)
    m, e, k = fit(shifts(a, b, g))
    m, e, k = fit(shifts(a, b, m))
    print('first look correlation %.4f; affine A to B' % cc, np.round(m, 6).tolist())
    print('blocks %d, kept %d; residual of the kept, median %.3f px, 90 %% %.3f, largest %.3f; dropped at' % (len(e), k.sum(), np.median(e[k]), np.percentile(e[k], 90), e[k].max()))
    json.dump(dict(affine=m.tolist(), residual_median=float(np.median(e[k]))), open(sys.argv[3], 'w'))

"""Straight stepped edges: light falls by more than FALL within one pixel, along a row or column, over 5 px or more. Under locked.py.

    python steps.py <out json>
The lens cannot draw that: a sharp edge here takes 2 px or more. Three masters, same rule. Controls: a planted square of 12 px
(must be found), a round glint of sigma 1.5 px and one lone bright pixel (must not).
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile

FALL = .7
LUM = np.array([.2627, .6780, .0593], np.float32)
A = {'export run': 'C:/strehl-scratch/impl/qf-javanicafinish/runs/p1/master.tiff',
     'no groups': 'C:/strehl-scratch/impl/qf-javanicafinish/runs/p1-nohl/master.tiff',
     'glint fix': 'C:/strehl-scratch/impl/qf-glintsquares/flakes/runs/g4-rank/master.tiff'}


def runs(v):
    """v: light. Returns a map of pixels on straight stepped edges."""
    v = np.maximum(v, 0)
    base = cv2.blur(np.minimum(v, 4 * cv2.blur(v, (65, 65))), (33, 33)) + 1e-7
    out = np.zeros(v.shape, np.uint8)
    for ax in (0, 1):
        w = v if ax == 0 else v.T
        b = base if ax == 0 else base.T
        hi, lo = np.maximum(w[1:], w[:-1]), np.minimum(w[1:], w[:-1])
        for sign in (1, -1):
            s = ((hi - lo > FALL * hi) & (hi > 3 * b[1:]) & ((w[1:] - w[:-1]) * sign > 0)).astype(np.uint8)
            s = cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((1, 5), np.uint8))
            s = np.vstack([s, np.zeros((1, s.shape[1]), np.uint8)])
            out |= s if ax == 0 else s.T
    return out


def pieces(m):
    n, lab, st, ce = cv2.connectedComponentsWithStats(cv2.dilate(m, np.ones((9, 9), np.uint8)))
    size = np.bincount(lab[m > 0], minlength=n)
    return sorted([[int(ce[i][0]), int(ce[i][1]), int(size[i])] for i in range(1, n)], key=lambda q: -q[2])


if __name__ == '__main__':
    t = np.full((300, 300), .01, np.float32)
    t[50:62, 50:62] = 1
    yy, xx = np.mgrid[:300, :300]
    t += np.exp(-((xx - 150) ** 2 + (yy - 150) ** 2) / 4.5).astype(np.float32)
    t[230, 230] = 1
    p = pieces(runs(t))
    print('plants', p)
    assert len(p) == 1 and abs(p[0][0] - 56) < 3 and abs(p[0][1] - 56) < 3
    R = {}
    for k, f in A.items():
        m = tifffile.memmap(f, mode='r')
        v = np.concatenate([np.asarray(m[i:i + 256, :, :3], np.float32) @ LUM for i in range(0, 6336, 256)])
        R[k] = pieces(runs(v))
        print(k, len(R[k]), 'pieces;', sum(q[2] for q in R[k]), 'px; largest', R[k][:12], flush=True)
    json.dump(R, open(sys.argv[1], 'w'))

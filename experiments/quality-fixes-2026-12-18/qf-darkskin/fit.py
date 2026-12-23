"""Lays the evidence of `strehl subject` (frame of the capture's middle plane) on the master's frame: a scale and a shift that bring its
fine-detail map onto the master's own fine detail. Checked by the residual at tiles and by a planted shift of 5 cells.

    python fit.py        writes prep/fit.json
"""
import json

import cv2
import numpy as np

import common as K


def detail(s):
    p = K.S / 'prep' / (s + '-hf.npy')
    if not p.exists():
        y = np.asarray(K.luminance(s))
        l = cv2.Laplacian(np.sqrt(np.maximum(y, 0) + 1e-3), cv2.CV_32F)
        np.save(p, K.cells(l * l))
    return np.log(np.load(p) + 1e-9)


def norm(a):
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.2)
    lo, hi = np.percentile(a, (2, 98))
    return np.clip((a - lo) / (hi - lo), 0, 1).astype(np.float32)


def solve(t, a):
    """ECC with an affine model reduced to scale and shift afterwards; returns k, tx, ty of common.to_master and the residual."""
    w = np.eye(2, 3, dtype=np.float32)
    h, n = t.shape
    best = max(((np.corrcoef(t[40:-40, 40:-40].ravel(), cv2.warpAffine(a, np.float32([[k, 0, (1 - k) * n / 2], [0, k, (1 - k) * h / 2]]), (n, h),
                flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)[40:-40, 40:-40].ravel())[0, 1], k)
                for k in np.arange(.94, 1.061, .004)))
    k = best[1]
    w[:] = [[k, 0, (1 - k) * n / 2], [0, k, (1 - k) * h / 2]]
    cc, w = cv2.findTransformECC(t, a, w, cv2.MOTION_AFFINE, (3, 300, 1e-7), None, 5)
    k = float((w[0, 0] + w[1, 1]) / 2)
    c = np.array([n / 2 - .5, h / 2 - .5, 1])
    tx, ty = float(w[0] @ c - c[0]), float(w[1] @ c - c[1])
    worst = max(abs(w[0] @ p - (k * (p[0] - c[0]) + c[0] + tx)) for p in ([0, 0, 1], [n, 0, 1], [0, h, 1], [n, h, 1]))
    return k, tx, ty, cc, worst


if __name__ == '__main__':
    out = {}
    for s in K.SUBJ:
        t, a = norm(detail(s)), norm(np.log(K.evidence(s)[0] + 1e-3))
        r = solve(t, a)
        p = solve(t, np.roll(a, 5, 1))
        out[s] = r[:3]
        print(s, 'scale %.5f shift %.2f %.2f cells, correlation %.3f, what a scale and shift leave out at the corners %.2f cells; planted 5 cells: %.2f'
              % (*r, p[1] - r[1]))
    (K.S / 'prep/fit.json').write_text(json.dumps(out))

"""Traits: fields that say what a place is like. Every size is in micrometres."""
import cv2
import numpy as np


def line(g, length, width, n=16):
    """How much a place lies on a bright line `length` px long and `width` px wide (stops over the sides). g is log2 light.
    For each of n directions: the mean along the line, less the brighter of the two flanks. A flake has a bright flank, a vein has none.
    -> (strength, direction in radians)"""
    L, w = int(length) | 1, max(1., float(width))
    r = int(np.ceil(np.hypot(L / 2, 3 * w))) + 1
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    best = np.full(g.shape, -np.inf, np.float32)
    arg = np.zeros(g.shape, np.float32)
    for i in range(n):
        a = np.pi * i / n
        u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
        end = np.clip((L / 2 - np.abs(u)) + .5, 0, 1)
        k = [end * np.clip(w / 2 - np.abs(v - o) + .5, 0, 1) for o in (0, 2 * w, -2 * w)]
        m = [cv2.filter2D(g, -1, q / q.sum(), borderType=cv2.BORDER_REFLECT) for q in k]
        s = m[0] - np.maximum(m[1], m[2])
        # both halves must be line: a bead or the end of a flake has one
        h = [cv2.filter2D(g, -1, q / q.sum(), borderType=cv2.BORDER_REFLECT) for q in (k[0] * (u > 0), k[0] * (u < 0))]
        s = np.minimum(s, np.minimum(h[0], h[1]) - np.maximum(m[1], m[2]) + .15)
        t = s > best
        best[t], arg[t] = s[t], a
    return best, arg


def body(y, r):
    """The light a place would have without the bright things on it: the median of blocks of r px, read smoothly."""
    h, w = y.shape[0] // r, y.shape[1] // r
    b = np.median(y[:h * r, :w * r].reshape(h, r, w, r).transpose(0, 2, 1, 3).reshape(h, w, r * r), 2)
    return cv2.resize(cv2.medianBlur(b.astype(np.float32), 3), (y.shape[1], y.shape[0]), interpolation=cv2.INTER_LINEAR)

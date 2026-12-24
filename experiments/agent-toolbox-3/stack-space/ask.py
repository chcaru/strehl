"""Ask the column: one pass over a stack leaves, for every cell of 4 half-size pixels, how much fine contrast each plane has and its light.

    python -B ask.py SUBJECT          -> <subject>/ask.npz-like files: contrast.npy (planes, 792, 1188), light.npy (the same x 3)

surfaces() then reads the column as a distribution over depth: the first surface, a second one where there is one, how sure each is.
"""
import sys

import cv2
import numpy as np
from scipy import ndimage as nd

import weave as W

ROOT = W.ROOT


def measure(subject):
    s = W.Stack(subject)
    d = ROOT / subject
    C, L = np.empty((s.n, 792, 1188), np.float16), np.empty((s.n, 792, 1188, 3), np.float16)      # 0.4 and 1.1 GB
    b = W.noise_gain(2)
    box = lambda a: cv2.resize(a, (1188, 792), interpolation=cv2.INTER_AREA)      # noqa: E731
    for z in range(s.n):
        v = s.plane(z)
        g = v[..., 1]
        p = W.lap(g, 2)
        m = box(v)
        noise = np.maximum(m[..., 1], 0) * W.GAIN / 8 + W.READ ** 2 / 8
        e = box(p[0] ** 2) + 2 * box(cv2.resize(p[1] ** 2, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_NEAREST))
        e = np.maximum(e - (b[0] + 2 * b[1]) * noise, 0)
        C[z] = np.sqrt(e / (m[..., 1] ** 2 + 60 * noise + 4))             # contrast, tempered where noise is all there is
        L[z] = np.minimum(m, 6e4)
        if z % 20 == 0:
            print(subject, z, flush=True)
    np.save(d / 'contrast.npy', C)
    np.save(d / 'light.npy', L)


def surfaces(subject, sigma=1.2, gap=8, rows=132):
    """The strips of _surfaces put together, so that the whole column never stands in memory."""
    m = np.load(ROOT / subject / 'contrast.npy', mmap_mode='r')
    out = []
    for y in range(0, m.shape[1], rows):
        a = max(0, y - 6)
        s = _surfaces(np.array(m[:, a:y + rows + 6], np.float32), sigma, gap)
        out.append([v[y - a:y - a + rows] for v in s])
    return tuple(np.concatenate(v) for v in zip(*out))


def _surfaces(C, sigma, gap):
    """first, contrast1, second, contrast2, floor: fields of 792 x 1188. `second` is NaN where the column has one surface only."""
    C *= C
    nd.gaussian_filter(C, (1.0, sigma, sigma), mode='nearest', output=C)
    n = len(C)
    Z = np.arange(n)[:, None, None]
    floor = np.median(C[::3], 0)

    def peak(A):
        k = A.argmax(0)
        i = np.clip(k, 1, n - 2)
        a, b, c = (np.take_along_axis(A, (i + j)[None], 0)[0] for j in (-1, 0, 1))
        f = np.clip(.5 * (a - c) / np.minimum(a - 2 * b + c, -1e-12), -1, 1)
        return np.where((k > 0) & (k < n - 1), i + f, k).astype(np.float32), np.take_along_axis(A, k[None], 0)[0]
    s1, c1 = peak(C)
    # a second surface is a local maximum of its own, not the shoulder of the first
    lm = (C >= nd.maximum_filter1d(C, 7, axis=0)) & (np.abs(Z - s1) > gap)
    s2, c2 = peak(np.where(lm, C, 0))
    return s1, np.sqrt(c1), s2, np.sqrt(c2), np.sqrt(floor)


def fill(s, w, scales=9):
    """A surface everywhere: the confident places keep their depth, the rest is a weighted mean of ever wider surroundings."""
    s, w = s.astype(np.float32), w.astype(np.float32)
    num, den = [s * w], [w]
    for _ in range(scales):
        num.append(cv2.pyrDown(num[-1])), den.append(cv2.pyrDown(den[-1]))
    v = num[-1] / np.maximum(den[-1], 1e-12)
    for a, b in zip(num[-2::-1], den[-2::-1]):
        up = cv2.pyrUp(v, dstsize=(b.shape[1], b.shape[0]))
        c = np.clip(b / .15, 0, 1)
        v = up + (a / np.maximum(b, 1e-12) - up) * c
    return v


if __name__ == '__main__':
    cv2.setNumThreads(4)
    measure(sys.argv[1])

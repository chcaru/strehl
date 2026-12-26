"""Part 1, step 1. For one subject: the own plane of each pixel and the pictures put together from it.
    python planes.py <subject> <out folder>
Writes own.npy (plane), sure.npy (evidence), ref.npy and next.npy (8 bit, from k* and k* + 1), least.npy (the
smallest light within a depth of field, blurred), low.npy (the smallest light of all planes, green, linear)."""
import mat  # first: it sets the thread limits
import pathlib
import sys
import cv2
import numpy as np

mat.guard()
s, out = sys.argv[1], sys.argv[2]
W = {'beetle': 4, 'scarab': 9, 'dragonfly': 7}[s]
h, w = mat.shape(s)
n = mat.count(s)
M = np.array(mat.MATRIX[s], 'f4').T
TAB = mat.show(np.linspace(0, 1, 8193))
show = lambda a: TAB[(np.clip(a, 0, 1) * 8192 + .5).astype('u2')]
win = mat._window(s)
if not pathlib.Path(out + '/own.npy').exists():
    best, own = np.zeros((h, w), 'f4'), np.zeros((h, w), 'i2')
    low, top = np.full((h, w), 9e9, 'f4'), np.zeros((h, w), 'f4')
    for k in range(n):
        p, v = win._both(k)
        g = np.ascontiguousarray(p[..., 1]).astype('f4')
        d = g - cv2.GaussianBlur(g, (0, 0), 2)
        q = np.maximum(v[..., 1] if v.ndim == 3 else v, 1).astype('f4')
        u = np.maximum(cv2.GaussianBlur(g, (0, 0), 4), 0) + 60
        r = cv2.GaussianBlur(((d * d - q) / (u * u)).astype('f4'), (0, 0), 5)     # contrast, noise taken off
        e = cv2.GaussianBlur(np.minimum(d * d / q, 1e4).astype('f4'), (0, 0), 5)
        m = (r > top) & (e > 3)
        top[m], best[m], own[m] = r[m], e[m], k
        np.minimum(low, cv2.GaussianBlur(g, (0, 0), 1), out=low)
    np.save(out + '/own.npy', own)
    np.save(out + '/sure.npy', best)
    np.save(out + '/low.npy', low)
    print(s, 'pass 1', np.percentile(best, [5, 50, 95]), flush=True)
    del best, low, top, p, v, g, d, e, q, u, r, m
own = np.load(out + '/own.npy')
ref, nxt = np.zeros((h, w, 3), 'u1'), np.zeros((h, w, 3), 'u1')
least = np.full((h, w), 999, 'f4')
for k in range(n):
    p = mat.plane(s, k)
    for t in range(0, h, 512):                              # strips, to hold little
        lo, hi = max(t - 24, 0), min(t + 536, h)
        a = show(np.ascontiguousarray(p[lo:hi]).astype('f4') / np.float32(mat.WHITE) @ M)
        b = cv2.GaussianBlur(a.astype('f4').mean(2), (49, 49), 6)
        r, q = np.s_[t:min(t + 512, h)], np.s_[t - lo:min(t + 512, h) - lo]
        a, b, o = a[q], b[q], own[r]
        m = o == k
        ref[r][m] = a[m]
        m = np.minimum(o + 1, n - 1) == k
        nxt[r][m] = a[m]
        m = (np.abs(o - k) <= W) & (b < least[r])
        least[r][m] = b[m]
    del p
np.save(out + '/ref.npy', ref)
np.save(out + '/next.npy', nxt)
np.save(out + '/least.npy', least)
print(s, 'done', flush=True)

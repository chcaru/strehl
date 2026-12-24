"""Two transparent wings, one behind the other: find both surfaces, unmix the light, put three pictures together.

    python -B wings.py            (dragonfly; the overlap is x 2100..4752, y 1200..1900 of the half-size frame)

Writes render/dragonfly-{near,far}.npy (the overlap, colours of the camera) and prints how well the two layers explain every plane.
"""
import json
import sys

import cv2
import numpy as np
from scipy import ndimage

import ask
import unmix
import weave as W

ROOT = W.ROOT
SUMS = ROOT / 'render' / 'dragonfly-sums.npz'
RECT = (2100, 1200, 2652, 700)


def two_surfaces(rect=RECT, split=None):
    """Peaks of contrast along depth in 32 px cells, sorted into two smooth sheets by alternating fit and assignment."""
    x, y, w, h = [v // 4 for v in rect]
    C = np.load(ROOT / 'dragonfly' / 'contrast.npy', mmap_mode='r')[:, y:y + h, x:x + w].astype(np.float32) ** 2
    n = len(C)
    c = np.stack([cv2.resize(q, (w // 8, h // 8), interpolation=cv2.INTER_AREA) for q in C])
    c = cv2.GaussianBlur(c.reshape(n, -1), (1, 5), 1.0).reshape(c.shape)
    pts = []
    for j in range(c.shape[1]):
        for i in range(c.shape[2]):
            v = c[:, j, i]
            k = [t for t in range(4, n - 4) if v[t] == v[t - 4:t + 5].max() and v[t] > 2.0 * np.median(v)]
            pts += [((i * 8 + 4) * 4, (j * 8 + 4) * 4, t, np.log(v[t] / np.median(v))) for t in k]
    P = np.array(pts, float)
    X, Y = (P[:, 0] - rect[2] / 2) / 1300, (P[:, 1] - rect[3] / 2) / 350
    f = lambda X, Y: np.stack([np.ones_like(X), X, Y, X * Y, X * X, Y * Y, X ** 3, X * X * Y, X * Y * Y, Y ** 3], -1)      # noqa: E731
    A = f(X, Y)
    return P, A, f


def fit_two(P, A, c0, c1, it=40, width=10.):
    c = [np.r_[c0, np.zeros(A.shape[1] - 1)], np.r_[c1, np.zeros(A.shape[1] - 1)]]
    for i in range(it):
        s = max(3.0, width * .9 ** i)
        d = np.stack([P[:, 2] - A @ q for q in c])
        w = np.exp(-.5 * (d / s) ** 2) * P[:, 3]
        w /= 1 + np.exp(-.5 * (d[::-1] / s) ** 2) * 3
        for k in (0, 1):
            R = A * w[k][:, None]
            c[k] = np.linalg.solve(R.T @ A + np.diag([1e-3] + [.3] * (A.shape[1] - 1)), R.T @ P[:, 2])
    return c, d


def refine(P, base, rect=RECT, width=70.):
    """The smooth sheets follow the wings' real folds: near each cell, the peaks that belong to the sheet pull it to themselves."""
    w, h = rect[2] // 4, rect[3] // 4
    out = [b.copy() for b in base]
    for _ in range(3):
        ix, iy = np.clip(P[:, 0] / 4, 0, w - 1).astype(int), np.clip(P[:, 1] / 4, 0, h - 1).astype(int)
        d = np.stack([P[:, 2] - b[iy, ix] for b in out])
        for k in (0, 1):
            ok = (np.abs(d[k]) < 9) & (np.abs(d[k]) <= np.abs(d[1 - k]))
            num, den = np.zeros((h, w)), np.zeros((h, w))
            np.add.at(num, (iy[ok], ix[ok]), d[k][ok] * P[ok, 3])
            np.add.at(den, (iy[ok], ix[ok]), P[ok, 3])
            g = lambda v: cv2.GaussianBlur(v, (0, 0), width / 4)      # noqa: E731
            den = g(den)
            out[k] = out[k] + g(num) / (den + .02 * den.max())
        width *= .75
    left = [float(np.median(np.abs(q[np.abs(q) < 9]))) for q in d]
    return out, left


def shares(sA, sB, rect=RECT):
    """How the coarse light is shared where the planes cannot tell: by how much fine contrast each surface shows there."""
    x, y, w, h = [v // 4 for v in rect]
    C = np.load(ROOT / 'dragonfly' / 'contrast.npy', mmap_mode='r')[:, y:y + h, x:x + w].astype(np.float32)
    fl = np.median(C, 0)
    zz = np.arange(len(C))[:, None, None]
    e = []
    for s in (sA, sB):
        w8 = np.exp(-.5 * ((zz - s) / 3) ** 2)
        e.append(cv2.GaussianBlur(np.maximum((C * w8).max(0) - 1.3 * fl, 0) ** 2, (0, 0), 8) + 1e-7)
    return e[0] / (e[0] + e[1])


def main():
    P, A, f = two_surfaces()
    x, y, w, h = RECT
    c, d = fit_two(P, A, 85., 110.)
    print('left over, planes:', [round(float(np.median(np.abs(q[np.abs(q) < 8]))), 2) for q in d], 'peaks', len(P))
    yy, xx = np.mgrid[2:h:4, 2:w:4].astype(float)
    B = f((xx - w / 2) / 1300, (yy - h / 2) / 350)
    (sA, sB), left = refine(P, [B @ c[0], B @ c[1]])
    print('after the refinement, planes:', left)
    print('surfaces', sA.min(), sA.max(), sB.min(), sB.max())
    q = shares(sA, sB)
    m = ROOT / 'render' / 'dragonfly-masks.npz'             # second round: the outlines say where only one wing is
    if m.exists():
        a, b = [np.rot90(np.load(m)[k], -1) for k in 'ab']
        a, b = [cv2.resize(np.ascontiguousarray(v), (w // 4, h // 4), interpolation=cv2.INTER_AREA) for v in (a, b)]
        q = (q * a + 1e-3) / (q * a + (1 - q) * b + 2e-3)
    big = lambda v: cv2.resize(v.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)      # noqa: E731
    L = np.load(ROOT / 'dragonfly' / 'light.npy', mmap_mode='r')[::4, y // 4:(y + h) // 4, x // 4:(x + w) // 4].astype(np.float32)
    G = np.stack([big(cv2.GaussianBlur(np.median(L[..., i], 0), (0, 0), 3)) for i in range(3)], -1)
    law = json.load(open(ROOT / 'dragonfly' / 'lens.json'))['slope_px_a_plane']
    u = unmix.Unmix((h, w), [big(sA), big(sB)], law)
    st = W.Stack('dragonfly', RECT)
    for z in range(st.n):
        u.add(z, np.maximum(st.plane(z), 0))
        if z % 30 == 0:
            print('plane', z, flush=True)
    np.savez(SUMS, R=u.R, A=u.A, count=u.count)              # all the planes left behind: 0.3 GB for 151 x 11 MB
    np.savez(ROOT / 'render' / 'dragonfly-AB.npz', sA=sA, sB=sB, share=q, G=G, law=law)


def solve(positive=80, low=.014, floor=1.5e-2):
    """The rule for the coarse light, which no plane can part. Haze: beside the overlap the near wing stands alone, so its own haze is
    carried in from there and the rest is the far wing's. What rises above the haze goes to the wing whose fine detail it lies on."""
    m, s = np.load(ROOT / 'render' / 'dragonfly-AB.npz'), np.load(SUMS)
    x, y, w, h = RECT
    big = lambda v: cv2.resize(v.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)      # noqa: E731
    u = unmix.Unmix((h, w), [big(m['sA']), big(m['sB'])], float(m['law']), low=low, floor=floor)
    u.R, u.A, u.count = s['R'], s['A'], int(s['count'])
    G = m['G']
    small = lambda v: cv2.resize(np.ascontiguousarray(v).astype(np.float32), (w // 8, h // 8), interpolation=cv2.INTER_AREA)      # noqa: E731
    g = small(G)
    lo = np.stack([cv2.GaussianBlur(ndimage.percentile_filter(g[..., i], 25, 31, mode='nearest'), (0, 0), 6) for i in range(3)], -1)
    alone = small(np.rot90(1 - np.load(ROOT / 'render' / 'dragonfly-masks.npz')['a'], -1))           # right of the far wing's rib
    blur = lambda v: cv2.GaussianBlur(v, (0, 0), 14)      # noqa: E731
    hB = np.minimum(np.stack([blur(lo[..., i] * alone) for i in range(3)], -1) / (blur(alone)[..., None] + 1e-6), .85 * lo)
    q = big(m['share'])[..., None]
    lo, hB = big(lo), big(hB)
    more = np.maximum(G - lo, 0)
    A, B = lo - hB + more * q, hB + more * (1 - q)
    return u.solve([A, B], positive=positive)


if __name__ == '__main__':
    cv2.setNumThreads(3)
    if not SUMS.exists():
        main()
    o = solve()
    np.save(ROOT / 'render' / 'dragonfly-A.npy', o[0])
    np.save(ROOT / 'render' / 'dragonfly-B.npy', o[1])

"""The three counts of measure.md: S straight steps, W weave, L long seams. Works on a picture in codes (float, h x w x 3)."""
import cv2
import numba as nb
import numpy as np


def codes(a, stops=0.):
    v = np.clip(np.asarray(a, 'f4') * 2**stops, 0, 1)
    return np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9)**(1 / 2.4) - .055).astype('f4') * 255


@nb.njit(cache=True)
def _runs(v, least, lmin, out):
    """Upright steps of one channel: rows of (gap x, first y, length, mean change)."""
    h, w = v.shape
    n = 0
    for x in range(5, w - 5):                               # the gap between x - 1 and x
        run = 0
        s = 0.
        sign = 0.
        for y in range(h + 1):
            ok = False
            if y < h:
                d0 = v[y, x] - v[y, x - 1]
                D = v[y, x + 1] - v[y, x - 2]
                if abs(D) >= least and d0 * D > 0 and abs(d0) >= .5 * abs(D):
                    a = abs(d0)
                    if a >= abs(v[y, x + 1] - v[y, x]) and a >= abs(v[y, x - 1] - v[y, x - 2]) and a >= abs(v[y, x + 2] - v[y, x + 1]) and a >= abs(v[y, x - 2] - v[y, x - 3]):
                        far = (v[y, x + 1] + v[y, x + 2] + v[y, x + 3] - v[y, x - 2] - v[y, x - 3] - v[y, x - 4]) / 3
                        ok = far * D >= .6 * D * D
            if ok and run and D * sign > 0:
                run += 1
                s += abs(D)
            else:
                if run >= lmin and n < len(out):
                    out[n, 0], out[n, 1], out[n, 2], out[n, 3] = x, y - run, run, s / run
                    n += 1
                run = 0
                if ok:
                    run, s, sign = 1, abs(D), D
    return n


def runs(p, least=5., lmin=8):
    """[direction 0 upright 1 level, channel, gap, start, length, change, cornered]"""
    out = []
    buf = np.zeros((400000, 4), 'f4')
    for c in range(3):
        for d in (0, 1):
            v = np.ascontiguousarray(p[..., c] if d == 0 else p[..., c].T)
            n = _runs(v, least, lmin, buf)
            out.append(np.c_[np.full(n, d), np.full(n, c), buf[:n], np.zeros(n)])
    r = np.concatenate(out)
    from scipy.spatial import cKDTree
    u, l = r[r[:, 0] == 0], r[r[:, 0] == 1]
    if len(u) and len(l):
        ends = lambda q: np.concatenate([np.c_[q[:, 2], q[:, 3]], np.c_[q[:, 2], q[:, 3] + q[:, 4]]])   # gap, along
        E, F = ends(u), ends(l)[:, ::-1]
        for a, A, B in ((0, E, F), (1, F, E)):
            m = np.isfinite(cKDTree(B).query(A, distance_upper_bound=2.01, p=np.inf)[0])
            m = m[:len(m) // 2] | m[len(m) // 2:]
            r[r[:, 0] == a, 6] = m
    return r


def score(r):
    return np.minimum(r[:, 4], 32) * np.minimum(r[:, 5], 60) * (1 + r[:, 6])


def merged(r, reach=12):
    """One place for the runs that lie together: x, y, score (the best run's), channel, direction, length, change, cornered."""
    s = score(r)
    o = np.argsort(-s)
    r, s = r[o], s[o]
    x = np.where(r[:, 0] == 0, r[:, 2], r[:, 3] + r[:, 4] / 2)
    y = np.where(r[:, 0] == 0, r[:, 3] + r[:, 4] / 2, r[:, 2])
    from scipy.spatial import cKDTree
    t = cKDTree(np.c_[x, y])
    dead = np.zeros(len(r), bool)
    keep = []
    for i in range(len(r)):
        if not dead[i]:
            dead[t.query_ball_point((x[i], y[i]), reach)] = True
            keep.append(i)
    k = np.array(keep, int)
    return np.c_[x[k], y[k], s[k], r[k, 1], r[k, 0], r[k, 4], r[k, 5], r[k, 6]]


def seams(p, seg=64):
    """z of each gap in each piece of 64 rows, the best way round of the three channels: [upright, level], each [piece, gap]."""
    out = []
    for d in (0, 1):
        z = None
        for c in range(3):
            v = p[..., c] if d == 0 else p[..., c].T
            e = np.zeros_like(v)
            g = np.diff(v, axis=1)
            e[:, 2:-1] = np.clip(g[:, 1:-1] - (g[:, :-2] + g[:, 2:]) / 2, -2, 2)
            n = len(v) // seg
            q = e[:n * seg].reshape(n, seg, -1)
            t = q.mean(1) / np.maximum(q.std(1), .05) * seg**.5
            z = t if z is None else np.where(np.abs(t) > np.abs(z), t, z)
        out.append(z)
    return out

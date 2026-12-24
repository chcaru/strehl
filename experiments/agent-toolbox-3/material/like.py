"""Like: "places like these, not like those". A few touches in, a soft mask out, and the reasons in words.

    F, names = traits_of(v)                      per pixel: what a place is like, in named, physical terms
    m, why = like(F, names, yes, no)             yes, no: lists of (x, y) or (x, y, r)
"""
import cv2
import numpy as np

from colour import dominant

NAMES = ['light', 'light round it', 'sparkle', 'grain fine', 'grain coarse', 'purity', 'purity round it', 'hue a', 'hue b']


def traits_of(v, px=1.0, floor=2e-4):
    """v: scene light. px: how many pixels make one unit of size (so that a trait means the same on a small picture)."""
    y = np.maximum(v @ np.array([.2126, .7152, .0722], np.float32), 0)
    g = np.log2(y + floor).astype(np.float32)
    B = lambda a, s: cv2.GaussianBlur(a, (0, 0), s * px)      # noqa: E731
    l1, l2, l3 = B(g, 2), B(g, 6), B(g, 18)
    o = np.maximum(v, 0)
    s = o.sum(-1, keepdims=True) + 3 * floor
    c = o / s - 1 / 3
    a, b = B((c[..., 0] - c[..., 1]).astype(np.float32), 2), B((c[..., 2] - c[..., 1]).astype(np.float32), 2)
    A, Bb = B(a, 8), B(b, 8)
    f = [l1, l3, np.log2(B(y, 6) + floor) - l2, np.sqrt(B((g - l1) ** 2, 4)), np.sqrt(B((l1 - l2) ** 2, 10)), np.hypot(a, b), np.hypot(A, Bb), a * 3, b * 3]
    return np.stack(f, -1).astype(np.float32), NAMES


def _take(F, pts, r):
    o = []
    for p in pts:
        x, y, q = (*p, r)[:3]
        c = F[max(0, y - q):y + q + 1, max(0, x - q):x + q + 1].reshape(-1, F.shape[-1])
        o.append(c[np.linspace(0, len(c) - 1, min(len(c), 60)).astype(int)])
    return o


def like(F, names, yes, no, r=4, dims=300, reg=.02, seed=0, sharp=4.0):
    P, N = _take(F, yes, r), _take(F, no, r)
    X = np.concatenate(P + N)
    t = np.concatenate([np.full(len(c), 1 / len(P) / len(c)) for c in P] + [np.full(len(c), 1 / len(N) / len(c)) for c in N])
    z = np.concatenate([np.ones(sum(map(len, P))), -np.ones(sum(map(len, N)))])
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Q = (X - mu) / sd
    d = np.sqrt(((Q[:, None] - Q[None]) ** 2).sum(-1))
    gen = np.random.default_rng(seed)
    W = gen.normal(size=(F.shape[-1], dims)).astype(np.float32) / max(np.median(d), 1e-3)
    ph = gen.uniform(0, 2 * np.pi, dims).astype(np.float32)
    phi = lambda q: np.hstack([np.cos(q @ W + ph) * np.sqrt(2 / dims), np.ones((len(q), 1), np.float32)])      # noqa: E731
    H = phi(Q.astype(np.float32))
    w = np.linalg.solve((H.T * t) @ H + reg * np.eye(dims + 1) * t.sum() / 10, (H.T * t) @ z).astype(np.float32)
    f = F.reshape(-1, F.shape[-1])
    o = np.empty(len(f), np.float32)
    for i in range(0, len(f), 200000):
        o[i:i + 200000] = phi(((f[i:i + 200000] - mu) / sd).astype(np.float32)) @ w
    m = 1 / (1 + np.exp(-sharp * o))
    a, b = np.concatenate(P), np.concatenate(N)
    gap = (np.median(a, 0) - np.median(b, 0)) / np.sqrt(a.var(0) / 2 + b.var(0) / 2 + 1e-9)
    why = [f'{names[i]} {"higher" if gap[i] > 0 else "lower"} ({abs(gap[i]):.1f})' for i in np.argsort(-np.abs(gap))[:4]]
    return m.reshape(F.shape[:2]), why


def edge(m, v, r=6, eps=.02):
    """The mask drawn onto the picture's own edges (He's guided filter on log light)."""
    g = np.log2(np.maximum(v @ np.array([.2126, .7152, .0722], np.float32), 0) + 2e-4).astype(np.float32) / 8
    B = lambda a: cv2.boxFilter(a, -1, (2 * r + 1, 2 * r + 1))      # noqa: E731
    mg, mm = B(g), B(m)
    a = (B(g * m) - mg * mm) / (B(g * g) - mg * mg + eps ** 2)
    return np.clip(B(a) * g + B(mm - a * mg), 0, 1)


def table(T, v, crisp=None, floor=2e-4):
    """One row of measures for every patch of the tree: what a thing is like. Sizes in px of the tree's picture."""
    c = T.crisp() if crisp is None else crisp
    y = T.y
    o = np.maximum(v, 0)
    s = o.sum(-1) + 3 * floor
    tot = np.maximum(T.total(s), 1e-9)
    r, g, b = (T.total(o[..., i] + floor) / tot for i in range(3))
    top, base = T.H[T.par], T.H
    cols = dict(size=np.log2(T.area + 1.), width=np.log2(T.width + .1), slender=np.log2(np.maximum(T.long / np.maximum(T.short, 1), 1)),
                ragged=T.peri ** 2 / (12.6 * np.maximum(T.area, 1)) ** 1 / 10, crisp=c, light=np.log2(T.stat(y) + floor), over=np.log2((T.stat(y) + floor) / (top + floor)),
                purity=np.sqrt((r - g) ** 2 + (b - g) ** 2) * 6, red=(r - g) * 6, blue=(b - g) * 6)
    return np.stack([np.asarray(q, np.float32) for q in cols.values()], -1), list(cols)


def like_things(R, names, rows, yes, no, reach=1.0):
    """R: table; rows: the picked things; yes, no: rows touched. -> score per picked thing (over 0: like yes): nearest touched thing wins, in units of
    the spread of all things, with the distance as doubt."""
    A = R[rows]
    sd = (np.percentile(A, 84, 0) - np.percentile(A, 16, 0)) / 2 + 1e-6
    d = lambda q: np.min(np.sqrt((((A[:, None] - R[q][None]) / sd) ** 2).mean(-1)), 1)      # noqa: E731
    p, n = d(np.asarray(yes)), d(np.asarray(no))
    return (n - p) / (n + p + 1e-6), np.minimum(p, n)

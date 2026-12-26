"""The healing of clean.py as functions, for a second pass over its result (mend.py)."""
import cv2, numpy as np
from where import D
DN = 14848.
H, W = 9504, 6336


def g(x, s): return cv2.GaussianBlur(x, (0, 0), s)
def norm(v): return np.maximum(.5 * (v @ np.array([.2126, .7152, .0722], np.float32)) + .5 * v.max(-1), 0)


import json, os; PIN = json.load(open('G:/strehl-work/qf-curefinals/sources.json')) if os.environ['CURE'] == 'new' else []
def heal(m, hole, all_, at=None):
    """hole: (x0, y0, mask) with 30 px of margin round it"""
    x0, y0, h = hole; H, W = h.shape
    ring = (cv2.dilate(h, np.ones((25, 25), np.uint8)) > 0) & (h == 0) & (all_[y0:y0 + H, x0:x0 + W] == 0)
    v = m[y0:y0 + H, x0:x0 + W]; l = np.log2(norm(v) + 3); best = None
    pin = [q for q in PIN if tuple(q[:2]) == at]                                    # the neighbour that the hand saw and kept in the chosen picture; on another merge the search may hit another, not looked at
    for r in (range(max(40, int(min(H, W) * .55)), 330, 14) if not pin else ()):
        for a in np.linspace(0, 2 * np.pi, max(8, int(r / 7)), endpoint=False):
            x, y = x0 + int(r * np.cos(a)), y0 + int(r * np.sin(a))
            if x < 0 or y < 0 or x + W > m.shape[1] or y + H > m.shape[0] or all_[y:y + H, x:x + W][h > 0].any(): continue
            u = m[y:y + H, x:x + W]; q = np.log2(norm(u) + 3); d = q - l
            c = np.abs(d[ring]).mean() + abs(np.median(q[h > 0]) - np.median(l[ring])) + .15 * q[h > 0].std()
            if best is None or c < best[0]: best = (c, x, y)
    if pin: best = (-1., x0 + pin[0][2], y0 + pin[0][3])
    c, x, y = best
    u = m[y:y + H, x:x + W].copy(); q = np.log2(norm(u) + 3)
    w = ring.astype(np.float32); e = g((np.clip(l - q, -1.5, 1.5)) * w, 14) / np.maximum(g(w, 14), 1e-3)
    e = np.clip(e, -1, 1)
    a = np.clip(g((cv2.dilate(h, np.ones((3, 3), np.uint8)) > 0).astype(np.float32), 1.5), 0, 1)[..., None]
    m[y0:y0 + H, x0:x0 + W] = v * (1 - a) + u * np.exp2(e)[..., None] * a
    return x - x0, y - y0, c


def shape(kind, a):
    if kind == 's': p = np.array(a[0]); pad = a[1] + 34; x0, y0 = p.min(0) - pad; x1, y1 = p.max(0) + pad
    else: x, y, rx, ry = a; x0, y0, x1, y1 = x - rx - 34, y - ry - 34, x + rx + 34, y + ry + 34
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    h = np.zeros((y1 - y0, x1 - x0), np.uint8)
    if kind == 's': cv2.polylines(h, [np.array(a[0], np.int32) - [x0, y0]], False, 1, a[1])
    else: cv2.ellipse(h, (x - x0, y - y0), (rx, ry), 0, 0, 360, 1, -1)
    return x0, y0, h


def run(S, C, G, GP, out, _):
    M = np.load(D + 'clean.npy', mmap_mode='r'); np.save(out, M); m = np.load(out, mmap_mode='r+'); fill = (cv2.imread(D + 'fill.png', 0) > 0).astype(np.uint8)
    holes = [shape('s', s) for s in S] + [shape('c', c) for c in C]; mine = np.zeros_like(fill)
    for x, y, h in holes: mine[y:y + h.shape[0], x:x + h.shape[1]] |= h
    for x, y, h in holes:
        b = 340; X0, Y0 = max(x - b, 0), max(y - b, 0); t = np.asarray(m[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b]) * DN
        print((x, y), heal(t, (x - X0, y - Y0, h), mine[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b], (int(x), int(y)))); m[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b] = t / DN
    cut = np.zeros_like(fill)
    for q in GP: cv2.fillPoly(cut, [np.array(q, np.int32)], 1)
    for s in G: x, y, h = shape('s', s); cut[y:y + h.shape[0], x:x + h.shape[1]] |= h
    old = np.load(D + 'cut.npy'); return m, np.maximum(old, (np.clip(g(cut.astype(np.float32), 1.5) * 1.6, 0, 1) * 255).astype(np.uint8)), fill | mine | cut

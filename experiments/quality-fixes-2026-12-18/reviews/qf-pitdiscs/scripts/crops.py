"""Sheets: for each place, the plane asked for (or the sharp one by two picks), today, cure 2, cure 3 ... native above, 4 by 4 below, one white a row."""
import numpy as np, cv2, replay as r
from bench.detail import picture
TINT = np.array([2, 1, 1.6]); _w = None
def win():
    global _w; _w = _w or r.window(); return _w
def sheet(places, file, arms=('my-rule', 'v-c2', 'v-c3'), h=48, big=4, white=None):
    """places: [(x, y, [plane, ...])]"""
    w = win(); x0, y0 = w.where(0, 0); A = [np.load(r.G / f'out/{n}.npy', mmap_mode='r') for n in arms]; rows = []; g = lambda a, b: np.full((a, b, 3), 90, np.uint8)
    for x, y, ks in places:
        s = np.s_[y - y0 - h:y - y0 + h, x - x0 - h:x - x0 + h]; p = [np.asarray(w.planes[k][s]) * TINT for k in ks] + [np.asarray(a[s]) * TINT for a in A]; top = white or float(np.clip(5 * np.median(p[len(ks)][..., 1]), 150, 6000)); i = [picture(v, 0, top) for v in p]
        nat = np.concatenate([np.concatenate([v, g(2 * h, 8)], 1) for v in i], 1); b = np.concatenate([np.concatenate([v.repeat(big, 0).repeat(big, 1), g(2 * h * big, 8)], 1) for v in i], 1); q = g(2 * h, b.shape[1]); q[:, :nat.shape[1]] = nat; rows += [q, g(6, b.shape[1]), b, g(14, b.shape[1])]
    m = max(q.shape[1] for q in rows); out = np.concatenate([np.concatenate([q, g(q.shape[0], m - q.shape[1])], 1) for q in rows], 0); cv2.imwrite(str(file), out[..., ::-1]); print(file, out.shape)

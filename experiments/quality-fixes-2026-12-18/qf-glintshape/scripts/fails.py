"""The inputs that must fail lines A, B and E, made on the scarab. A: the plane 6 on, at each of the thirteen. B: the mean of all planes. E: cells of 8 px, each cut from the plane with most held evidence there."""
import json, numpy as np, lineab, edges, green
from common import OUT, REF, window
W = 'scarab'; w = window(W); X, Y = w.where(0, 0); T = json.load(open(OUT / 'ref/thirteen.json')); area = lineab.area
r = []
for o in T: i, j = o['y'] - Y, o['x'] - X; a, b = (np.asarray(w.planes[o['plane'] + q]) for q in (0, 6)); r.append(area(b, i, j) / area(a, i, j))
print('A, plane + 6: areas over the sharp plane', np.round(r, 2), 'over 1.5 at %d of 13' % sum(x > 1.5 for x in r), flush=True)
e = np.load(OUT / W / 'held2.npy', mmap_mode='r'); D = np.rot90(np.argmax(np.stack([np.asarray(x) for x in e]), 0), w.turn).repeat(8, 0).repeat(8, 1)[:w.shape[0], :w.shape[1]]; m = np.zeros(w.shape, np.float64); C = np.zeros(w.shape, np.float32); n = len(w.frames)
for q in range(n): p = np.asarray(w.planes[q][..., 1]); m += p / n; k = D == q; C[k] = p[k]
G = json.load(open(OUT / f'ref/{W}-glints.json')); t, u = (lineab.tops(np.dstack([v] * 3), G) for v in (np.load(REF / f'{W}-today.npy', mmap_mode='r')[..., 1], m.astype(np.float32))); print('B, the mean of all planes: tops over today least %.2f, under .9 at %d of %d' % ((u / t).min(), (u / t < .9).sum(), len(G)))
g = edges.load(W); print('E, cells of 8 px: %d straight edges' % edges.count(C, edges.own(W), g)[0])

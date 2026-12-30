"""After the first lot was drawn: how smooth is the kept depth map, and does the bench's own `sharpest` agree with it at the falling pieces? No weight, no fold."""
import sys, json
import fall as A
import numpy as np, cv2
import lot as L
total, low, high, pair, depth, (X, Y), out = (lambda v: (*v[:5], *v[6:]))(L.arrays("beetle"))
print('map', depth.shape, depth.dtype, 'least and most', depth.min(), depth.max(), 'different values', len(np.unique(depth)))
d = np.abs(np.diff(depth, axis=1))
print('neighbours along a row that differ', round(float((d > 0).mean()), 4), 'by over 1', round(float((d > 1).mean()), 5), 'by over 3', round(float((d > 3).mean()), 6), 'the most', int(d.max()))
z = np.load(A.MINE / 'p1/sharp.npz')
own, told, times = (z[k].repeat(2, 0).repeat(2, 1) for k in ('plane', 'told', 'times'))
own = own.astype(int)
gap = np.abs(own - depth)
print('the bench sharpest against the map: within 3 planes', round(float((gap <= 3)[told].mean()), 3), 'within 8', round(float((gap <= 8)[told].mean()), 3), 'told', round(float(told.mean()), 3))
places = json.loads((L.HERE / 'told/4-lot-beetle.json').read_text())
i, j = np.mgrid[:depth.shape[0], :depth.shape[1]]
for p in places['places'] + places['quiet']:
    c = np.hypot(i - (p['y'] - Y), j - (p['x'] - X)) <= 8
    print(p['role'], p['x'], p['y'], 'map', p['first'], 'bench sharpest, 10 50 90', np.percentile(own[c], (10, 50, 90)).astype(int).tolist(), 'told', round(float(told[c].mean()), 2), 'over the grain', round(float(np.median(times[c])), 1))
under = low - total
lit = pair[..., 1] > 30
count, which, stat, _ = cv2.connectedComponentsWithStats(np.uint8((under > np.maximum(10, .25 * low)).any(2) & lit), connectivity=8)
one = {'map': [], 'bench': []}
n = []
for q in range(1, count):
    x, y, w, h, a = stat[q]
    if a < 20: continue
    s = np.s_[y:y + h, x:x + w]; m = which[s] == q
    n.append(a)
    for k, v in (('map', depth), ('bench', own)):
        u = v[s][m]; one[k].append((np.abs(u - np.median(u)) <= 3).mean())
n = np.array(n)
for k, v in one.items():
    v = np.array(v); print(k, 'pieces with one depth by it', int((v >= .9).sum()), 'of', len(v), '; of the px', round(float(n[v >= .9].sum() / n.sum()), 3), '; the largest ten', np.round(v[np.argsort(-n)[:10]], 2).tolist())

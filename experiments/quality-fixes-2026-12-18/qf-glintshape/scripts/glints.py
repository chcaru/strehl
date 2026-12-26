"""The glints of a kept window, found in its planes alone: python glints.py <window>  -> ref/<window>-glints.json, before any merge is looked at.
A glint: a top, in x, y and plane, of green under a mean of 3 x 3 px; over 6000 DN there; the highest within 8 px over all planes; 4 planes or more from
both ends; and it is small in its own plane: 12 to 300 px of the 32 x 32 round it are over a third of the 99th percentile there (width.py's measure)."""
import sys, json, numpy as np, cv2, bench
from common import window, EDGE, OUT
W = sys.argv[1]; w = window(W); n = len(w.frames); H, V = w.shape; top = np.zeros((H, V), np.float32); at = np.zeros((H, V), np.int16)
for q in range(n):
    m = cv2.blur(np.ascontiguousarray(w.planes[q][..., 1]), (3, 3)); k = m > top; top[k] = m[k]; at[k] = q
peak = (top == cv2.dilate(top, np.ones((17, 17)))) & (top > 6000) & (at >= 4) & (at < n - 4); e = EDGE[W]; peak[:e] = peak[-e:] = False; peak[:, :e] = peak[:, -e:] = False
P = [(int(i), int(j), int(at[i, j]), float(top[i, j])) for i, j in np.argwhere(peak)]; area = {}
for q in sorted({p[2] for p in P}):
    g = np.asarray(w.planes[q][..., 1])
    for p in P:
        if p[2] == q: c = g[p[0] - 16:p[0] + 16, p[1] - 16:p[1] + 16]; area[p[:2]] = int((c > np.percentile(c, 99) / 3).sum())
G = [dict(i=i, j=j, x=w.where(0, 0)[0] + j, y=w.where(0, 0)[1] + i, plane=q, top=t, area=area[i, j]) for i, j, q, t in P if 12 <= area[i, j] <= 300]
json.dump(G, open(OUT / f'ref/{W}-glints.json', 'w')); print(W, len(P), 'tops,', len(G), 'glints; area quantiles', np.quantile([g['area'] for g in G], (.1, .5, .9)), 'tops', np.quantile([g['top'] for g in G], (.1, .5, .9)).round())
if W == 'scarab':
    for x, y in ((3960, 4561), (4137, 4517), (3889, 5698)): print((x, y), sorted([(round(float(np.hypot(g['x'] - x, g['y'] - y)), 1), g['x'], g['y'], g['plane'], round(g['top']), g['area']) for g in G])[:3])

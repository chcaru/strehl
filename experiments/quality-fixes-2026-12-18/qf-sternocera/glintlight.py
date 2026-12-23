"""How bright are the glints of the finished picture against single planes, with the glint layer and without?

    python glintlight.py OUT.json DEFAULT.tiff OFF.tiff P=ONE.tiff [P=ONE.tiff ...]      the planes in order (oneplane.py), step 2; masters as shot

Glints: local maxima of green (9 px) in the plane-by-plane stack of single planes, over 0.15 and 8 times the median of 64 px round them, whose greatest
3 x 3 mean falls in an inner plane (its neighbours lower). Two readings, finished over that plane: the 3 x 3 mean at the peak (within 3 px), and the
light in 15 x 15 px. The surround (the ring 15 to 25 px) is taken off both. A single first frame is not restored, so a finished peak over 1 is expected even without
dimming; the light in 15 px does not depend on that. Control: the single plane against itself is 1."""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

out, d, o, *ps = sys.argv[1:]
ones = [(int(a.split('=')[0]), np.array(tifffile.memmap(a.split('=')[1])[..., 1])) for a in ps]
S = [nd.uniform_filter(v, 3) for _, v in ones]
fin = [np.array(np.rot90(tifffile.memmap(f)[..., 1])) for f in (d, o)]
F = [nd.maximum_filter(nd.uniform_filter(v, 3), 7) for v in fin]
top = np.max(S, 0)
arg = np.argmax(S, 0)
med = nd.zoom(nd.median_filter(top[::8, ::8], 9), 8, order=0)[:top.shape[0], :top.shape[1]]
pk = (top == nd.maximum_filter(top, 9)) & (top > .15) & (top > 8 * med)
pk[:40] = pk[-40:] = pk[:, :40] = pk[:, -40:] = False
y, x = np.nonzero(pk)
rows = []
for a, b in zip(y, x):
    i = arg[a, b]
    if not 0 < i < len(ones) - 1:
        continue
    r = []
    ring = np.ones((51, 51), bool)
    ring[10:41, 10:41] = False
    for v, m in [(ones[i][1], nd.maximum_filter(S[i][a - 6:a + 7, b - 6:b + 7], 7)[6, 6])] + [(fin[k], F[k][a, b]) for k in (0, 1)]:
        w = v[a - 25:a + 26, b - 25:b + 26]
        if w.shape != (51, 51):
            break
        s = np.median(w[ring])
        r += [m - s, (w[18:33, 18:33] - s).sum()]
    if len(r) == 6 and r[0] > 0 and r[1] > 0:
        rows.append([int(b), int(a), ones[i][0], *map(float, r)])
R = np.array(rows)
q = R[:, [5, 6, 7, 8]] / R[:, [3, 4, 3, 4]]
res = {'glints': len(R)}
for n, k in (('all', np.ones(len(R), bool)), ('over 1.07 (clipped in the base frame)', R[:, 3] > 1.07), ('under 1.07', R[:, 3] <= 1.07)):
    if k.sum():
        res[n] = {'number': int(k.sum()), 'peak, default and layer off, median': np.median(q[k][:, [0, 2]], 0).round(3).tolist(), 'light in 15 px, default and layer off, median': np.median(q[k][:, [1, 3]], 0).round(3).tolist(),
                  'peak under 0.7 of the plane, share': (q[k][:, [0, 2]] < .7).mean(0).round(3).tolist(), 'light over 1.3, share': (q[k][:, [1, 3]] > 1.3).mean(0).round(3).tolist()}
print(json.dumps(res, indent=1))
json.dump({'summary': res, 'rows': rows}, open(out, 'w'))

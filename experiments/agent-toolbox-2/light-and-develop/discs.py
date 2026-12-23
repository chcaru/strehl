"""How fast a glint's disc grows with focus: the one number that turns the depth map's planes into a length.

    python discs.py SINGLES-DIR DEPTH.npy OUT.json

SINGLES-DIR holds single placed planes (lane qf-sternocera, oneplane.py), upright. A glint far from its focus is an even disc. Its area over half of its own
level gives its radius. Discs that are not round (touching ones) are dropped. r = c |plane - p0| is fitted per glint: p0 must agree with the depth map, which is not
used in the fit. Then all glints are fitted together with p0 taken from the map, which gives c its best value."""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

d, depth, out = sys.argv[1:]
P = np.array([98, 102, 104, 106, 108, 110, 112])
Z = np.rot90(np.load(depth)[0])
I = [nd.uniform_filter(np.asarray(tifffile.imread('%s/p%d.tiff' % (d, p)))[..., 1].astype(np.float32), 3) for p in P]
seen = {}
for k, i in enumerate(I):
    bg = nd.zoom(nd.median_filter(i[::16, ::16], 15), 16, order=1)
    for t in np.geomspace(.004, 1.0, 13):
        lab, n = nd.label(i[:bg.shape[0], :bg.shape[1]] > bg + t)
        ob = nd.find_objects(lab)
        for j, s in enumerate(ob):
            h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
            if not (16 < h < 160 and 16 < w < 160 and .88 < h / w < 1.14):
                continue
            m = nd.binary_fill_holes(lab[s] == j + 1)
            a = m.sum()
            if abs(a / (h * w) - np.pi / 4) > .035:
                continue
            c = i[s][m] - bg[s][m]
            lev = np.median(c)
            if not .4 < t / lev < .6:
                continue
            cy, cx = (s[0].start + s[0].stop) / 2, (s[1].start + s[1].stop) / 2
            key = next((q for q in seen if np.hypot(q[0] - cy, q[1] - cx) < 14), (cy, cx))
            seen.setdefault(key, {}).setdefault(k, []).append(np.sqrt(a / np.pi))
rows = []
for (y, x), r in seen.items():
    if len(r) < 4:
        continue
    k = np.array(sorted(r))
    v = np.array([np.median(r[q]) for q in k])
    a, b = np.polyfit(P[k], v, 1)
    z = np.median(Z[int(y) // 16 - 1:int(y) // 16 + 2, int(x) // 16 - 1:int(x) // 16 + 2])
    rows.append([float(x), float(y), float(z), float(a), float(-b / a), float(np.std(np.polyval([a, b], P[k]) - v)), float(v[0]), float(v[-1]), len(k), float(np.median(v / (P[k] - z)))])
    print('at %5.0f %5.0f map plane %5.1f  c %.3f px a plane  p0 %5.1f  residual %.2f  r %.1f..%.1f  planes %d  r/(p-map) %.3f' % tuple(rows[-1]))
q = np.array(rows)
g = q[(q[:, 5] < .7) & (q[:, 3] > .3)]
res = dict(glints=len(rows), used=len(g), c_free=float(np.median(g[:, 3])), c_map=float(np.median(g[:, 9])), iqr_map=np.percentile(g[:, 9], [25, 75]).tolist(), p0_minus_map=float(np.median(g[:, 4] - g[:, 2])), p0_iqr=np.percentile(g[:, 4] - g[:, 2], [25, 75]).tolist())
print(res)
json.dump(dict(res, rows=rows), open(out, 'w'), indent=1)

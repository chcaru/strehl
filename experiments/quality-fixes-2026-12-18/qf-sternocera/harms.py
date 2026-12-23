"""Item 5, the haze rule's known harms, looked for on pass A.

    python harms.py OUT.json BASE.tiff ARM.tiff DEPTH.tif BODY.npy P=ONE.tiff ...      planes from oneplane.py, upright, step 2 from 102 on (98 may be there)

1 False light: blocks of 32 px whose sharpest plane lies within the span of the single planes, where a finished picture is over 1.5 times the GREATEST light any of
  those planes shows there (and by 0.001). Light that no plane holds is not the subject's. The lost side: under the least of them divided by 1.5.
  Also where the depth map is torn, by the skin round it.
2 Discs: round the three brightest separate glints the mean light of the ring 20 to 45 px, finished over the glint's own plane.
3 Ground: green over the ground's median, in rings outside the outline, 32 to 100 and 100 to 300 px, median and 99th percentile, no key, both pictures.
4 Colour: blocks of 32 px where red over green, or red and green over blue, is over 1.5 times the sharp plane's while the light is over 0.001."""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

out, b, a, depth, body, *ps = sys.argv[1:]
F = [np.array(np.rot90(tifffile.memmap(f))) for f in (b, a)]
P = {int(q.split('=')[0]): np.array(tifffile.memmap(q.split('=')[1])) for q in ps}
f = np.rot90(tifffile.imread(depth)[0])
s = 32
H, V = 297, 198
cell = lambda v: v[:H * s, :V * s].reshape(H, s, V, s, -1).mean((1, 3))      # noqa: E731
fo = f[:H * 2, :V * 2].reshape(H, 2, V, 2)
lo, hi = fo.min((1, 3)), fo.max((1, 3))
B = np.rot90(np.load(body))
ins = B[:H * 4, :V * 4].reshape(H, 4, V, 4).mean((1, 3)) == 1
C = [cell(v) for v in F]
Q = {o: cell(v) for o, v in P.items()}
up = np.max([v[..., 1] for v in Q.values()], 0)
dn = np.min([v[..., 1] for v in Q.values()], 0)
k = ins & (lo >= 96) & (hi <= 113)
res = {'blocks judged': int(k.sum())}
for n, c in zip(('default', 'switch on'), C):
    g = c[..., 1]
    res['too bright, ' + n] = int((k & (g > 1.5 * up) & (g - up > .001)).sum())
    res['too dark, ' + n] = int((k & (g < dn / 1.5) & (dn - g > .001)).sum())
new = k & (C[1][..., 1] > 1.5 * up) & (C[1][..., 1] - up > .001)
old = k & (C[0][..., 1] > 1.5 * up) & (C[0][..., 1] - up > .001)
res['too bright in both'] = int((new & old).sum())
# the same where the depth map itself is torn (no texture to judge by) but the skin round it lies within the planes' span
around = nd.median_filter((lo + hi) / 2, 21)
torn = ins & ~((lo >= 96) & (hi <= 113)) & (around >= 98) & (around <= 115)
res['torn blocks judged'] = int(torn.sum())
for n, c in zip(('default', 'switch on'), C):
    z = torn & (c[..., 1] > 1.5 * up) & (c[..., 1] - up > .001)
    l, m = nd.label(z)
    big = nd.sum(z, l, range(1, m + 1)) if m else [0]
    res['too bright where depth is torn, blocks, pieces of 4 or more, ' + n] = [int(z.sum()), int((np.array(big) >= 4).sum())]
    q = np.where(z, c[..., 1] - up, 0)
    res['worst there: upright x, y, picture, greatest plane, ' + n] = [[int(x * s + 16), int(y * s + 16), round(float(c[y, x, 1]), 4), round(float(up[y, x]), 4)] for y, x in (np.unravel_index(i, q.shape) for i in np.argsort(-q.ravel())[:3])]
w = np.where(new, C[1][..., 1] - up, 0)
res['largest false light of the switch: upright x, y, default, on, greatest plane'] = [[int(x * s + 16), int(y * s + 16), *(round(float(v), 4) for v in (C[0][y, x, 1], C[1][y, x, 1], up[y, x]))]
                                                                                        for y, x in (np.unravel_index(i, w.shape) for i in np.argsort(-w.ravel())[:5])]
top = np.max([nd.uniform_filter(v[..., 1], 5) for v in P.values()], 0)
t = top.copy()
discs = []
yy, xx = np.mgrid[-45:46, -45:46]
ring = (np.hypot(yy, xx) >= 20) & (np.hypot(yy, xx) <= 45)
while len(discs) < 3:
    y, x = np.unravel_index(t.argmax(), t.shape)
    t[max(0, y - 150):y + 150, max(0, x - 150):x + 150] = 0
    o = max(P, key=lambda q: P[q][y - 2:y + 3, x - 2:x + 3, 1].mean())
    v = [q[y - 45:y + 46, x - 45:x + 46, 1][ring].mean() for q in (P[o], *F)]
    # a separate glint: the ring holds under a tenth of the peak
    if v[0] < .1 * top[y, x] and o not in (min(P), max(P)):
        discs.append({'upright': [int(x), int(y)], 'plane': o, 'peak': round(float(top[y, x]), 2), 'ring over the plane, default and on': [round(float(v[1] / v[0]), 3), round(float(v[2] / v[0]), 3)]})
res['discs'] = discs
d = nd.distance_transform_edt(~np.kron(B, np.ones((2, 2), bool)))      # 4 px cells
for n, (r0, r1) in {'32 to 100 px': (8, 25), '100 to 300 px': (25, 75)}.items():
    z = (d > r0) & (d <= r1)
    for m, v in zip(('default', 'switch on'), F):
        q = v[:z.shape[0] * 4, :z.shape[1] * 4, 1].reshape(z.shape[0], 4, z.shape[1], 4).mean((1, 3))[z]
        res['ground %s, %s: median, 99 %%, in 1e-5' % (n, m)] = (np.percentile(q, [50, 99]) * 1e5).round(1).tolist()
near = min(P, key=lambda q: abs(q - 106))
order = sorted(P)
sharp = np.array(order)[np.abs(np.array(order)[None, None] - ((lo + hi) / 2)[..., None]).argmin(-1)]
T = np.stack([Q[o] for o in order])[np.searchsorted(order, sharp), np.arange(H)[:, None], np.arange(V)[None]]
rg = lambda c: c[..., 0] / np.maximum(c[..., 1], 1e-5)      # noqa: E731
yb = lambda c: np.minimum(c[..., 0], c[..., 1]) / np.maximum(c[..., 2], 1e-5)      # noqa: E731
for n, c in zip(('default', 'switch on'), C):
    l = c.max(-1) > .001
    r1, y1 = k & l & (rg(c) > 1.5 * rg(T)), k & l & (yb(c) > 1.5 * yb(T))
    res['redder, yellower than the plane, ' + n] = [int(r1.sum()), int(y1.sum())]
    if n == 'switch on' and y1.any():
        q = np.where(y1, c[..., :2].min(-1), 0)
        res['yellowest: upright x, y'] = [[int(x * s + 16), int(y * s + 16)] for y, x in (np.unravel_index(i, q.shape) for i in np.argsort(-q.ravel())[:4])]
print(json.dumps(res, indent=1))
json.dump(res, open(out, 'w'), indent=1)

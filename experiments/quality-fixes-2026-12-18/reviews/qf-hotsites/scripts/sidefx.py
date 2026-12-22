"""Question 4: what changed away from every path in pass 2, and which arm do the other passes side with?

    python -B sidefx.py <pict json> <off run> <on run> <witness run> <witness run>      runs of lane.py; the witnesses with the switch on

Every patch of pict.py off all paths with 20 px or more. The witness master is carried to pass 2's frame by the joined stack's map
and registered on the spot (96 px, whole px, on both arms' mean). Over the patch: which arm's light is nearer the witness's.
Also the distance to the nearest path of a site of 20 DN or more, against the same distance for places drawn at random on the animal."""
import json
import os
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

import rv

js, ro, rn = sys.argv[1:4]
wit = sys.argv[4:6]
R = rv.S / 'runs'
load = lambda n: 1000 * tifffile.imread(R / n / 'master.tiff')[..., :3].max(-1).astype(np.float32)              # noqa: E731
cov = lambda n: float(re.findall(r'field of view scaled to ([0-9.]+)', open(R / n / 'render.log', encoding='utf-8', errors='replace').read())[-1])   # noqa: E731
A, B = load(ro), load(rn)
W = {n: load(n) for n in wit}
U = rv.placements(rv.S / 'maps' / 'u.warpmap.txt')
ug = rv.groups(rv.UNION)
caps = {'p1': rv.P1, 'p2': rv.P2, 'p3': rv.P3}
ino = {os.stat(f / (g[0] + '.straw')).st_ino: (n, k) for n, f in caps.items() for k, g in enumerate(rv.groups(f))}
u_of = {ino[os.stat(rv.UNION / (g[0] + '.straw')).st_ino]: i for i, g in enumerate(ug)}


def carry(src, dst, x, y):
    """A place of src's picture in dst's picture, through plane 53 of each (their own maps' reference) and the joined map."""
    c = cov(ro)
    x, y = (x - rv.W / 2 + .5) * c + rv.W / 2 - .5, (y - rv.H / 2 + .5) * c + rv.H / 2 - .5
    p = rv.placements(rv.solved(src + 'off'))
    q = rv.placements(rv.solved(dst + 'off'))
    x, y = rv.from_ref(p[53], x, y)
    x, y = rv.to_ref(U[u_of[(src, 53)]], x, y)
    x, y = rv.from_ref(U[u_of[(dst, 53)]], x, y)
    x, y = rv.to_ref(q[53], x, y)
    return (x - rv.W / 2 + .5) / c + rv.W / 2 - .5, (y - rv.H / 2 + .5) / c + rv.H / 2 - .5


d = json.load(open(js))
xy, lh, _ = rv.read_map(R / rn / 'result.tiff.hot-sites.txt')
s = lh.mean(1) >= 20
P = rv.placements(rv.solved(ro))
c = cov(ro)
X, Y = np.array([rv.to_ref(p, xy[s, 0], xy[s, 1]) for p in P]).transpose(1, 0, 2)
X, Y = ((X - rv.W / 2 + .5) / c + rv.W / 2 - .5).ravel(), ((Y - rv.H / 2 + .5) / c + rv.H / 2 - .5).ravel()
near = lambda x, y: np.hypot(X - x, Y - y).min()                                                                    # noqa: E731
rng = np.random.default_rng(1)
body = np.argwhere(ndi.uniform_filter(B[::8, ::8], 5) > 2) * 8
print('distance to the nearest strong path, places at random on the animal, 10/50/90 %%: %s' % np.percentile([near(x, y) for y, x in body[rng.integers(0, len(body), 500)]], [10, 50, 90]).round(0))
print('changed patches: %s' % np.percentile([near(b['x'], b['y']) for b in d['big']], [10, 50, 90]).round(0))
ch = (np.abs(B - A) > .1) & (np.abs(B - A) > .01 * np.maximum(A, B))
score = {'off': 0, 'on': 0, 'undecided': 0}
for b in d['big']:
    x, y = b['x'], b['y']
    if b['px'] < 20 or min(x, y) < 130 or x > rv.W - 131 or y > rv.H - 131:
        continue
    box = np.s_[y - 48:y + 48, x - 48:x + 48]
    lab, _ = ndi.label(ndi.binary_dilation(ch[box], iterations=3))
    k = (lab == lab[48, 48]) & ch[box]
    a, o = A[box], B[box]
    line = []
    for n in wit:
        u, v = carry(ro[:2], n[:2], x, y)
        u, v = int(round(float(u))), int(round(float(v)))
        ref = (a + o) / 2
        best = (-2, 0, 0)
        for dy in range(-10, 11):
            for dx in range(-10, 11):
                w = W[n][v + dy - 48:v + dy + 48, u + dx - 48:u + dx + 48]
                if w.shape == ref.shape:
                    r = np.corrcoef(np.sqrt(np.maximum(w, 0)).ravel(), np.sqrt(np.maximum(ref, 0)).ravel())[0, 1]
                    best = max(best, (r, dy, dx))
        r, dy, dx = best
        w = W[n][v + dy - 48:v + dy + 48, u + dx - 48:u + dx + 48]
        line.append((n, round(r, 2), float(w[k].mean()), float(np.abs(w - a)[k].mean()), float(np.abs(w - o)[k].mean())))
    v = ['on' if q[4] < .97 * q[3] else 'off' if q[3] < .97 * q[4] else '-' for q in line if q[1] > .6]
    won = v[0] if len(v) == 2 and v[0] == v[1] and v[0] != '-' else 'undecided'
    score[won] += 1
    print('(%5d,%5d) %5d px, path %4.0f px away | light off %6.2f on %6.2f | %s | %s' % (
        x, y, k.sum(), near(x, y), a[k].mean(), o[k].mean(), '; '.join('%s r %.2f light %.2f, off by %.3f, on by %.3f' % q for q in line), won))
print('both passes side with', score)

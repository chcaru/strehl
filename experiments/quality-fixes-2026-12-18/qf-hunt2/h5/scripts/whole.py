"""Part 2: the whole masters, by their depth maps.  python whole.py <subject> <out folder>
Prints, inside a kept window, how many of its places part 1 also flags (needs places.json there)."""
import mat  # first: it sets the thread limits
import json
import pathlib
import sys
import cv2
import numpy as np
import tifffile
from scipy import ndimage as nd

mat.guard()
s, out = sys.argv[1], sys.argv[2]
G = 3 * {'beetle': 4, 'scarab': 9, 'dragonfly': 7, 'second': 5}[s]
M = pathlib.Path(mat.MASTER[s])
z = tifffile.imread(M.with_name('result.depth.tif'))
print(s, 'second channel', np.percentile(z[1], [0, 5, 25, 50, 75, 95, 100]).round(3), flush=True)
dep, con = np.rot90(z[0], 1), np.rot90(z[1], 1)
R, C = dep.shape
F, L = np.zeros((R, C), 'f4'), np.zeros((R, C), 'f4')
for r in range(0, R, 33):
    y0, n = r * 16, min(33, R - r) * 16
    a, b = max(y0 - 16, 0), min(y0 + n + 16, R * 16)
    v = mat.show(mat.linear(s, 0, a, C * 16, b - a))[..., 1].astype('f4')
    d = cv2.GaussianBlur(v, (0, 0), 1) - cv2.GaussianBlur(v, (0, 0), 4)
    q = np.s_[y0 - a:y0 - a + n]
    F[r:r + n // 16] = np.sqrt((d[q]**2).reshape(n // 16, 16, C, 16).mean((1, 3)))
    L[r:r + n // 16] = v[q].reshape(n // 16, 16, C, 16).mean((1, 3))
live = (con > 0) & (L > 4)
step = np.zeros((R, C), bool)
for dy in range(-4, 5):
    for dx in range(-4, 5):
        o, l = np.roll(dep, (dy, dx), (0, 1)), np.roll(live, (dy, dx), (0, 1))
        step |= live & l & (np.abs(o - dep) >= G)
wide = nd.binary_dilation(step, iterations=1)
score = np.zeros((R, C), 'f4')
ref = np.zeros((R, C), 'f4')
for y, x in zip(*np.nonzero(step)):
    a, b, c, d = max(y - 12, 0), y + 13, max(x - 12, 0), x + 13
    yy, xx = np.mgrid[a:min(b, R), c:min(d, C)]
    m = (np.maximum(abs(yy - y), abs(xx - x)) >= 5) & live[a:b, c:d] & ~wide[a:b, c:d] & (np.abs(dep[a:b, c:d] - dep[y, x]) < G / 2)
    if m.sum() >= 12:
        ref[y, x] = np.median(F[a:b, c:d][m])
        if ref[y, x] >= 6 and F[y, x] < ref[y, x] / 3:
            score[y, x] = ref[y, x] - F[y, x]
lab, n = nd.label(score > 0, np.ones((3, 3)))
P = []
for i, b in enumerate(nd.find_objects(lab), 1):
    m = lab[b] == i
    if m.sum() < 2:
        continue
    yy, xx = np.nonzero(m)
    j = int(np.argmin((yy - yy.mean())**2 + (xx - xx.mean())**2))
    P.append(dict(x=int((xx[j] + b[1].start) * 16 + 8), y=int((yy[j] + b[0].start) * 16 + 8), px=int(m.sum() * 256), rank=float(score[b][m].sum())))
P.sort(key=lambda p: -p['rank'])
json.dump(P, open(out + '/whole.json', 'w'))
print(s, 'live cells', live.sum(), 'at a step %.4f' % (step.sum() / live.sum()), 'with a reference', (ref > 0).sum(), 'flagged %.5f of live' % ((score > 0).sum() / live.sum()), 'places', len(P))
f = pathlib.Path(out + '/places.json')
if s in mat.SUBJECTS and f.exists():
    T = json.load(open(f))
    X0, Y0 = mat.corner(s)
    h, w = mat.shape(s)
    mark = np.zeros((h, w), bool)
    for k in 'LVX':
        for p in T[k]:
            x0, y0, x1, y1 = p['box']
            mark[y0:y1, x0:x1] = True
    inside = [p for p in P if 300 <= p['x'] - X0 < w - 300 and 300 <= p['y'] - Y0 < h - 300]
    hit = [mark[p['y'] - Y0 - 16:p['y'] - Y0 + 17, p['x'] - X0 - 16:p['x'] - X0 + 17].mean() > .2 for p in inside]
    print('   inside the window', len(inside), 'also flagged by part 1', sum(hit), '| chance %.2f' % mark[300:-300, 300:-300].mean())

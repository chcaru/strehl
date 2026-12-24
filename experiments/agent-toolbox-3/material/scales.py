"""A weevil's scales as things. (1) opal: every scale's own colour pulled away from its neighbours', its light and shape kept. (2) the drawer: the
same scales cut out and laid in order of colour, each at one size on the plate, nothing repainted.
    python scales.py OUT-DIR"""
import sys

import cv2
import numpy as np

import kit
from colour import dominant
from tree import Tree

out = sys.argv[1]
q = np.maximum(kit.small('n11', 2) - 0.0, 0)
UM = 2 * kit.PITCH / kit.LIFE['n11']                         # um a pixel here
y = kit.lum(q)
flat = y / (cv2.GaussianBlur(y, (0, 0), 60 / UM) + 1e-4)     # the tree of light over the light round about: a scale in shade is still a scale
T = Tree(np.minimum(flat, 40).astype(np.float32), stops=10, floor=2e-2)
c = T.crisp()
dia = 2 * np.sqrt(T.area / np.pi) * UM
el = T.long / np.maximum(T.short, 1)
fil = T.area / (np.pi / 4 * T.long * T.short + 1)
ok = T.canon & (dia > 9) & (dia < 75) & (el < 3.2) & (fil > .7) & (c > .12)
b = T.best(np.where(ok, c * np.sqrt(dia), 0), 1.6)
t, rows = T.pick(b)
print('um a px %.2f' % UM, len(rows), 'scales; diameter um pct 10 50 90', np.percentile(dia[rows], [10, 50, 90]).round(1))
lab = np.full(T.L.size, -1, np.int64)
lab[rows] = np.arange(len(rows))
L = np.where(t >= 0, lab[np.maximum(t, 0)], -1)              # picture of scale numbers
n = np.bincount(L[L >= 0], minlength=len(rows)).astype(np.float32)
C = np.stack([np.bincount(L[L >= 0], q[..., i][L >= 0], len(rows)) for i in range(3)], -1) / n[:, None]
Y = kit.lum(C)
s = C / Y[:, None]                                            # colour at light one
# neighbours' colour: the mean of all scales' colours within about 6 scales
X, Z = T.cx[rows], T.cy[rows]
w = np.zeros(y.shape, np.float32)
m = np.zeros(q.shape, np.float32)
w[Z.astype(int), X.astype(int)] = 1
m[Z.astype(int), X.astype(int)] = np.log(np.maximum(s, .03))
W = cv2.GaussianBlur(w, (0, 0), 110 / UM)
N = (cv2.GaussianBlur(m, (0, 0), 110 / UM) / np.maximum(W, 1e-9)[..., None])[Z.astype(int), X.astype(int)]
d = np.log(np.maximum(s, .03)) - N
g = np.exp(np.clip(.8 * d, -1, 1))
new = s * g
new /= kit.lum(new)[:, None]                                  # light kept
gain = (new / np.maximum(s, .03)).astype(np.float32)
G = np.ones(q.shape, np.float32)
G[L >= 0] = gain[L[L >= 0]]
G = cv2.GaussianBlur(G, (0, 0), .8)
e = q * G
e *= (y / np.maximum(kit.lum(e), 1e-9))[..., None]
WH = .30
A, B = kit.show(q, WH), kit.show(e, WH)
kit.save(np.vstack([A, B])[:, ::1][::2, ::2], f'{out}/opal.jpg', 93)
P = dict(back=(700, 2150), side=(1500, 2300), leg=(1000, 640), knee=(420, 950))
edge = B.copy()
bd = (L != np.roll(L, 1, 0)) | (L != np.roll(L, 1, 1))
edge[bd] = [255, 0, 255]
kit.sheet([[(f'{k}: {l}, half size, at ({x},{yy})', im[yy:yy + 400, x:x + 400]) for l, im in (('capture', A), ('opal', B), ('what was picked', edge))] for k, (x, yy) in P.items()], f'{out}/opal-crops.jpg')
# the drawer: the sharpest and roundest, sorted by dominant wavelength; cut from the full-size master, all at one exposure
nm, pu = dominant(C)
r_ = T.peri[rows] ** 2 / (4 * np.pi * T.area[rows])
good = (c[rows] > .35) & np.isfinite(nm) & (dia[rows] > 26) & (dia[rows] < 58) & (el[rows] < 1.6) & (fil[rows] > .88) & (X > 40) & (Z > 40) & (X < y.shape[1] - 40) & (Z < y.shape[0] - 40)
i = np.flatnonzero(good)
cols, lines, H = 40, 20, 27
print(len(i), 'round and sharp;', cols * lines, 'laid out')
sh = (T.stat(np.abs(y - cv2.GaussianBlur(y, (0, 0), 1.2))) / np.maximum(T.stat(y), 1e-9))[rows]      # its own fine texture: tells a sharp scale from a blurred one
i = i[sh[i] > np.percentile(sh[i], 18)]
i = i[np.argsort(r_[i])[:cols * lines]]
i = i[np.argsort(nm[i])]
print('nm', nm[i][[0, len(i) // 4, len(i) // 2, 3 * len(i) // 4, -1]].round(1))
plate = np.zeros((lines * 2 * H, cols * 2 * H, 3), np.float32)
for r, j in enumerate(i):
    x, yy = int(round(2 * X[j])), int(round(2 * Z[j]))
    a = cv2.resize((L[yy // 2 - H:yy // 2 + H, x // 2 - H:x // 2 + H] == j).astype(np.float32), (4 * H, 4 * H), interpolation=cv2.INTER_LINEAR)[H:3 * H, H:3 * H]
    a = np.clip(cv2.GaussianBlur(a, (0, 0), 1.3) * 1.8 - .1, 0, 1)
    u, v = r // lines, r % lines
    plate[v * 2 * H:(v + 1) * 2 * H, u * 2 * H:(u + 1) * 2 * H] = kit.crop('n11', x - H, yy - H, 2 * H) * a[..., None]
kit.save(kit.show(plate, WH), f'{out}/drawer.jpg', 95)

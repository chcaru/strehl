"""V10 of measure.md: light on dark places that no shot in focus there holds.  python ghosts.py <subject> <folder>"""
import mat  # first: it sets the thread limits
import json
import sys
import cv2
import numpy as np
from scipy import ndimage as nd

mat.guard()
s, out = sys.argv[1], sys.argv[2]
W = {'beetle': 4, 'scarab': 9, 'dragonfly': 7}[s]
X0, Y0 = mat.corner(s)
load = lambda n: np.load(f'{out}/{n}.npy')
least, yes, st, own = load('least2'), load('own2') >= 0, load('step') > 0, load('own2')
h, w = least.shape
ok = np.zeros((h, w), bool)
ok[300:-300, 300:-300] = True
ok &= yes & (least < 40)


def read(m8, name, tell=False):
    ok = globals()['ok'] & (load('sure') > 10) if 'sure' in name else globals()['ok']
    v = cv2.GaussianBlur(m8.astype('f4').mean(2), (0, 0), 6) - least
    f = np.where(ok & (v >= 10), v - 9, 0)
    lab, n = nd.label(f > 0)
    size = np.bincount(lab.ravel())
    P = []
    for i, b in enumerate(nd.find_objects(lab), 1):
        if size[i] >= 100:
            m = lab[b] == i
            y, x = np.nonzero(m)
            c = int(np.argmin((x - x.mean())**2 + (y - y.mean())**2))
            P.append(dict(x=int(x[c]) + b[1].start + X0, y=int(y[c]) + b[0].start + Y0, px=int(size[i]), rank=float(f[b][m].sum()), own=int(np.median(own[b][m])), over=float(np.median(v[b][m])),
                          step=float(st[b][m].mean()), floor=0., bare=1., kind='G2', box=[b[1].start, b[0].start, b[1].stop, b[0].stop]))
    P.sort(key=lambda p: -p['rank'])
    print(f'{s} {name}: places {len(P)}, at a step {sum(p["step"] >= .5 for p in P)}; px share at steps %.5f, elsewhere %.5f, of dark sure px %.3g' %
          ((f[ok & st] > 0).mean(), (f[ok & ~st] > 0).mean(), ok.sum()), flush=True)
    return P


today = mat.show(np.ascontiguousarray(mat.finished(s)))
P = read(today, 'today')
B = read(mat.show(np.ascontiguousarray(mat.finished(s, 'today-no-layer'))), 'no layer')
read(load('next'), 'clean control (sure px only)')
for a in ('rule', 'rule-no-layer'):
    read(mat.show(np.ascontiguousarray(mat.finished(s, a))), a)
b = [(p['x'], p['y']) for p in B]
for p in P:
    p['bare'] = float(any(abs(p['x'] - x) < 40 and abs(p['y'] - y) < 40 for x, y in b))
T = json.load(open(out + '/places.json'))
T['G2'] = P
np.save(out + '/ghost.npy', np.where(ok & (cv2.GaussianBlur(today.astype('f4').mean(2), (0, 0), 6) - least >= 10), 1, 0).astype('u1'))
json.dump(T, open(out + '/places.json', 'w'))

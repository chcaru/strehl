"""S of measure.md: light that lies under every shot in focus there.  python sunk.py <subject> <folder>"""
import mat  # first: it sets the thread limits
import json
import sys
import cv2
import numpy as np
from scipy import ndimage as nd

mat.guard()
s, out = sys.argv[1], sys.argv[2]
X0, Y0 = mat.corner(s)
load = lambda n: np.load(f'{out}/{n}.npy')
least, own, st, sure = load('least2'), load('own2'), load('step') > 0, load('sure') > 10
h, w = least.shape
ok = np.zeros((h, w), bool)
ok[300:-300, 300:-300] = True
ok &= own >= 0
low = load('low')
floor = cv2.GaussianBlur(np.ascontiguousarray(mat._window(s).whole[..., 1]).astype('f4'), (0, 0), 1) <= low * 1.02 + 2
for name, m8 in (('today', None), ('today-no-layer', None), ('rule', None), ('clean control', load('next'))):
    a = mat.show(np.ascontiguousarray(mat.finished(s, name))) if m8 is None else m8
    v = least - cv2.GaussianBlur(a.astype('f4').mean(2), (0, 0), 6)
    f = np.where(ok & (v >= 25), v - 24, 0)
    lab, n = nd.label(f > 0)
    size, P = np.bincount(lab.ravel()), []
    for i, b in enumerate(nd.find_objects(lab), 1):
        if size[i] >= 100:
            m = lab[b] == i
            y, x = np.nonzero(m)
            c = int(np.argmin((x - x.mean())**2 + (y - y.mean())**2))
            P.append(dict(x=int(x[c]) + b[1].start + X0, y=int(y[c]) + b[0].start + Y0, px=int(size[i]), rank=float(f[b][m].sum()), own=int(np.median(own[b][m])), under=float(np.median(v[b][m])),
                          step=float(st[b][m].mean()), floor=float(floor[b][m].mean()), bare=1., kind='S', box=[b[1].start, b[0].start, b[1].stop, b[0].stop]))
    P.sort(key=lambda p: -p['rank'])
    print(f'{s} {name}: places {len(P)}, at a step {sum(p["step"] >= .5 for p in P)}; px share at steps %.5f, elsewhere %.5f' % ((f[ok & st] > 0).mean(), (f[ok & ~st] > 0).mean()), flush=True)
    if name == 'today':
        T = json.load(open(out + '/places.json'))
        T['S'] = P
        json.dump(T, open(out + '/places.json', 'w'))
        for p in P[:20]:
            print('  ', p['x'], p['y'], p['px'], 'under by %.0f, at a step %.1f, at the darkest %.2f, own %d' % (p['under'], p['step'], p['floor'], p['own']))

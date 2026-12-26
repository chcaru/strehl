"""How wide is the fog on black skin, and how strong in the chosen picture?  python chosen.py <subject> <folder>
Fog: the merge's blurred light (6 px, plain curve) over the least of the planes in focus there by a limit (5 or 10 of 255),
where that least is under 15. For each limit: share of such black px, the same for the picture from planes k* + 1 (sure px
only), and what the chosen picture shows there: its strongest colour on fog, and on black px without fog within 60 px."""
import mat  # first: it sets the thread limits
import sys
import cv2
import numpy as np
from scipy import ndimage as nd

mat.guard()
s, out = sys.argv[1:3]
X0, Y0 = mat.corner(s)
h, w = mat.shape(s)
fx, fy = mat.frame(s)
least, own, sure = np.load(out + '/least2.npy'), np.load(out + '/own2.npy') >= 0, np.load(out + '/sure.npy') > 10
f = mat.final(s, X0 - fx, Y0 - fy, w, h)[..., :3]
f = cv2.GaussianBlur((f >> 8).astype('u1') if f.dtype == np.uint16 else f, (0, 0), 3).max(2)
b = lambda a: cv2.GaussianBlur(a.astype('f4').mean(2), (0, 0), 6)
T, C = b(mat.show(np.ascontiguousarray(mat.finished(s)))) - least, b(np.load(out + '/next.npy')) - least
ok = np.zeros((h, w), bool)
ok[300:-300, 300:-300] = True
ok &= own & (least < 15)
for lim in (5, 10):
    m = ok & (T >= lim)
    lab, n = nd.label(m)
    size = np.bincount(lab.ravel())
    big = np.flatnonzero(size >= 300)[1:]
    big = big[np.argsort(-size[big])]
    print(f'{s} limit {lim}: share of black px {m.sum() / ok.sum():.4f}; sure px only {m[sure].sum() / (ok & sure).sum():.4f}, control {(ok & sure & (C >= lim)).sum() / (ok & sure).sum():.4f}; patches of 300 px or more {len(big)}, black px {ok.sum()}')
    for i in big[:12]:
        g = nd.find_objects((lab == i).astype('u1'))[0]
        g = tuple(slice(max(a.start - 60, 0), a.stop + 60) for a in g)
        o = lab[g] == i
        near = nd.binary_dilation(o, iterations=60) & ok[g] & (T[g] < 2)
        y, x = np.nonzero(o)
        c = np.argmin((x - x.mean())**2 + (y - y.mean())**2)
        print('   %d,%d  %d px, over by %.0f; chosen, strongest colour: %.0f on it, %.0f on black beside' % (x[c] + g[1].start + X0, y[c] + g[0].start + Y0, size[i], np.median(T[g][o]), np.median(f[g][o]), np.median(f[g][near]) if near.any() else -1))

"""Whose light lies in a ghost?  python whose.py <subject> <folder> <kind>
For every place of the kind: the merge's light there before the finish (whole) and after it, that of the own plane,
the least and the most of all planes, and the plane whose blurred light (blur 6 px, 64 px round) is most like the merge's."""
import mat  # first: it sets the thread limits
import json
import sys
import cv2
import numpy as np

mat.guard()
s, out, kind = sys.argv[1:4]
X0, Y0 = mat.corner(s)
z = np.load(out + '/cuts.npz')
L, cuts = [tuple(p) for p in z['L']], z['cuts']
T = json.load(open(out + '/places.json'))[kind]
high, low, own = (np.load(f'{out}/{n}.npy', mmap_mode='r') for n in ('high', 'low', 'own2'))
least = np.load(out + '/least2.npy', mmap_mode='r')
whole = mat._window(s).whole
fin = mat.finished(s)
b = lambda a, r: cv2.GaussianBlur(np.ascontiguousarray(a).astype('f4'), (0, 0), r)
print('place | px | own plane | green DN: own, merge before finish, least, most of all planes | at the most %, at the least % | planes that are as bright | most alike plane, r')
for i, p in enumerate(T):
    if (p['x'], p['y']) not in L:
        continue
    c = cuts[L.index((p['x'], p['y']))][..., 1].astype('f4')
    r = np.s_[p['y'] - Y0 - 64:p['y'] - Y0 + 64, p['x'] - X0 - 64:p['x'] - X0 + 64]
    v = b(mat.show(np.array(fin[r])).mean(2), 6) - least[r]
    m = v >= (10 if kind == 'G' else -999)
    if kind != 'G' or not m.any():
        m = np.hypot(*np.mgrid[-64:64, -64:64]) < 12
    w = b(whole[r][..., 1], 1)
    B = np.stack([b(a, 6) for a in c])
    lev = B[:, m].mean(1)
    M = b(whole[r][..., 1], 6)
    k = int(np.median(own[r][m]))
    q = np.s_[32:96, 32:96]
    cc = [np.corrcoef(M[q].ravel(), a[q].ravel())[0, 1] for a in B]
    j = int(np.argmax(cc))
    as_ = np.flatnonzero(lev >= .9 * M[m].mean())
    print('%s%d %d,%d | %d | %d | %.0f %.0f %.0f %.0f | %.0f %.0f | %s | %d %.2f' % (
        kind, i, p['x'], p['y'], m.sum(), k, lev[k] if 0 <= k < len(lev) else -1, M[m].mean(), lev.min(), lev.max(), 100 * (w >= high[r] * .97 - 2)[m].mean(),
        100 * (w <= low[r] * 1.03 + 2)[m].mean(), '%d..%d (%d)' % (as_.min(), as_.max(), len(as_)) if len(as_) else 'none', j, cc[j]))

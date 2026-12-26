"""Which size of the picture brings a ghost, and from which plane?  python levels.py <subject> <folder> <out.npz> x,y,r[,x0,y0] ...
Round each place all planes are cut out, 256 px. The merge before its finish minus the own plane is split into bands by
size (blurs of 2, 4, 8, 16, 32 px), and in each band the plane whose band is nearest to the merge's over the place."""
import mat  # first: it sets the thread limits
import os
import sys
import cv2
import numpy as np

mat.guard()
s, out, keep = sys.argv[1:4]
X0, Y0 = mat.corner(s)
P = [tuple(int(v) for v in a.split(',')) for a in sys.argv[4:]]
S = 128
if os.path.exists(keep):
    cuts = np.load(keep)['cuts']
else:
    cuts = np.zeros((len(P), mat.count(s), 2 * S, 2 * S), 'f4')
    for k in range(mat.count(s)):
        p = mat.plane(s, k)
        for i, (x, y, r) in enumerate(P):
            cuts[i, k] = p[y - Y0 - S:y - Y0 + S, x - X0 - S:x - X0 + S, 1]
        del p
    np.savez(keep, cuts=cuts)
whole = mat._window(s).whole
own2 = np.load(out + '/own2.npy', mmap_mode='r')
R = (0, 2, 4, 8, 16, 32)
b = lambda a, r: cv2.GaussianBlur(a, (0, 0), r) if r else a
for (x, y, r), c in zip(P, cuts):
    q = np.s_[y - Y0 - S:y - Y0 + S, x - X0 - S:x - X0 + S]
    w = np.ascontiguousarray(whole[q][..., 1]).astype('f4')
    m = np.hypot(*np.mgrid[-S:S, -S:S]) <= r
    k = int(np.median(own2[q][m]))
    d = w - c[k]
    print(f'{x},{y} within {r} px: own plane {k}: {c[k][m].mean():.0f} DN; merge {w[m].mean():.0f}; planes as bright as the merge there: '
          + str(np.flatnonzero(c[:, m].mean(1) >= w[m].mean() * .95).tolist())[:160])
    t = []
    for lo, hi in zip(R, R[1:] + (None,)):
        band = lambda a: b(a, lo) - (b(a, hi) if hi else 0)
        bw, bc = band(w), np.stack([band(a) for a in c])
        j = int(np.abs(bc[:, m] - bw[m]).mean(1).argmin())
        t.append(f'{lo}-{hi or "all"} px: {(band(d))[m].mean():+.0f} DN, nearest plane {j}, error {np.abs(bc[j][m] - bw[m]).mean():.0f} against {np.abs(bc[k][m] - bw[m]).mean():.0f} for the own')
    print('   ' + '\n   '.join(t), flush=True)

"""python cmp.py <default master> <other master> <depth.tif or -> <out.npz>: where two masters differ. Camera green (white 1).
Per 32 px tile: share of pixels lit over 0.3 in either, light in those px (other over default), px changed by over 0.02."""
import sys
import numpy as np, tifffile
from prof import C
a, b = (tifffile.memmap(f, mode='r') for f in sys.argv[1:3]); H, W = a.shape[:2]; T = 32; h, w = H // T * T, W // T * T
g = C.T[:, 1].astype(np.float32); A, B = (np.concatenate([np.asarray(m[y:y+512, :w], np.float32) @ g for y in range(0, h, 512)])[:h] for m in (a, b))
t = lambda q: q.reshape(h // T, T, w // T, T).sum((1, 3))
lit = np.maximum(A, B) > .3; ch = np.abs(A - B) > .02
print('px over 0.3 in either: %d; px changed by over 0.02: %d (up %d, down %d)' % (lit.sum(), ch.sum(), (ch & (B > A)).sum(), (ch & (B < A)).sum()))
for lo, hi in ((.02, .1), (.1, .3), (.3, .6), (.6, 1), (1, 9)):
    m = (A >= lo) & (A < hi)
    if m.any(): print('default %4.2f to %4.2f: %9d px, light other/default: whole %.4f, median %.4f, 1 and 99 %% %.3f %.3f' % (lo, hi, m.sum(), B[m].sum() / A[m].sum(), *np.percentile(B[m] / A[m], [50, 1, 99])))
n, ca, sa, sb = t(lit.astype(np.float32)), t(ch.astype(np.float32)), t(np.where(lit, A, 0)), t(np.where(lit, B, 0))
D = np.asarray(tifffile.imread(sys.argv[3])[0], np.float32) if sys.argv[3] != '-' else None
o = np.argsort(-(np.abs(sb - sa)).ravel())[:60]
for i in o:
    y, x = divmod(int(i), w // T); d = '' if D is None else ' depth %.1f' % np.median(D[y * T * D.shape[0] // H:(y + 1) * T * D.shape[0] // H, x * T * D.shape[1] // W:(x + 1) * T * D.shape[1] // W])
    print('tile x %5d y %5d lit %4d changed %4d light %.3f%s' % (x * T, y * T, n[y, x], ca[y, x], sb[y, x] / max(sa[y, x], 1e-9), d))
np.savez(sys.argv[4], lit=n, changed=ca, a=sa, b=sb)

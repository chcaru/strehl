"""python members.py MASTER DEPTH.json WARPMAP CAPTURE x,y,n,plane [...]
One plane: each of the four shots alone (bilinear, so each colour is guessed at three sites in four, or two for green)
against the group's assembly (every colour measured at every site). Fine colour as in planes.py, 1 px colour smoothing
on both. The four shots put a hair on four different places of the colour filter."""
import sys

import numpy as np
import tifffile

from detect import hair, white
from planes import INV, corr, fine, rms, smooth
from rawplane import A7CR, Stack

im, w = tifffile.memmap(sys.argv[1], mode='r'), white(sys.argv[1])
s = Stack(sys.argv[4], sys.argv[2], sys.argv[3], im)
for a in sys.argv[5:]:
    x, y, n, p = (int(v) for v in a.split(','))
    t = np.nan_to_num(np.asarray(im[y:y + n, x:x + n, :3], np.float32))
    tc = t @ A7CR.T.astype(np.float32)
    m = hair(t / w)
    m[:12] = m[-12:] = m[:, :12] = m[:, -12:] = False
    grp, sh = s.place(p, x, y, n)
    g = np.array([(grp[..., c] * tc[..., c]).sum() / (grp[..., c] ** 2).sum() for c in range(3)], np.float32)
    f = lambda v: fine(smooth(v.astype(np.float32) * g) @ INV / w)
    G, M = f(grp), [f(s.place(p, x, y, n, k, sh)[0]) for k in range(4)]
    print('place %s hair px %d: group rms %.2f; shots alone rms %s; shot to group %s; shot to shot %s' % (
        a, m.sum(), rms(G, m), ' '.join('%.2f' % rms(v, m) for v in M), ' '.join('%.3f' % corr(v, G, m) for v in M),
        ' '.join('%.3f' % corr(M[i], M[j], m) for i in range(4) for j in range(i))))

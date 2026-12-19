"""qf-pinned: split an export's changed pixels (>= 4 codes) into those near a real master change (>= thr linear,
dilated by R px) and those elsewhere (the cascade of small global changes and the encoder's response to them).

    python -I attrib.py <off master> <white master> <off.npy> <white.npy> <out.txt> [thr 0.01] [R 32]

Also the level of the changed pixels: share of them under PQ code 64 (about 0.06 nits, the black ground), and the
mean signed change per channel inside and outside.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

ma, mb = (tifffile.memmap(p, mode='r') for p in sys.argv[1:3])
ea, eb = (np.load(p, mmap_mode='r') for p in sys.argv[3:5])
thr = float(sys.argv[6]) if len(sys.argv) > 6 else 0.01
R = int(sys.argv[7]) if len(sys.argv) > 7 else 32
h, w = ea.shape[:2]
near = np.zeros((h, w), bool)
for y0 in range(0, h, 512):
    a = np.asarray(ma[y0:y0 + 512]); b = np.asarray(mb[y0:y0 + 512])
    near[y0:y0 + a.shape[0]] = np.abs(b - a).max(2) >= thr
near = ndi.binary_dilation(near, structure=np.ones((3, 3), bool), iterations=R)
tot = dict(n=0, near=0, far=0, far_dark=0, near_dark=0)
sd_near = np.zeros(3); sd_far = np.zeros(3)
for y0 in range(0, h, 512):
    a = np.asarray(ea[y0:y0 + 512]).astype(np.int32); b = np.asarray(eb[y0:y0 + 512]).astype(np.int32)
    d = b - a
    ch = np.abs(d).max(2) >= 4
    nr = near[y0:y0 + a.shape[0]]
    dark = a.max(2) < 64
    tot['n'] += ch.sum(); tot['near'] += (ch & nr).sum(); tot['far'] += (ch & ~nr).sum()
    tot['far_dark'] += (ch & ~nr & dark).sum(); tot['near_dark'] += (ch & nr & dark).sum()
    sd_near += d[ch & nr].sum(0); sd_far += d[ch & ~nr].sum(0)
N = h * w
with open(sys.argv[5], 'w') as f:
    f.write('# export pixels changed by >= 4 codes, split by a master change >= %g dilated %d px\n' % (thr, R))
    f.write('area near a master change: %.4f %% of the frame\n' % (100 * near.mean()))
    f.write('changed: %d (%.4f %%)\n' % (tot['n'], 100 * tot['n'] / N))
    f.write('  near: %d (%.4f %% of the frame), of them under code 64: %d\n' % (tot['near'], 100 * tot['near'] / N,
                                                                              tot['near_dark']))
    f.write('  elsewhere: %d (%.4f %% of the frame), of them under code 64: %d\n' % (
        tot['far'], 100 * tot['far'] / N, tot['far_dark']))
    f.write('  mean signed change of the changed pixels, R G B: near %s, elsewhere %s\n' % (
        np.round(sd_near / max(tot['near'], 1), 2), np.round(sd_far / max(tot['far'], 1), 2)))
print(open(sys.argv[5]).read())

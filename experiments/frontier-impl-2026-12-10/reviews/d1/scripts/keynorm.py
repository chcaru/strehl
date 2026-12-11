"""What the ground key's light would change under the D1 norm (estimate on the raw master, not the healed one).

  python keynorm.py <master.tiff> <keyed.u8> <pedestal>

light_old = max(luma - pedestal, 0); light_new = max(max(luma, 0.0722 * largest) - pedestal, 0).
Counts pixels whose light rises, split by: in the largest keyed component (the ground proper), in another keyed
component (keyed islands), not keyed; and how many of the rising pixels on the ground proper rise above the
threshold-scale level (given as a 4th argument, the key threshold)."""
import sys

import numpy as np
import tifffile
from scipy import ndimage

mp, kp, ped = sys.argv[1], sys.argv[2], np.float32(sys.argv[3])
thr = np.float32(sys.argv[4]) if len(sys.argv) > 4 else None
m = tifffile.memmap(mp, mode='r')
H, W = m.shape[:2]
keyed = np.fromfile(kp, np.uint8).reshape(H, W) == 1
lab, n = ndimage.label(keyed)
sizes = np.bincount(lab.ravel())
sizes[0] = 0
ground = lab == sizes.argmax()
island = keyed & ~ground
rise = np.zeros((H, W), bool)
big = np.zeros((H, W), bool)
for ys in range(0, H, 512):
    c = np.asarray(m[ys:ys + 512, :, :3], np.float32)
    Y = (np.float32(0.2126) * c[..., 0] + np.float32(0.7152) * c[..., 1]) + np.float32(0.0722) * c[..., 2]
    N = np.maximum(Y, np.float32(0.0722) * c.max(axis=2))
    lo = np.maximum(Y - ped, 0)
    ln = np.maximum(N - ped, 0)
    rise[ys:ys + 512] = ln > lo
    if thr is not None:
        big[ys:ys + 512] = (ln - lo) > thr
for name, mask in (('ground proper', ground), ('keyed islands', island), ('not keyed', ~keyed)):
    print('%-14s px %10d light rises %8d (%.2f per million)%s' % (
        name, mask.sum(), (rise & mask).sum(), 1e6 * (rise & mask).sum() / max(1, mask.sum()),
        '' if thr is None else '; rise above threshold %d' % (big & mask).sum()))

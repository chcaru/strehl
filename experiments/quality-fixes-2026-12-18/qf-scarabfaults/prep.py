"""Upright copies as .npy, for quick crops. A2 (its own frame), the hunted picture and two masters (master frame)."""
import numpy as np, tifffile, os
O = 'G:/strehl-work/qf-scarabfaults/arr/'
os.makedirs(O, exist_ok=True)
A2 = 'G:/strehl-work/finals-2026-12-24/green-scarab-a2.tif'
HUNT = 'G:/strehl-work/tb-check-p1/b/work/store/photographs/green-scarab/pictures/858db0fedc484e9f895a/whole.tiff'
M = 'G:/strehl-work/qf-c27/masters/green-scarab/%s/master.tiff'
a = tifffile.imread(A2); print('A2', a.shape, a.dtype); np.save(O + 'a2.npy', a); del a
h = tifffile.imread(HUNT); print('hunt', h.shape, h.dtype)
if h.shape[0] < h.shape[1]: h = np.rot90(h, 1); print('turned')
np.save(O + 'hunt.npy', h); del h
for n in ('ring-floor-hits', 'unset', 'ring-floor'):
    m = tifffile.memmap(M % n, mode='r')
    out = np.lib.format.open_memmap(O + n + '.npy', mode='w+', dtype=np.float32, shape=(m.shape[1], m.shape[0], 3))
    for y in range(0, m.shape[0], 256): out[:, y:y + 256] = np.rot90(np.asarray(m[y:y + 256]), 1)
    out.flush(); print(n, out.shape)

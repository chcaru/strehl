"""qf-review-pinned: control for glow.py. Builds a planted "white" master from the off master: x 1.02 at every
pixel 200 px or more from the lane's core change (taken from the real white master), unchanged nearer; and a
planted HDR array: the off array +5 codes in G on the same pixels. glow.py must read ratio 1.02 and 100 % moved
in the rings from 256 px, 1.000 and 0 % in the rings under 128 px.

    python -I glowctl.py <off master> <white master> <off.npy> <out dir>
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

offp, whtp, offn, outd = sys.argv[1:5]
mo = tifffile.memmap(offp, mode='r')
mw = tifffile.memmap(whtp, mode='r')
H, W = mo.shape[:2]
h4, w4 = H // 4, W // 4
big = np.zeros((h4, w4), np.float32)
for y0 in range(0, H, 512):
    a = np.asarray(mo[y0:y0 + 512], np.float32)
    b = np.asarray(mw[y0:y0 + 512], np.float32)
    d = np.abs(a - b).max(axis=2)
    hh = d.shape[0] // 4
    big[y0 // 4:y0 // 4 + hh] = d[:hh * 4].reshape(hh, 4, w4, 4).max(axis=(1, 3))
dist = ndi.distance_transform_edt(~(big >= 0.01)) * 4.0
far = np.repeat(np.repeat(dist >= 200, 4, axis=0), 4, axis=1)[:H, :W]
pm = tifffile.memmap(outd + '/planted-master.tiff', shape=mo.shape, dtype=np.float32, photometric='rgb')
eo = np.load(offn, mmap_mode='r')
pe = np.lib.format.open_memmap(outd + '/planted.npy', mode='w+', dtype=np.uint16, shape=eo.shape)
for y0 in range(0, H, 512):
    a = np.asarray(mo[y0:y0 + 512], np.float32)
    f = far[y0:y0 + a.shape[0]]
    pm[y0:y0 + a.shape[0]] = np.where(f[..., None], a * 1.02, a)
    c = np.asarray(eo[y0:y0 + 512]).copy()
    g = c[..., 1].astype(np.int32)
    c[..., 1] = np.where(f, np.minimum(g + 5, 1023), g).astype(np.uint16)
    pe[y0:y0 + a.shape[0]] = c
pm.flush()
pe.flush()
print('planted written')

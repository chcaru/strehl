"""qf-depthwin2: a confined window's cell mask (window3.py's mask.npz) as the reviewer's master-pixel mask.

    python -I mask2npz.py <window dir> <master.tiff (for its shape)>

Writes <window dir>/mask-acts.npz (cells where m > 0: the window acts) and mask-core.npz (m = 1), each as the
reviewer's scripts read it: `shape` (H, W) and `mask` (np.packbits of the flattened bool image). A cell is 8 plane
px = 16 master px.
"""
import pathlib
import sys

import numpy as np
import tifffile

d = pathlib.Path(sys.argv[1])
H, W = tifffile.memmap(sys.argv[2], mode='r').shape[:2]
z = np.load(d / 'mask.npz')
m = z['m']
for name, cells in (('mask-acts.npz', m > 0), ('mask-core.npz', m >= 1)):
    img = np.repeat(np.repeat(cells, 16, axis=0), 16, axis=1)[:H, :W]
    full = np.zeros((H, W), bool)
    full[:img.shape[0], :img.shape[1]] = img
    np.savez_compressed(d / name, shape=np.array([H, W]), mask=np.packbits(full.ravel()))
    print('%s: %.4f of the frame' % (name, full.mean()))

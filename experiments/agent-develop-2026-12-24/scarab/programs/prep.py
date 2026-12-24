"""prep.py MASTER.tiff DEPTH.tif: the master as an upright float32 .npy, and an upright copy at a third for finding things.

The master is 9504 x 6336 with the animal lying on its side, head to the right. Turning it by exactly 90 degrees moves no
light: every pixel keeps its value. Upright (head up) = np.rot90(m, 1): up[r, c] = m[c, 9503 - r].
"""
import numpy as np, tifffile, sys, shutil, os
from place import D
[os.makedirs(D + f, exist_ok=True) for f in ('look', 'out')]
shutil.copyfile(sys.argv[1], D + 'master.tiff'); shutil.copyfile(sys.argv[2], D + 'depth.tif')
m = tifffile.memmap(D + 'master.tiff', mode='r')
with tifffile.TiffFile(D + 'master.tiff') as t: print(t.pages[0].tags['ImageDescription'].value[:600])
d = tifffile.imread(D + 'depth.tif')
H, W = m.shape[:2]
out = np.lib.format.open_memmap(D + 'up.npy', mode='w+', dtype=np.float32, shape=(W, H, 3))
for y in range(0, H, 256): out[:, y:y + 256] = np.rot90(np.asarray(m[y:y + 256]), 1)
out.flush()
s = np.empty((W // 3, H // 3, 3), np.float32)
for y in range(0, W, 384):
    a = np.asarray(out[y:y + 384]); s[y // 3:y // 3 + a.shape[0] // 3] = a.reshape(a.shape[0] // 3, 3, H // 3, 3, 3).mean((1, 3))
np.save(D + 'up3.npy', s)
np.save(D + 'depth-up.npy', np.stack([np.rot90(p, 1) for p in d]).astype(np.float32))
print(s.shape, 'max channel, percentiles 1 10 50 90 99 99.9', np.percentile(s.max(-1), [1, 10, 50, 90, 99, 99.9]))
print('over white %.4f %%, below zero in some channel %.2f %%' % (100 * float((s.max(-1) > 1).mean()), 100 * float((s.min(-1) < 0).mean())))





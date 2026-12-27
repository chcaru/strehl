"""prep.py MASTER.tiff: the master upright as up.npy, in strips."""
import sys
import numpy as np, tifffile
from place import D
m = tifffile.memmap(sys.argv[1], mode='r'); W, H = m.shape[:2]
o = np.lib.format.open_memmap(D + 'up.npy', mode='w+', dtype=np.float32, shape=(H, W, 3))
for y in range(0, W, 256): o[:, y:y + 256] = np.rot90(np.asarray(m[y:y + 256]), 1)
o.flush()

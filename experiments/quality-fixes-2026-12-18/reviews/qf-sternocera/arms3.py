"""Question 2: the 10 s master on the 2.5 s arms' scale, so that all three take one develop.   python arms3.py T1.tiff T2.tiff OUT.tiff"""
import sys

import numpy as np
import tifffile

a, b = (tifffile.memmap(f) for f in sys.argv[1:3])
r = np.median(b[4096:5120, 768:2816, 1]) / np.median(a[4096:5120, 768:2816, 1])
with tifffile.TiffFile(sys.argv[1]) as t:
    desc = t.pages[0].tags['ImageDescription'].value
tifffile.imwrite(sys.argv[3], (np.array(b) / r).astype(np.float32), photometric='rgb', description=desc, metadata=None, rowsperstrip=16, software='Strehl scene-linear master v1')
print('ratio of light %.4f' % r)

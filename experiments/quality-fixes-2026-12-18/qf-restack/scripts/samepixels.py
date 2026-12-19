"""qf-restack: are two masters the same picture bit for bit? Decodes both TIFFs (any compression) and compares
shape, dtype and every sample's bits; prints both files' SHA-256 and the count and largest size of any
difference. Control: a master against itself reads equal; one sample nudged by one ulp reads 1 different.

    python -I samepixels.py <a.tiff> <b.tiff>       python -I samepixels.py --control <a.tiff>
"""
import hashlib
import sys

import numpy as np
import tifffile


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def compare(a, b):
    if a.shape != b.shape or a.dtype != b.dtype:
        return 'shape/dtype differ: %s %s / %s %s' % (a.shape, a.dtype, b.shape, b.dtype)
    ua, ub = a.view(np.uint32), b.view(np.uint32)
    n = int(np.count_nonzero(ua != ub))
    if n == 0:
        return 'EQUAL bit for bit (%s %s)' % (a.shape, a.dtype)
    d = np.abs(a.astype(np.float64) - b.astype(np.float64))
    return 'DIFFER: %d samples, largest |difference| %.6g' % (n, float(d.max()))


if sys.argv[1] == '--control':
    a = tifffile.imread(sys.argv[2])
    print('control, against itself:', compare(a, a.copy()))
    b = a.copy()
    b.view(np.uint32)[100, 100, 1] += 1
    print('control, one sample nudged by one ulp:', compare(a, b))
    sys.exit()
a, b = tifffile.imread(sys.argv[1]), tifffile.imread(sys.argv[2])
for p in sys.argv[1:3]:
    with tifffile.TiffFile(p) as t:
        pg = t.pages[0]
        print(p, 'sha256', sha(p), 'compression', pg.compression.name, pg.shape, pg.dtype)
print(compare(a, b))

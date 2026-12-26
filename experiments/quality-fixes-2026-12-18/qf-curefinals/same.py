"""python same.py A B : px that differ between two pictures of one size, and the most, in codes of 65,535. Exit 1 if any."""
from common import *
a, b = (tifffile.memmap(f, mode='r') if f.endswith('tiff') else tifffile.imread(f) for f in sys.argv[1:3]); n = mx = 0; assert a.shape == b.shape and a.dtype == b.dtype, (a.shape, b.shape)
for y in range(0, len(a), 500): d = np.abs(np.asarray(a[y:y + 500]).astype(np.int32) - np.asarray(b[y:y + 500])).max(-1); n += int((d > 0).sum()); mx = max(mx, int(d.max()))
print('%s | %s: %d px differ, the most %d' % (*sys.argv[1:3], n, mx)); sys.exit(n > 0)

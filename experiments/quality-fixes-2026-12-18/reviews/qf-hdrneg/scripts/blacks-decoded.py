"""Reviewer qf-review-hdrneg: the lifted ground pixels in the decoded HDR files
(lane's exports, read only). usage: blacks-decoded.py <dump name> <base avif> <odd avif>
Prints, for every pixel black in today's light and not with odd, the decoded
10-bit codes (Y'CbCr decoded to R'G'B' by imagecodecs/libavif) of both files.
"""
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
from analyse import load  # noqa: E402

name, fa, fb = sys.argv[1:4]
idx, rec, meta = load(name)
W = meta['width']
neg = (idx & 0x80000000) != 0
i = (idx & 0x7FFFFFFF).astype(np.int64)
lp, lo = rec[:, 6:9], rec[:, 9:12]
m = neg & (lp == 0).all(1) & ~(lo == 0).all(1)
xs, ys = i[m] % W, i[m] // W
a = imagecodecs.avif_decode(open(fa, 'rb').read())
b = imagecodecs.avif_decode(open(fb, 'rb').read())
print(f'decoded {a.shape} {a.dtype}; {m.sum()} pixels')
nz_a = nz_b = 0
for x, y in zip(xs, ys):
    pa, pb = a[y, x], b[y, x]
    nz_a += int(pa.max() > 0)
    nz_b += int(pb.max() > 0)
print(f'non-black decoded: today {nz_a}, odd {nz_b}; largest decoded code today {max(a[y, x].max() for x, y in zip(xs, ys))}, '
      f'odd {max(b[y, x].max() for x, y in zip(xs, ys))}')
# The open ground in general: decoded black in today's file, not in odd's.
blk = (a.max(axis=2) == 0)
print(f'whole frame: black in today\'s decoded file {blk.mean() * 100:.2f} %; of those, not black in odd\'s: {(blk & (b.max(axis=2) > 0)).sum()}'
      f'; black in odd\'s, not in today\'s: {((b.max(axis=2) == 0) & ~blk).sum()}')

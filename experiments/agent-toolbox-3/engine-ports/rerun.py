"""How far two renders of one program lie apart, and where.   python -B rerun.py <a.tiff> <b.tiff> [<map.npy>]

By blocks of 32 x 32 finished px, on the light of the block (all three colours), so noise and rounding do not count.
With the sheet's map: the blocks where the map changes fast against those where it is flat.
"""
import sys
import numpy as np
import tifffile

a, b = (tifffile.memmap(p, mode='r') for p in sys.argv[1:3])
H, W = (n // 32 * 32 for n in a.shape[:2])


def blocks(m):
    out = np.empty((H // 32, W // 32))
    for y in range(0, H, 32):
        out[y // 32] = np.asarray(m[y:y + 32, :W], 'f8').sum(2).mean(0).reshape(-1, 32).mean(1)
    return out


A, B = blocks(a), blocks(b)
lit = A > np.percentile(A, 60)              # the animal, not the black ground
r = 100 * (B - A)[lit] / A[lit]
print('blocks on the animal: %d; b against a: median %+.2g %%, median size %.2g %%, 95th %.2g %%, 99th %.2g %%, largest %.2g %%'
      % (lit.sum(), np.median(r), np.median(abs(r)), *np.percentile(abs(r), (95, 99)), abs(r).max()))
R = np.where(lit, 100 * (B - A) / np.maximum(A, 1e-9), 0)
for k in np.argsort(-abs(R).ravel())[:6]:
    y, x = divmod(int(k), W // 32)
    print('  master x %d y %d (upright x %d y %d): %+.2g %%, light %.4f' % (x * 32, y * 32, y * 32, 9503 - x * 32, R[y, x], A[y, x]))
if len(sys.argv) > 3:
    last = np.load(sys.argv[3])[0, 0]
    gy, gx = np.gradient(last)
    g = np.hypot(gx, gy)[(np.arange(H // 32) * 2 + 1).clip(0, last.shape[0] - 1)][:, (np.arange(W // 32) * 2 + 1).clip(0, last.shape[1] - 1)]
    fast = g > 1
    print('where the map changes by more than a plane a cell: 95th %.2g %%; elsewhere %.2g %%'
          % (np.percentile(abs(R[lit & fast]), 95), np.percentile(abs(R[lit & ~fast]), 95)))

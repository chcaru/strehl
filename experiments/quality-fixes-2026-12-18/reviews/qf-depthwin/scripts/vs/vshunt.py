"""qf-review-depthwin, the veil prototype's review: hunt the largest visible changes, arm against today.

    python -I vshunt.py <today master> <arm master> [n]

Luma in row bands (memory stays under 1 GB). A display stand-in: v = (luma / W) ** (1 / 2.2), W = today's 99.9th
percentile of luma (one W per picture). Per 32 px tile: the mean of v_arm - v_today and the largest 8 x 8 block mean
change inside it (a line or notch is small; a tile mean hides it). Prints the n tiles with the largest darkening by
block, the n with the largest brightening by block, and the share of tiles whose block change exceeds 0.02 and 0.05
(display units, 1.0 = white).
"""
import sys

import numpy as np
import tifffile

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
tp, ap = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 15
t = tifffile.memmap(tp, mode='r')
a = tifffile.memmap(ap, mode='r')
H, W = t.shape[:2]
sub = np.asarray(t[::8, ::8, :3], np.float32) @ LUMA
white = float(np.percentile(sub, 99.9))
T = 32
ty, tx = H // T, W // T
mean_d = np.zeros((ty, tx), np.float32)
blk_min = np.zeros((ty, tx), np.float32)
blk_max = np.zeros((ty, tx), np.float32)
for i in range(ty):
    y0 = i * T
    lt = np.asarray(t[y0:y0 + T, :tx * T, :3], np.float32) @ LUMA
    la = np.asarray(a[y0:y0 + T, :tx * T, :3], np.float32) @ LUMA
    vt = np.clip(lt / white, 0, None) ** (1 / 2.2)
    va = np.clip(la / white, 0, None) ** (1 / 2.2)
    d = va - vt
    mean_d[i] = d.reshape(T, tx, T).mean(axis=(0, 2))
    b = d.reshape(T // 8, 8, tx * 4, 8).mean(axis=(1, 3)).reshape(T // 8, tx, 4)
    blk_min[i] = b.min(axis=(0, 2))
    blk_max[i] = b.max(axis=(0, 2))
print('%s vs %s: %d x %d, white (p99.9 luma) %.4f' % (tp, ap, W, H, white))
for th in (0.01, 0.02, 0.05):
    print('  tiles with an 8 px block darker by over %.2f: %d, brighter by over %.2f: %d (of %d)'
          % (th, int((blk_min < -th).sum()), th, int((blk_max > th).sum()), ty * tx))
order = np.argsort(blk_min, axis=None)[:n]
print('  largest darkening (tile x, y: block min, tile mean):')
for k in order:
    i, j = divmod(int(k), tx)
    print('    %5d %5d: %+.4f %+.4f' % (j * T, i * T, blk_min[i, j], mean_d[i, j]))
order = np.argsort(-blk_max, axis=None)[:max(5, n // 3)]
print('  largest brightening:')
for k in order:
    i, j = divmod(int(k), tx)
    print('    %5d %5d: %+.4f %+.4f' % (j * T, i * T, blk_max[i, j], mean_d[i, j]))

"""qf-restack: where two linear masters of one capture differ (the gain term on against off): per 64 px block,
the mean |difference| of BT.709 luminance relative to the block's mean level; prints the share of pixels that
differ at all and the top blocks. Control: a master against itself reads 0 everywhere.

    python -I diffplace.py <a master.tiff> <b master.tiff> [top]
"""
import sys

import numpy as np
import tifffile

K = np.array([0.2126, 0.7152, 0.0722], np.float32)
B = 64
a = tifffile.memmap(sys.argv[1])
b = tifffile.memmap(sys.argv[2])
top = int(sys.argv[3]) if len(sys.argv) > 3 else 10
H, W = a.shape[:2]
rows, changed, total = [], 0, 0
for y in range(0, H - B + 1, B):
    sa = np.asarray(a[y:y + B]).astype(np.float32)
    sb = np.asarray(b[y:y + B]).astype(np.float32)
    ne = np.any(sa != sb, axis=-1)
    changed += int(ne.sum())
    total += ne.size
    ya, yb = sa @ K, sb @ K
    for x in range(0, W - B + 1, B):
        d = float(np.abs(ya[:, x:x + B] - yb[:, x:x + B]).mean())
        lv = float(np.abs(ya[:, x:x + B]).mean())
        rows.append((d / max(lv, 1e-4), d, lv, x, y))
rows.sort(reverse=True)
print('%s vs %s: pixels differing %d of %d (%.3f %%)' % (sys.argv[1], sys.argv[2], changed, total,
                                                         100.0 * changed / total))
for r, d, lv, x, y in rows[:top]:
    print('  block (%d,%d) 64 px: mean |dY| %.5f over level %.5f = %.3f' % (x, y, d, lv, r))
lit = sorted((r for r in rows if r[2] > 0.01), key=lambda r: -r[0])
print('lit blocks (level over 0.01), %d; by relative difference:' % len(lit))
for r, d, lv, x, y in lit[:top]:
    print('  block (%d,%d) 64 px: mean |dY| %.5f over level %.5f = %.3f' % (x, y, d, lv, r))
rel = np.array([r[0] for r in lit])
print('lit blocks relative difference: median %.5f, p99 %.5f, max %.5f' % (
    np.median(rel), np.percentile(rel, 99), rel.max()))

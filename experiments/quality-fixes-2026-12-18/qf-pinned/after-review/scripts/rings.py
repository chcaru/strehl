"""qf-pinned: change by distance from the core change (pixels the switch moves by 0.01 of white or more in the
master), for masters and for decoded exports.

    python -I rings.py <off master> <on master> <out.txt> [<off.npy> <on.npy> [<off2.npy> <on2.npy> ...]]

Per ring (0-16, 16-128, 128-256, 256-512, 512-1024, beyond 1024 px): its share of the frame; for the masters the
share of pixels whose largest channel moves by 1e-4 of white or more and by 1e-3 or more, and the luma ratio on/off
p5 / p50 / p95 (luma over 1e-3 only); for each pair of exports the share of pixels moved by 4 codes or more.
Control: the masters against themselves read 0 everywhere (run with the same file twice).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

a = tifffile.memmap(sys.argv[1], mode='r')
b = tifffile.memmap(sys.argv[2], mode='r')
H, W = a.shape[:2]
core = np.zeros((H, W), bool)
d4 = np.zeros((H, W), bool)
d3 = np.zeros((H, W), bool)
ratio = np.full((H, W), np.nan, np.float32)
Y = np.array([0.2126, 0.7152, 0.0722], np.float32)
for y0 in range(0, H, 512):
    A = np.asarray(a[y0:y0 + 512]).astype(np.float32)
    B = np.asarray(b[y0:y0 + 512]).astype(np.float32)
    d = np.abs(B - A).max(2)
    core[y0:y0 + d.shape[0]] = d >= 0.01
    d4[y0:y0 + d.shape[0]] = d >= 1e-4
    d3[y0:y0 + d.shape[0]] = d >= 1e-3
    ya, yb = A @ Y, B @ Y
    r = np.where(ya > 1e-3, yb / np.maximum(ya, 1e-9), np.nan)
    ratio[y0:y0 + d.shape[0]] = r
dist = ndi.distance_transform_edt(~core) if core.any() else np.full((H, W), np.inf)
rings = [(0, 16), (16, 128), (128, 256), (256, 512), (512, 1024), (1024, 1e9)]
pairs = [(sys.argv[i], sys.argv[i + 1]) for i in range(4, len(sys.argv) - 1, 2)]
moved = []
for pa, pb in pairs:
    ea, eb = np.load(pa, mmap_mode='r'), np.load(pb, mmap_mode='r')
    m = np.zeros((H, W), bool)
    for y0 in range(0, H, 512):
        m[y0:y0 + 512] = np.abs(np.asarray(eb[y0:y0 + 512]).astype(np.int32)
                                - np.asarray(ea[y0:y0 + 512]).astype(np.int32)).max(2) >= 4
    moved.append(m)
lines = ['# core: %d px moved by 0.01 of white or more; rings by distance from the core' % core.sum(),
         '# ring px | share of frame | master moved >=1e-4 | >=1e-3 | luma on/off p5 p50 p95 | '
         + ' | '.join('export >=4 codes: %s vs %s' % p for p in pairs)]
for lo, hi in rings:
    r = (dist >= lo) & (dist < hi) if lo > 0 else (dist < hi)
    n = r.sum()
    if n == 0:
        continue
    q = ratio[r]
    q = q[~np.isnan(q)]
    pct = np.percentile(q, [5, 50, 95]) if q.size else [np.nan] * 3
    row = '%s-%s | %.2f %% | %.4f %% | %.4f %% | %.4f %.4f %.4f' % (
        lo, int(hi) if hi < 1e9 else 'inf', 100 * n / (H * W), 100 * d4[r].mean(), 100 * d3[r].mean(), *pct)
    row += ''.join(' | %.3f %%' % (100 * m[r].mean()) for m in moved)
    lines.append(row)
open(sys.argv[3], 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))

"""qf-review-depthwin (veil-seam check): the engine's depth map across the veil's rows.

    python -I vsdepth.py <result.depth.tif> [row0 row1 edge_x]

Master px in, 16 master px per cell. Prints, per cell column from 256 px left of the edge to 128 px right, the
median focus index and the share of cells with contrast 0 (filled from neighbours) over the rows; then the eye's
interior (96..512 px left of the edge) and the band (8..48 px left).
"""
import sys

import numpy as np
import tifffile

d = tifffile.imread(sys.argv[1])
z, c = d[0], d[1]
r0, r1, ex = (int(v) for v in sys.argv[2:5]) if len(sys.argv) > 4 else (4100, 4250, 751)
rs = slice(r0 // 16, (r1 + 15) // 16)
print('depth map %s, cells %s, rows %d..%d (cells %d..%d), edge x %d (cell %.1f)'
      % (sys.argv[1], z.shape, r0, r1, rs.start, rs.stop, ex, ex / 16))
for cx in range((ex - 256) // 16, (ex + 128) // 16 + 1):
    col = z[rs, cx]
    filled = float((c[rs, cx] == 0).mean())
    print('  x %5d..%5d (%+5d px): focus median %5.1f p10 %5.1f p90 %5.1f, filled %.2f'
          % (cx * 16, cx * 16 + 15, cx * 16 + 8 - ex, np.median(col), np.percentile(col, 10),
             np.percentile(col, 90), filled))
for name, lo, hi in (('eye interior 96..512 px', 512, 96), ('band 8..48 px', 48, 8)):
    a = z[rs, (ex - lo) // 16:(ex - hi) // 16]
    cc = c[rs, (ex - lo) // 16:(ex - hi) // 16]
    print('%s: median %.1f p10 %.1f p90 %.1f; filled %.2f; median of unfilled %.1f'
          % (name, np.median(a), np.percentile(a, 10), np.percentile(a, 90), float((cc == 0).mean()),
             float(np.median(a[cc > 0])) if (cc > 0).any() else float('nan')))

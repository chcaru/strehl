"""qf-review-fusion: the render's depth map (strehl-depth-map-v1) over boxes in master px.

    python -I depthat.py <result.depth.tif> <name>=x,y,w,h [...]

Page 0 is the focus as a fractional index into the planes, page 1 the peak's contrast (0 where filled from
neighbours). A cell is 8 plane px = 16 master px. Per box: the focus index's quantiles over cells with a measured
peak (contrast over 0), and the share filled.
"""
import sys

import numpy as np
import tifffile

t = tifffile.TiffFile(sys.argv[1])
focus, contrast = t.pages[0].asarray(), t.pages[1].asarray()
for spec in sys.argv[2:]:
    name, v = spec.split('=')
    x, y, w, h = (int(a) for a in v.split(','))
    sl = (slice(y // 16, -(-(y + h) // 16)), slice(x // 16, -(-(x + w) // 16)))
    f, c = focus[sl], contrast[sl]
    ok = c > 0
    q = np.percentile(f[ok], [10, 25, 50, 75, 90]) if ok.any() else [np.nan] * 5
    print('%-8s (%d,%d %dx%d): cells %d, measured %d; focus index p10 %.1f p25 %.1f p50 %.1f p75 %.1f p90 %.1f; '
          'median contrast %.3g' % (name, x, y, w, h, f.size, ok.sum(), *q, np.median(c[ok]) if ok.any() else 0))

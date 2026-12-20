"""qf-depthwin: summary of a render's depth map (strehl-depth-map-v1).

    python -I mapstats.py <result.depth.tif> [x,y,w,h master px ...]
"""
import sys

import numpy as np
import tifffile

t = tifffile.TiffFile(sys.argv[1])
d, c = t.pages[0].asarray(), t.pages[1].asarray()
print('cells', d.shape, 'focus range %.1f..%.1f' % (d.min(), d.max()))
ok = c > 0
print('measured share %.3f' % ok.mean())
q = np.percentile(c[ok], [1, 5, 10, 25, 50, 75, 90, 99])
print('contrast quantiles (measured) 1 5 10 25 50 75 90 99:', ' '.join('%.3g' % v for v in q))
for lo in (1, 2, 3, 5, 8, 12, 20):
    print('  share of all cells with contrast >= %g: %.3f' % (lo, (c >= lo).mean()))
# local spread of the focus over 3x3 cells among measured cells
from scipy import ndimage as ndi
fmax = ndi.maximum_filter(np.where(ok, d, -1e9), 3)
fmin = ndi.minimum_filter(np.where(ok, d, 1e9), 3)
spread = np.where(ok, fmax - fmin, np.nan)
print('3x3 spread quantiles (measured) 25 50 75 90 99:',
      ' '.join('%.2f' % v for v in np.nanpercentile(spread, [25, 50, 75, 90, 99])))
for spec in sys.argv[2:]:
    x, y, w, h = (int(a) for a in spec.split(','))
    sl = (slice(y // 16, -(-(y + h) // 16)), slice(x // 16, -(-(x + w) // 16)))
    print(spec, 'focus', np.round(d[sl], 1).tolist()[:3], '\n  contrast', np.round(c[sl], 1).tolist()[:3])

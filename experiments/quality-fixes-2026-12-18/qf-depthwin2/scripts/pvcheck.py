"""qf-depthwin2: the preview's dump against the plain render's depth map (a check of the dump, not a mask input).

    python -I pvcheck.py <preview dir> <render dir>

Prints: cells where both have a peak; |preview focus - render focus| p50/p90/p99 over cells with render contrast
>= 5; the preview's contrast against the render's (median ratio); the luma's scale: the p99.9 and max of the
preview frames' largest luma, and the share of cells whose largest luma reaches 1 (white) in some preview frame.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

pv, rd = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
pj = json.loads((pv / 'preview.json').read_text())
cw, ch = pj['cells']
d, c = np.fromfile(pv / 'depth.bin', '<f4').reshape(2, ch, cw)
t = tifffile.TiffFile(rd / 'result.depth.tif')
fd, fc = t.pages[0].asarray(), t.pages[1].asarray()
print('preview cells %d x %d; render depth pages %s' % (cw, ch, fd.shape))
assert fd.shape == (ch, cw)
both = (c > 0) & (fc >= 5)
err = np.abs(d - fd)[both]
print('cells with a preview peak and render contrast >= 5: %d (%.3f of cells)' % (both.sum(), both.mean()))
print('|preview - render| focus (frames): p50 %.2f p90 %.2f p99 %.2f; under 4: %.3f' % (
    *np.percentile(err, [50, 90, 99]), (err < 4).mean()))
print('contrast preview / render (median over those cells): %.3f' % np.median(c[both] / fc[both]))
n = len(pj['recorded'])
lum = np.fromfile(pv / 'luma.bin', '<f4').reshape(n, 2, ch, cw)
mx = lum[:, 1]
print('largest luma: p99.9 %.3f max %.3f; cells reaching 1 in some frame %.4f, 2: %.4f; mean page p50 %.4f' % (
    np.nanpercentile(mx, 99.9), np.nanmax(mx), (mx >= 1).any(0).mean(), (mx >= 2).any(0).mean(),
    np.nanmedian(lum[:, 0])))

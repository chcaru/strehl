"""qf-review-depthwin: the veil in absolute linear units, to rule out a black-level or exposure difference between
renders (the profile's excess is a ratio to the eye's own level).

    python -I veilabs.py <master.tiff>@<edge x>,<dy> [...]

Rows 4100..4250 (+dy), luma (BT.709). Means over columns relative to the given edge column: the eye's baseline
(-150..-100), the veil band (-32..-16), near (-8..-4), and the bright side (+8..+20). Also the frame's 0.1st luma
percentile (a black-level check).
"""
import sys

import numpy as np
import tifffile

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
for spec in sys.argv[1:]:
    path, rest = spec.rsplit('@', 1)
    ex, dy = (int(v) for v in rest.split(','))
    m = tifffile.memmap(path, mode='r')
    a = np.asarray(m[4100 + dy:4250 + dy, ex - 160:ex + 30, :3], dtype=np.float32) @ LUMA
    def band(lo, hi):
        return float(a[:, 160 + lo:160 + hi].mean())
    sub = np.asarray(m[::16, ::16, :3], dtype=np.float32) @ LUMA
    b = band(-150, -100)
    v = band(-32, -16)
    print('%s edge %d dy %+d: eye %.5f, veil band %.5f (excess %.5f, ratio %.3f), near %.5f, bright side %.5f; frame '
          'p0.1 luma %.5f' % (path, ex, dy, b, v, v - b, v / b - 1, band(-8, -4), band(8, 20),
                              float(np.percentile(sub, 0.1))))

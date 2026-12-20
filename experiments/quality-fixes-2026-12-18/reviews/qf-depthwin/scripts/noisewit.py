"""qf-review-depthwin: line 11's smooth tiles whose finest band rises over 2, read against a single in-focus plane.

    python -I noisewit.py <audit tiles.npz> <depth.tif> <plane index> <today> <arm> <plane master> [tolerance]

For every tile of the smoothest lit tenth (audit.py's definition) whose band-1 ratio arm / today is over 2 and whose
median depth (the render's depth map, cells of 16 master px) lies within `tolerance` (default 3) of the plane: the
finest band-pass rms (sigma 0.7 to 1.4, luma) in today, the arm and the plane registered per tile (phase
correlation over 512 px). The plane's rms tells whether the arm's added fine structure is present in focus.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-depthwin/scripts')
from witness import shift, read, LUMA  # noqa: E402

T = 64
z = np.load(sys.argv[1])
dt = tifffile.TiffFile(sys.argv[2])
focus, contrast = dt.pages[0].asarray(), dt.pages[1].asarray()
k = float(sys.argv[3])
mt, ma, mp = (tifffile.memmap(p, mode='r') for p in sys.argv[4:7])
tol = float(sys.argv[7]) if len(sys.argv) > 7 else 3.0
mt_, b1t, b1a = z['mt'], z['b1t'], z['b1a']
lit = mt_ > 0.01
rel = np.where(lit, b1t / np.maximum(mt_, 1e-9), np.inf)
smooth = lit & (rel <= np.percentile(rel[lit], 10))
r1 = b1a / np.maximum(b1t, 1e-12)
rows = []
for ty, tx in zip(*np.nonzero(smooth & (r1 > 2))):
    f = focus[ty * 4:ty * 4 + 4, tx * 4:tx * 4 + 4]
    c = contrast[ty * 4:ty * 4 + 4, tx * 4:tx * 4 + 4]
    if not (c > 0).any():
        continue
    d = float(np.median(f[c > 0]))
    if abs(d - k) > tol:
        continue
    x, y = tx * T, ty * T
    dx, dy, pk = shift(mt, mp, x + T // 2, y + T // 2)
    v = []
    for m, ox, oy in ((mt, 0, 0), (ma, 0, 0), (mp, dx, dy)):
        yy = read(m, x + ox - 8, y + oy - 8, T + 16, T + 16) @ LUMA
        b = (ndi.gaussian_filter(yy, 0.7) - ndi.gaussian_filter(yy, 1.4))[8:-8, 8:-8]
        v.append(np.sqrt((b ** 2).mean()))
    rows.append((x, y, d, r1[ty, tx], v[0], v[1], v[2], pk))
print('plane %g, tolerance %g: %d smooth tiles over 2 at this depth' % (k, tol, len(rows)))
for x, y, d, r, a, b, c, pk in rows:
    print('  (%d, %d) depth %.1f ratio %.2f: band-1 rms today %.5f arm %.5f plane %.5f (plane / arm %.2f; reg peak '
          '%.2f)' % (x, y, d, r, a, b, c, c / b, pk))
if rows:
    arr = np.array(rows)
    print('  median plane / arm %.2f, median plane / today %.2f' % (np.median(arr[:, 6] / arr[:, 5]),
                                                                    np.median(arr[:, 6] / arr[:, 4])))

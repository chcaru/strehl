"""Connected regions of lift's change against off in the master: how large each flame is.

  python -I blobs.py <off.tiff> <lift.tiff> <out.txt> [tol]

Changed: any channel moves by more than tol (default 0.01 of white). 8-connected regions. Prints the size
distribution (pixels of the 9504 x 6336 master) and the share of changed pixels in regions under each size.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage

off_p, lift_p, out_p = sys.argv[1:4]
tol = float(sys.argv[4]) if len(sys.argv) > 4 else 0.01
O = tifffile.memmap(off_p)
L = tifffile.memmap(lift_p)
H, W = O.shape[:2]
mask = np.zeros((H, W), bool)
for y0 in range(0, H, 256):
    y1 = min(H, y0 + 256)
    mask[y0:y1] = np.abs(np.asarray(L[y0:y1], np.float32) - np.asarray(O[y0:y1], np.float32)).max(2) > tol
lab, n = ndimage.label(mask, structure=np.ones((3, 3), bool))
sizes = np.bincount(lab.ravel())[1:]
objs = ndimage.find_objects(lab)
out = ['off %s\nlift %s\ntol %g\nchanged pixels %d in %d regions (8-connected)' % (
    off_p, lift_p, tol, int(mask.sum()), n)]
for lim in (4, 16, 64, 256, 1024, 4096, 16384):
    sel = sizes < lim
    out.append('regions under %6d px: %6d (%5.1f %% of regions), %5.1f %% of changed pixels' % (
        lim, int(sel.sum()), 100 * sel.mean(), 100 * sizes[sel].sum() / max(1, sizes.sum())))
order = np.argsort(-sizes)
out.append('largest 15 regions (pixels, bounding box x0 y0 w h):')
for i in order[:15]:
    s = objs[i]
    out.append('  %7d  %5d %5d %4d %4d' % (sizes[i], s[1].start, s[0].start, s[1].stop - s[1].start,
                                            s[0].stop - s[0].start))
mid = order[(sizes[order] >= 64) & (sizes[order] < 256)][:10] if n else []
out.append('ten regions of 64..255 px (pixels, x0 y0 w h):')
for i in mid:
    s = objs[i]
    out.append('  %7d  %5d %5d %4d %4d' % (sizes[i], s[1].start, s[0].start, s[1].stop - s[1].start,
                                            s[0].stop - s[0].start))
open(out_p, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out))

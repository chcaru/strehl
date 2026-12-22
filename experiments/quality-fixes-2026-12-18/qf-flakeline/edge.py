"""python edge.py master... : false light at the very edge of the same band (rows 4736 to 4928, x 5300 to 5400), where knob.py's mask (raws under 0.3) stops.
Every px whose short raws stay under LIM in all planes 94 to 100 (2 px blur, 5 px maximum); counts px over that maximum by 0.05 of the pin, 1 px blur on the master."""
import sys, pathlib, numpy as np, tifffile
from scipy import ndimage as ndi
from raws2 import Raws
from prof import C
r = Raws('raws-ggs.npz'); x0, y0, w, h = 5290, 4736, 110, 192
hi = np.max([ndi.maximum_filter(ndi.gaussian_filter(r.gather('D', 'short', p, x0, y0, w, h)[0][..., 1], 2), 5) for p in (94, 96, 98, 100)], 0)
for q in sys.argv[1:]:
    g = ndi.gaussian_filter((np.asarray(tifffile.memmap(q, mode='r')[y0:y0+h, x0:x0+w]).astype(float) @ C.T)[..., 1], 1); o = []
    for lo, lim in ((0, .1), (.1, .3), (.3, .6)):
        m = (hi >= lo) & (hi < lim); f = m & (g > hi + .05); o.append('%.1f-%.1f: %4d of %5d px, sum %6.1f' % (lo, lim, f.sum(), m.sum(), (g - hi)[f].sum()))
    print('  %-12s' % pathlib.Path(q).parent.name, '; '.join(o))

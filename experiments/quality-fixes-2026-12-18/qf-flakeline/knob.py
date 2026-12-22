"""python knob.py master... : light on the dark side of the green-gold scarab's band, 5240 <= x < 5345, 4736 <= y < 4928, against the short raws at plane 98 and over all planes.
Low threshold: over the largest of the raw planes 94 to 100 (2 px blur, 5 px maximum) by 0.03 of the pin and 1.5 x."""
import sys, pathlib, numpy as np, tifffile
from scipy import ndimage as ndi
from raws2 import Raws
from prof import C
r = Raws('raws-ggs.npz'); x0, y0 = 5264, 4736
f = lambda a: ndi.gaussian_filter(a, 2)
hi = np.max([ndi.maximum_filter(f(r.gather('D', 'base', p, x0, y0, 192, 192)[0][..., 1]), 5) for p in (94, 96, 98, 100)], 0); m0 = hi < .3; m0[:, 110:] = False
print('dark px', m0.sum())
for q in sys.argv[1:]:
    g = f((np.asarray(tifffile.memmap(q, mode='r')[y0:y0+192, x0:x0+192]).astype(float) @ C.T)[..., 1]); m = m0 & (g > hi + .03) & (g > 1.5 * hi); l, c = ndi.label(m)
    print('  %-12s false light %4d px, sum %6.2f, brightest %.3f, patches over 30 px: %s' % (pathlib.Path(q).parent.name, m.sum(), (g - hi)[m].sum(), g[m].max() if m.any() else 0, sorted((int(v) for v in ndi.sum(m, l, range(1, c + 1)) if v > 30), reverse=True)))

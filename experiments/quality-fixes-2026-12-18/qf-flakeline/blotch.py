"""False light on the dark side of a bright band: python blotch.py raws.npz name:x:y:plane master...   192 px round (x, y). Dark px: camera green of the short raws (1.5 px blur) at the
band's own plane under 0.5 of the pin. Printed: px where the master is over that raw by more than 0.15 of the pin and 1.5 x (false light), their summed excess, the largest patch."""
import sys, pathlib, numpy as np, tifffile
from scipy import ndimage as ndi
from raws2 import Raws
from prof import C
r = Raws(sys.argv[1]); n, x, y, p = sys.argv[2].split(':'); x0, y0 = int(x) - 96, int(y) - 96
w = ndi.gaussian_filter(r.gather(n, 'short', int(p), x0, y0, 192, 192)[0][..., 1], 1.5); hi = ndi.maximum_filter(w, 5)
print(n, 'plane', p, 'dark px', (hi < .5).sum())
for f in sys.argv[3:]:
    g = ndi.gaussian_filter((np.asarray(tifffile.memmap(f, mode='r')[y0:y0+192, x0:x0+192]).astype(float) @ C.T)[..., 1], 1.5)
    m = (hi < .5) & (g > hi + .15) & (g > 1.5 * hi); l, c = ndi.label(m)
    print('  %-12s false light on %5d px, sum %7.1f, largest patch %5d px; light on all dark px over the raws %.3f' % (pathlib.Path(f).parent.name, m.sum(), (g - w)[m].sum(), max(ndi.sum(m, l, range(1, c + 1)), default=0) if c else 0, g[hi < .5].sum() / w[hi < .5].sum()))

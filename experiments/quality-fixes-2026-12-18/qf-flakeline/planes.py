"""python planes.py raws.npz NAME x y size master... : one patch, plane by plane, camera green over the pin.
light 6 s, light short, peak 6 s sample in the 8 px window (0.75 starts the replacement), fine detail of the short raws (sd of light less a 1.5 px blur, over the light)."""
import sys, pathlib, numpy as np, tifffile
from scipy import ndimage as ndi
from raws2 import Raws
from prof import C
f, n, x, y, s = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); r = Raws(f); pad = 8; x0, y0, w = x - s // 2 - pad, y - s // 2 - pad, s + 2 * pad; k = slice(pad, pad + s)
print(n, x, y, 'size', s, 'ratio %.1f' % r.ratio())
for q in sys.argv[6:]:
    g = (np.asarray(tifffile.memmap(q, mode='r')[y0+pad:y0+pad+s, x0+pad:x0+pad+s]).astype(float) @ C.T)[..., 1]; print('  master %-12s light %.3f' % (pathlib.Path(q).parent.name, g.mean()))
for p in r.planes(n):
    b, top = r.gather(n, 'base', p, x0, y0, w, w); q, _ = r.gather(n, 'short', p, x0, y0, w, w); b, q = b[..., 1], q[..., 1]
    pk = ndi.maximum_filter(top, 9)[k, k]; d = lambda a: (a - ndi.gaussian_filter(a, 1.5))[k, k].std() / max(a[k, k].mean(), 1e-6)
    print('  plane %3d  6 s %.3f  short %.3f  window peak %.2f..%.2f  replaced %3.0f %%  detail 6 s %.3f short %.3f' % (p, b[k, k].mean(), q[k, k].mean(), pk.min(), pk.max(), 100 * (pk > .75).mean(), d(b), d(q)))

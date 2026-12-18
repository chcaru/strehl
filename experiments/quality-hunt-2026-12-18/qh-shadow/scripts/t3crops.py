"""Lane qh-shadow, test 3: the finished master beside single planes at a depth edge, one fixed display transform.

    python t3crops.py <out png> <y,x,size> <lift> <name=master[@regy,regx]> ...

Each master after the first is registered onto the first by phase correlation of luminance on the crop itself
(or, with @regy,regx, on a 256 px block at that place: use a block where that plane is sharp), integer plus
Fourier-shifted fraction. Transform: (v - 0.00025) / (1.1539 - 0.00025) x lift, sRGB curve (the close-up's tone
points from its render log), identical for every panel. Prints each panel's mean level in 8 px bands from the
crop's left edge, for a profile.
"""
import sys

import numpy as np

import shadow as S

outp = sys.argv[1]
y, x, s = (int(v) for v in sys.argv[2].split(','))
lift = float(sys.argv[3])
specs = sys.argv[4:]
ref = None
panels = []
for sp in specs:
    name, rest = sp.split('=', 1)
    if '@' in rest:
        path, rp = rest.split('@')
        ry, rx = (int(v) for v in rp.split(','))
    else:
        path, ry, rx = rest, y, x
    m = S.master(path)
    if ref is None:
        ref = m
        c = S.crop(m, y, x, s)
    else:
        a = S.lum(S.crop(ref, ry, rx, 256))
        b = S.lum(S.crop(m, ry, rx, 256))
        dy, dx = S.phase_corr(a, b, up=10)
        iy, ix = int(np.floor(dy)), int(np.floor(dx))
        P = 16
        raw = S.crop(m, y - iy - P, x - ix - P, s + 2 * P)
        c = np.stack([S.fshift(raw[..., k], dy - iy, dx - ix) for k in range(3)], -1)[P:P + s, P:P + s]
        print(name, 'shift', round(dy, 2), round(dx, 2))
    panels.append(S.lin_view(c, 0.00025, 1.1539, lift))
    print(name, 'green by 8 px column bands:', ' '.join('%.4f' % c[:, i:i + 8, 1].mean() for i in range(0, s, 8)))
S.save_png(S.row(panels), outp)
print(outp)

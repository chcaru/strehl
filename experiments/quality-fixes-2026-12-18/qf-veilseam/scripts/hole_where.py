"""qf-veilseam: where the holes in the HDR exports lie (the plain form and the cured form against today).

    python -I hole_where.py <today HDR avif> <cured-plain HDR avif> <cured HDR avif>
Rule as pairs.py: luminance under half of today's where today's is above its 20th percentile, rows 3990..4400,
columns 300..900. Per component: size, centre (master px), distance from the eye/bright edge of its row (negative:
in the eye), today's and the arm's mean luminance there (nits), today's peak within 8 px.
"""
import sys

import imagecodecs
import numpy as np
from scipy import ndimage as ndi

M1, M2 = 2610 / 16384, 2523 / 4096 * 128
C1, C2, C3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32


def lum(codes):
    e = np.clip(codes.astype(np.float64) / 1023.0, 0, 1)
    p = e ** (1 / M2)
    n = 10000.0 * (np.maximum(p - C1, 0.0) / (C2 - C3 * p)) ** (1 / M1)
    return 0.2627 * n[..., 0] + 0.6780 * n[..., 1] + 0.0593 * n[..., 2]


y0, y1, x0, x1 = 3990, 4400, 300, 900
L = [lum(imagecodecs.avif_decode(open(p, 'rb').read())[y0:y1, x0:x1]) for p in sys.argv[1:4]]
t = L[0]
p20 = np.percentile(t, 20)
for name, a in (('cured-plain', L[1]), ('cured', L[2])):
    vm = (a < 0.5 * t) & (t > p20)
    lbl, k = ndi.label(vm, np.ones((3, 3)))
    for i in range(1, k + 1):
        m = lbl == i
        cy, cx = ndi.center_of_mass(m)
        yy, xx = int(cy), int(cx)
        print('%-12s component %d px at (%d, %d); today %.3f nits, arm %.3f nits; today peak within 8 px %.2f' % (
            name, int(m.sum()), xx + x0, yy + y0, float(t[m].mean()), float(a[m].mean()),
            float(t[max(yy - 8, 0):yy + 9, max(xx - 8, 0):xx + 9].max())))

"""Do all four shots hold the grain?   python -B shots.py
Correlation of the fine band (kept.py's) of each shot of the best plane with shot 1 of the plane beside it, on the calm pixels round the place."""
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter

from raws import C, W, PLACES, Stack  # noqa: F401
from sheet import FULL, green, mosaic, to_master


def band(v):
    lo = gaussian_filter(v, 3)
    return (gaussian_filter(v, .8) - lo) / np.maximum(lo, 1e-6)


H = 36
for a, t in (('cy', {'P1': 114, 'P2': 116, 'P3': 113, 'F2': 113}), ('be', {'P1': 84, 'P2': 96, 'F1': 100, 'F2': 86, 'F4': 100})):
    S = Stack(a)
    for place, i in t.items():
        def shot(j, m):
            v, x0, y0 = mosaic(S, a, j, m, place)
            ox, oy = (0, 0) if m == 1 else S.G[j]['members'][m - 2]['offset']
            return to_master(S, j, green(v, x0, y0), x0 - ox, y0 - oy, PLACES[a][place], H).astype(np.float64) / FULL
        ref = shot(i + 1, 1)
        lo = gaussian_filter(ref, 3)
        m = np.zeros(ref.shape, bool)
        m[12:-12, 12:-12] = True
        m &= ~binary_dilation(lo > 2 * np.median(lo[m]), iterations=4)
        r = band(ref)[m]
        print(a, place, 'plane', i, 'shots 1 to 4:', ' '.join('%.2f' % np.corrcoef(band(shot(i, k))[m], r)[0, 1] for k in (1, 2, 3, 4)))

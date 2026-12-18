"""Ground level of an exported HDR AVIF: pixels at more than 60 px from anything over 1 nit (the far ground).
python -I ground.py <a.avif>...  Prints share of image that is far ground, the share of it at code 0 in all three
channels, its mean nits (Rec.2020 Y), p99 nits, and the mean code per channel. Control: --control."""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from atlas import pq_to_rel, load_avif, Y2020, REF_NITS  # noqa: E402


def measure(code):
    f = 4  # work at 1/4 scale for the distance (60 px = 15 cells), full scale for the values
    lin = pq_to_rel(code)
    y = lin @ Y2020
    small = y[: y.shape[0] // f * f, : y.shape[1] // f * f].reshape(y.shape[0] // f, f, y.shape[1] // f, f).max(axis=(1, 3))
    far_small = ndi.distance_transform_edt(small <= 1.0 / REF_NITS) > 15
    far = np.zeros(y.shape, bool)
    far[: far_small.shape[0] * f, : far_small.shape[1] * f] = far_small.repeat(f, 0).repeat(f, 1)
    g = code[far]
    yn = y[far] * REF_NITS
    return far.mean(), (g.max(axis=1) == 0).mean(), yn.mean(), np.percentile(yn, 99), g.mean(axis=0)


if sys.argv[1] == '--control':
    c = np.zeros((800, 800, 3), np.uint16)
    c[300:500, 300:500] = 500
    print('control keyed:', measure(c))
    c2 = c.copy()
    c2[:200] = 60
    print('control lifted top band to code 60:', measure(c2))
    sys.exit()
for p in sys.argv[1:]:
    fr, zero, mean, p99, cm = measure(load_avif(p))
    print('%-45s far-ground %.2f of image; all-zero %.4f; mean %.4f nits; p99 %.4f nits; mean code R %.1f G %.1f B %.1f'
          % (pathlib.Path(p).name, fr, zero, mean, p99, *cm), flush=True)

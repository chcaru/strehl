"""Lane qf-veil: show the hair measure of compare.py can fail before trusting it.

    python -I hair_control.py <master> <controls.json>

For every hair window: the measure of the window against itself (placebo, must read 1.000), against the same window
blurred by a Gaussian of sigma 1 and 2 master px (a hair losing contrast: must read clearly under 1), and against the
window with its fine band halved (the DoG component scaled by 0.5).
"""
import json
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

Y = np.array([0.2126, 0.7152, 0.0722])
m = tifffile.memmap(sys.argv[1])
ctl = json.load(open(sys.argv[2]))


def measure(L):
    dog = gaussian_filter(L, 1) - gaussian_filter(L, 4)
    return dog.std() / L.mean(), np.percentile(L, 99) - np.median(L)


for h in ctl['hairs']:
    x, y, s = h['x'], h['y'], h['s']
    L = np.asarray(m[y - 16:y + s + 16, x - 16:x + s + 16, :3], np.float64) @ Y
    crop = (slice(16, 16 + s), slice(16, 16 + s))
    b0, r0 = measure(L[crop])
    out = [h['name']]
    for lab, A in (('placebo', L), ('blur1', gaussian_filter(L, 1)), ('blur2', gaussian_filter(L, 2)),
                   ('fine-half', L - 0.5 * (L - gaussian_filter(L, 2)))):
        b, r = measure(A[crop])
        out.append('%s %.3f/%.3f' % (lab, b / b0, r / r0))
    print('  '.join(out))

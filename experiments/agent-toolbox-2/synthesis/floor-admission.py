"""Would the admission line of ballot.py have refused the contrast floor on the animals it harms?   python -B floor-admission.py <g-*.txt of the kernels note's guard ...>

One line a block: x y, rms to the sharp plane today and with the floor, ..., mean light, distance, contrast of the sharp plane. Right today: the half of the blocks with the smallest error over
light. Admission (as in ballot.py): the error there does not rise by over a tenth of itself."""
import sys

import numpy as np

for p in sys.argv[1:]:
    r = np.loadtxt(p)
    a, b, light = r[:, 2], r[:, 3], np.maximum(r[:, 6], 1)
    q = a / light
    held = q <= np.median(q)
    up = b[held].sum() / a[held].sum()
    print('%-14s %5d blocks | right today: error times %.3f, %s | everywhere: %+.0f DN x blocks | the rest: %+.0f' % (
        p.replace('\\', '/').split('/')[-1], len(r), up, 'stands ' if up <= 1.1 else 'REFUSED', (a - b).sum(), (a - b)[~held].sum()))

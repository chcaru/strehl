"""Ground level in the four 256 px corner blocks of an HDR export, as the review's ground-exports.py measures it
(mean luminance in nits, Rec.2020 PQ, and the share of all-zero pixels), from a decoded .npy of PQ codes.

    python -I corners.py <a.npy> [...]       python -I corners.py --control

A corner that holds subject reads high; the lowest corner is the ground's level. Control: a keyed file reads
0.000 nits and 1.00 zero (the owner's keyed green scarab HDR-2); a lifted block reads its planted level.
Fooled by: subject or its glow in a corner (reads high), and a key that zeroes only the corners.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv import pq_to_rel  # noqa: E402

Y2020 = np.array([0.2627, 0.6780, 0.0593])


def corners(a):
    H, W = a.shape[:2]
    out = []
    for (y, x) in ((0, 0), (0, W - 256), (H - 256, 0), (H - 256, W - 256)):
        b = np.asarray(a[y:y + 256, x:x + 256])
        nits = (pq_to_rel(b) @ Y2020) * 203
        out.append((float(nits.mean()), float((b.max(-1) == 0).mean())))
    return out


if sys.argv[1] == '--control':
    z = np.zeros((1024, 1024, 3), np.uint16)
    print('control keyed (all zero):', corners(z))
    lifted = z.copy()
    lifted[:] = 60  # PQ code 60 of 1023
    print('control lifted to code 60:', ['%.4f nits %.2f zero' % c for c in corners(lifted)])
    sys.exit()
for p in sys.argv[1:]:
    c = corners(np.load(p, mmap_mode='r'))
    print('%s corners TL/TR/BL/BR: %s' % (pathlib.Path(p).name, ' | '.join('%.4f nits %.2f zero' % x for x in c)),
          flush=True)

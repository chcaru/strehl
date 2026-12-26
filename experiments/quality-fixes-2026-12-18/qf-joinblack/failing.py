"""An input that must fail each of the lines B to E, and does it.
    python -B failing.py <name> <plane>            whole plane, from the strips of join.py (B, C, D)
    python -B failing.py place <folder> <plane>    a place (E)"""
import contextlib
import io
import sys

import numpy as np

if sys.argv[1] == 'place':
    from ways import Plane, final
    P = Plane(sys.argv[2], int(sys.argv[3]))
    calm = P.weight() == 0
    mend = final(P)
    P.weight = lambda *a, **k: np.ones(P.today.shape)
    told = final(P)
    print('E  sites that the short exposure does not touch: %d; changed by the mend %d; by the mend told to act everywhere %d' % (
        calm.sum(), (mend != P.alone)[calm].sum(), (told != P.alone)[calm].sum()))
    sys.exit()

with contextlib.redirect_stdout(io.StringIO()):
    import lines as L
from scipy import ndimage

green, bare = L.colour('off', 1), L.colour('off', 1, 'base')
low = areas = 0
for k, box in enumerate(L.boxes, 1):
    if L.size[k] < 4:
        continue
    box = tuple(slice(max(s.start - 2, 0), s.stop + 2) for s in box)
    at = ndimage.binary_dilation(L.seen[box] == k, np.ones((3, 3)), 2)
    x, y = green[box][at], bare[box][at]
    low += y.max() < .99 * x.max()
    areas += abs((y > x.max() / 2).sum() / (x > x.max() / 2).sum() - 1) > .02
print('B  the plane without its short exposure: peak under 0.99 on %d of %d glints, area off by more than 2 %% on %d' % (low, (L.size[1:] >= 4).sum(), areas))
far = kept = calm = same = 0
for p in range(L.N):
    near, a, b, m = L.strips('off', 'near', p, 'u1'), L.strips('off', 'joined', p), L.strips('off', 'base', p), L.strips('long', 'joined', p)
    c = np.where(a != b, np.roll(a, 1, 1), a)                       # the short exposure's light from one photosite of the colour to the side
    far += (near % 2 == 0).sum()
    kept += ((a == c) & (near % 2 == 0)).sum()
    calm += (a == b).sum()
    same += ((m == a) & (a == b)).sum()
print('C  the short exposure moved by one photosite: %.4f %% the same bits further than 4 px from a clipped one (bound 99.9)' % (100 * kept / far))
print('E  of %d sites where today\'s plane is the long exposure\'s own, the mend leaves %.5f %%' % (calm, 100 * same / calm))
b[7, 7] += 1
print('D  one value changed by hand: the same bytes', bool(np.array_equal(b, L.strips('long', 'base', L.N - 1))))

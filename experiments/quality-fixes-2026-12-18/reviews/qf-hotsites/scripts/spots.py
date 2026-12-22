"""Question 5a. Isolated dots on the black ground of the finished picture: which go, which stay, which get brighter with the switch on?

    python -B spots.py <off avif> <on avif> <off master> <on master> <pict json> [<label> <off avif> <on avif> ...]

A dot is a connected patch over 0.05 nits on the open ground (the unset arm's 65 px mean under 0.02 nits, 40 px from anything else).
The masters say whether the dot itself changed or only the key's treatment of it. The blind test found the question: two of
its answers were wrong because a dot was brighter with the switch ON."""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

import finish

A, B = finish.load(sys.argv[1]).max(-1), finish.load(sys.argv[2]).max(-1)
M = [1000 * tifffile.imread(p)[..., :3].max(-1).astype(np.float32) for p in sys.argv[3:5]]
ground = ndi.binary_erosion(ndi.uniform_filter(A, 65) < .02, iterations=40) & ndi.binary_erosion(ndi.uniform_filter(B, 65) < .02, iterations=40)
print('open ground in both arms %d px; not black: off %d, on %d' % (ground.sum(), (A[ground] > 0).sum(), (B[ground] > 0).sum()))
lab, n = ndi.label(ndi.binary_dilation((np.maximum(A, B) > .05) & ground, iterations=2))
i = np.arange(1, n + 1)
a, b, ma, mb = (ndi.maximum(v, lab, i) for v in (A, B, *M))
pos = ndi.maximum_position(np.maximum(A, B), lab, i)
sa, sb = ndi.sum_labels(A, lab, i), ndi.sum_labels(B, lab, i)
print('dots %d | seen with it off %d, on %d' % (n, (a > .05).sum(), (b > .05).sum()))
for t in (.05, .5, 2, 10):
    print('  over %4g nits: off %d, on %d | gone or under half %d | new with it on %d | brighter by over a tenth %d' % (
        t, (a > t).sum(), (b > t).sum(), ((a > t) & (b < a / 2)).sum(), ((b > t) & (a <= .05)).sum(), ((b > t) & (b > 1.1 * a)).sum()))
same = np.abs(mb - ma) < .02 * ma
up = (b > .5) & (b > 1.1 * a)
print('of the %d that are over 0.5 nits and brighter with it on, the linear master is the same within 2 %% in %d' % (up.sum(), (up & same).sum()))
for k in np.argsort(-(b - a))[:14]:
    print('  (%d, %d) off %.2f on %.2f nits | master off %.3f on %.3f thousandths' % (pos[k][1], pos[k][0], a[k], b[k], ma[k], mb[k]))
print('light in the dots, nits x px: off %.0f, on %.0f' % (sa.sum(), sb.sum()))

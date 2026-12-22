"""qf-closeupp0: brightness of a finished close-up against the published picture, over the same parts of the animal.

    python -I level.py <close.avif> <published.avif> <reg json> <out txt> <label>

Both brought to 1/16 of the close-up's px (means over 16 px cells, the published one through the registration); cells lit
in both (over 2 nits). Gives the ratio of light, published over close, in stops: over all cells, and by part of the
animal (rectangles by hand); and the mean chroma ratio. Null: the close-up against itself reads 0.
"""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pairs as P

c, p, reg, out, label = sys.argv[1:]
A = P.load(c)
H, W = A.shape[:2]
k = 16
a = cv2.resize(A, (W // k, H // k), interpolation=cv2.INTER_AREA)
del A
if reg == '-':
    b = a
else:
    B = cv2.blur(P.load(p), (6, 6))
    M = np.array(json.load(open(reg))['M_close_to_wide']) @ np.array([[k, 0, k / 2 - .5], [0, k, k / 2 - .5], [0, 0, 1.0]])
    b = np.maximum(cv2.warpAffine(B, M, (W // k, H // k), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP), 0)
ya, yb = a @ P.LUM, b @ P.LUM
lit = (ya > 2) & (yb > 2)
parts = {'all': (0, 0, W, H), 'leg': (1500, 1000, 6200, 2100), 'knee, blue': (700, 1700, 2500, 3700), 'foot': (6200, 600, 9504, 2500),
         'antenna, outer': (4000, 2400, 5400, 4300), 'antenna, inner': (5600, 4000, 7600, 5100), 'back': (1100, 4000, 4300, 6336), 'snout': (4700, 4900, 8200, 6336)}
L = [label]
for n, (x0, y0, x1, y1) in parts.items():
    s = np.zeros_like(lit)
    s[y0 // k:y1 // k, x0 // k:x1 // k] = True
    s &= lit
    r = np.log2(yb[s] / ya[s])
    ch = [np.median((v[s].max(1) - v[s].min(1)) / v[s].max(1)) for v in (a, b)]
    L.append('  %-15s %6d cells: published over close-up %+.2f stops at the median [25 %%: %+.2f, 75 %%: %+.2f], of the sums %+.2f; saturation close %.2f published %.2f' % (
        n, s.sum(), np.median(r), *np.percentile(r, [25, 75]), np.log2(yb[s].sum() / ya[s].sum()), *ch))
print('\n'.join(L))
open(out, 'a', newline='\n').write('\n'.join(L) + '\n')

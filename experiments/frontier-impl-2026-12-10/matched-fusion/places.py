"""Choose crop places for the owner's side-by-side: where B differs most from A in fine detail, and where A has
the most fine detail.

    python -I places.py <master A> <master B> [N]

On a 400 px grid of the green: fine detail = a 3 x 3 high-pass; per block the rms of A's high-pass and of
(B - A)'s high-pass. Prints the N blocks with the largest difference and the N with the most detail in A
(ties broken by order), as "y,x" for crops.py, with both figures.
"""
import sys

import numpy as np
import tifffile

n = int(sys.argv[3]) if len(sys.argv) > 3 else 3


def green(p):
    a = tifffile.imread(p)
    if a.ndim == 3 and a.shape[0] in (3, 4) and a.shape[-1] not in (3, 4):
        a = np.moveaxis(a, 0, -1)
    return a[..., 1].astype(np.float64)


A, B = green(sys.argv[1]), green(sys.argv[2])


def hp(v):
    return v - 0.25 * (np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1))


ha, hd = hp(A), hp(B - A)
rows = []
S = 400
for y in range(S, A.shape[0] - 2 * S, S):
    for x in range(S, A.shape[1] - 2 * S, S):
        rows.append((y, x, float(ha[y:y + S, x:x + S].std()), float(hd[y:y + S, x:x + S].std()),
                     float(A[y:y + S, x:x + S].mean())))
print('largest difference:')
for y, x, a, d, m in sorted(rows, key=lambda r: -r[3])[:n]:
    print('  %d,%d  detail %.3g  difference %.3g  mean %.3g' % (y, x, a, d, m))
print('most detail in A:')
for y, x, a, d, m in sorted(rows, key=lambda r: -r[2])[:n]:
    print('  %d,%d  detail %.3g  difference %.3g  mean %.3g' % (y, x, a, d, m))

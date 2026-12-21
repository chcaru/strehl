"""qf-lampsteps copy of qf-review-depthwin's vsrule.py (branch impl/qf-review-depthwin, 36f91b236), lines unchanged;
only the inputs (SRC, arms) and the distances (DS adds -64, -96, -128) are this lane's. Original: rulings A and B on the veil prototype's lines, with one edge rule that does not depend on the
arm under test or on the judges.

    python -I vsrule.py <out.txt>

Edge rule (the far surface's own frames): on P10to20 (frames 10..20, the pronotum in focus, read at (+55, -13)),
per row, the 5 px row mean; the eye's level = its mean over x 660..700; the pronotum's level = its 60th percentile
over x 760..860; the edge = the first x in 700..840 where the row mean exceeds the midpoint of the two; then a
median over 9 rows. It uses neither today, nor the arm, nor the eye's judges.

A, bright side: arm / today over [edge + 4, edge + 40], per row 4100..4250: median, minimum, rows under 0.95 and
under 0.99. Also the old reading (the judge's own largest-rise edge) for v5, for comparison.
Failing inputs: today x 0.93 over the window (a uniform loss of 7 %); today x 0.80 over [edge + 4, edge + 12] only (a
dark rim); the eye judges themselves (the pronotum defocused).

B, halves: lift(d) = median over rows of (arm - judge) / the judge's level at [edge - 150, edge - 100], at d = -8,
-16, -24, -32, -48 px from the edge. Judges P41to46 (+27, -8), P47to52 (+18, -6) and their mean.
Arms: today, v5, v4, P41to52 (+18, -4), each half, the halves' mean (a perfect cure by construction), and a half cure
(0.5 today + 0.5 the halves' mean).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
Y0, Y1, X0, X1 = 3900, 4450, 0, 1200
R = 'C:/strehl-scratch/impl/qf-review-depthwin/work/'
L = 'C:/strehl-scratch/impl/qf-veilseam/work/'
Q = 'C:/strehl-scratch/impl/qf-lampsteps/work/'
SRC = {
    'today': (R + 'Coff', 0, 0), 'v5': (L + 'C5veil', 0, 0), 'v4': (L + 'C4veil', 0, 0),
    'eq': (Q + 'n11-eq', 0, 0), 'id': (Q + 'n11-id', 0, 0),
    'eqP41to46': (Q + 'n11-eq-P41to46', 27, -8), 'eqP47to52': (Q + 'n11-eq-P47to52', 18, -6),
    'P41to46': (R + 'P41to46', 27, -8), 'P47to52': (R + 'P47to52', 18, -6), 'P41to52': (R + 'P41to52', 18, -4),
    'P10to20': (R + 'P10to20', 55, -13),
}
out = open(sys.argv[1], 'w')


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


img = {}
for k, (p, dx, dy) in SRC.items():
    m = tifffile.memmap(p + '/master.tiff', mode='r')
    img[k] = np.asarray(m[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx, :3], dtype=np.float32).astype(np.float64) @ LUMA
t = img['today']
img['halves mean'] = 0.5 * (img['P41to46'] + img['P47to52'])
img['eq halves mean'] = 0.5 * (img['eqP41to46'] + img['eqP47to52'])
img['half cure'] = 0.5 * t + 0.5 * img['halves mean']

allrows = np.arange(4060, 4321) - Y0
rows = np.arange(4100, 4250) - Y0
f = ndi.uniform_filter1d(img['P10to20'], 5, axis=1)
e = []
for r in allrows:
    eye = f[r, 660:700].mean()
    far = np.percentile(f[r, 760:860], 60)
    mid = 0.5 * (eye + far)
    hit = np.nonzero(f[r, 700:841] > mid)[0]
    e.append(700 + int(hit[0]) if hit.size else 840)
e = ndi.median_filter(np.array(e), 9, mode='nearest')
edge = e[rows - allrows[0]]
say('far edge (P10to20 rule), rows 4100..4250: median %d, p10 %d, p90 %d, min %d, max %d'
    % (int(np.median(edge)), int(np.percentile(edge, 10)), int(np.percentile(edge, 90)), edge.min(), edge.max()))

# A, the bright side.
img['plant: x0.93 window'] = t.copy()
img['plant: x0.80 rim 8 px'] = t.copy()
for r, c in zip(rows, edge):
    img['plant: x0.93 window'][r, c + 4:c + 41] *= 0.93
    img['plant: x0.80 rim 8 px'][r, c + 4:c + 13] *= 0.80


def bright(a, edges):
    v = np.array([a[r, c + 4:c + 41].mean() / t[r, c + 4:c + 41].mean() for r, c in zip(rows, edges)])
    return float(np.median(v)), float(v.min()), int((v < 0.95).sum()), int((v < 0.99).sum())


say('\nA. bright side, arm / today over [edge + 4, edge + 40], %d rows: median, min, rows under 0.95, under 0.99'
    % len(rows))
for k in ('id', 'eq', 'v5', 'v4', 'P41to46', 'P47to52', 'plant: x0.93 window', 'plant: x0.80 rim 8 px'):
    say('  %-24s %.3f %.3f %3d %3d' % ((k,) + bright(img[k], edge)))


def largest_rise(a):
    s = ndi.uniform_filter1d(a[rows], 5, axis=1)
    rise = s[:, 8:] - s[:, :-8]
    return np.argmax(rise[:, 700:800], axis=1) + 700 + 4


for j in ('P41to46', 'P47to52', 'today'):
    ej = largest_rise(img[j])
    say('  v5 on the old rule (largest rise on %-7s) %.3f %.3f %3d %3d; its edge differs from the far edge by over '
        '16 px on %d rows' % ((j,) + bright(img['v5'], ej) + (int((np.abs(ej - edge) > 16).sum()),)))

# B, the halves.
DS = (-8, -16, -24, -32, -48, -64, -96, -128)


def lift(a, j):
    v = []
    for r, c in zip(rows, edge):
        base = j[r, c - 150:c - 100].mean()
        v.append([(a[r, c + d] - j[r, c + d]) / base for d in DS])
    return np.median(np.array(v), 0)


say('\nB. lift at d = %s px from the far edge, share of the judge\'s level 100..150 px in' % ','.join(map(str, DS)))
for jn in ('P41to46', 'P47to52', 'halves mean', 'eqP41to46', 'eqP47to52', 'eq halves mean'):
    say('judge %s' % jn)
    for k in ('today', 'id', 'eq', 'v5', 'v4', 'P41to52', 'P41to46', 'P47to52', 'halves mean', 'eqP41to46',
              'eqP47to52', 'eq halves mean'):
        say('  %-12s %s' % (k, ' '.join('%+.3f' % v for v in lift(img[k], img[jn]))))
out.close()

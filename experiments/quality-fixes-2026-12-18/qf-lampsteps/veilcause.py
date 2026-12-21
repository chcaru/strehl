"""qf-lampsteps, night 11: what the pronotum's planes carry over the eye, against the eye's own planes, by band.

    python -I veilcause.py <out.txt>

Inputs (read only): the review's plane-window renders P10to20 (engine planes 10..20, the pronotum in focus, read
at (+55, -13)) and P41to52 (the eye's planes, at (+18, -4)), today's render (Coff) and this lane's evenly lit
render (n11-eq) and its plane-window judges. The far edge e per row is the review's rule (vsrule.py: P10to20,
midpoint between the eye's level at 660..700 and the pronotum's 60th percentile at 760..860, median over 9 rows).

Per render, linear luma (BT.709), rows 4100..4250, at d px inside the edge (d = 16, 24, 32, 48, 64): the plain
level, and the level of a coarse band (Gaussian sigma 8 and 16 px applied to the 2-D crop, then read at the same
places). Printed as each render's level over P41to52's eye level 100..150 px in (the review's normaliser), so a
number is "the eye's own level is 1".

The evenly lit pronotum render is DERIVED, not rendered: P10to20 x the ratio of the mean per-site gains of the
frames it holds (journal planes 11..21) to those of the eye's (journal planes 42..53), per channel, from
res/n11-gains.json. That is exact for the light (the fold is linear in a frame-wide gain on these frames: the
review's renders hold one tier of planes each) except where clipping differs, which this region does not hold.
"""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722])
Y0, Y1, X0, X1 = 3900, 4450, 0, 1200
R = 'C:/strehl-scratch/impl/qf-review-depthwin/work/'
Q = 'C:/strehl-scratch/impl/qf-lampsteps/work/'
SRC = {'P10to20': (R + 'P10to20', 55, -13), 'P41to52': (R + 'P41to52', 18, -4), 'today': (R + 'Coff', 0, 0),
       'eq': (Q + 'n11-eq', 0, 0)}
out = open(sys.argv[1], 'w')


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


rgb = {}
for k, (p, dx, dy) in SRC.items():
    m = tifffile.memmap(p + '/master.tiff', mode='r')
    rgb[k] = np.asarray(m[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx, :3], dtype=np.float64)
g = json.load(open('C:/strehl-scratch/impl/qf-lampsteps/res/n11-gains.json'))['tiers']['base']


def mean_gain(p0, p1):
    a = np.array([gg for p, gg in zip(g['planes'], g['gain']) if p0 <= p <= p1]).mean(0)
    return np.array([a[0], 0.5 * (a[1] + a[2]), a[3]])


k = mean_gain(11, 21) / mean_gain(42, 53)
say('per-channel gain of the pronotum planes relative to the eye planes (R, G, B): %s' % np.round(k, 4))
rgb['P10to20 evenly lit (derived)'] = rgb['P10to20'] * k
lum = {n: v @ LUMA for n, v in rgb.items()}

allrows = np.arange(4060, 4321) - Y0
rows = np.arange(4100, 4250) - Y0
f = ndi.uniform_filter1d(lum['P10to20'], 5, axis=1)
e = []
for r in allrows:
    mid = 0.5 * (f[r, 660:700].mean() + np.percentile(f[r, 760:860], 60))
    hit = np.nonzero(f[r, 700:841] > mid)[0]
    e.append(700 + int(hit[0]) if hit.size else 840)
e = ndi.median_filter(np.array(e), 9, mode='nearest')
edge = e[rows - allrows[0]]
say('far edge median %d' % int(np.median(edge)))
eye = np.median([lum['P41to52'][r, c - 150:c - 100].mean() for r, c in zip(rows, edge)])
say('eye level (P41to52, 100..150 px in): %.5f' % eye)
DS = (16, 24, 32, 48, 64)
for sigma in (0, 8, 16):
    say('\nband: %s' % ('plain' if sigma == 0 else 'Gaussian sigma %d px (coarse)' % sigma))
    say('  %-30s %s   bright side +4..+40' % ('render', '  '.join('%5d px' % d for d in DS)))
    for n, v in lum.items():
        b = ndi.gaussian_filter(v, sigma) if sigma else v
        vals = [np.median([b[r, c - d] for r, c in zip(rows, edge)]) / eye for d in DS]
        bright = np.median([b[r, c + 4:c + 41].mean() for r, c in zip(rows, edge)]) / eye
        say('  %-30s %s   %8.3f' % (n, '  '.join('%8.3f' % x for x in vals), bright))
out.close()

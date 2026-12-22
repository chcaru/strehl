"""qf-closeupp0: how far light spills from an edge of the animal onto open ground, in a linear master.

    python -I spill.py <out txt>

Four edges of the survey stack against open ground, by hand; the profile is the median master luminance over a strip
80 px wide, walking away from the edge (0 = where the strip's median falls under half the body's level, found per
strip). The same places in the published master, mapped by the registration, its distances given in survey px. Width =
the last distance where the profile is over 0.0005 (about 1/80 of the body's level). Lift = the profile's level at 60
px. Control: the same walk started 1,000 px out on open ground must read width 0.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

LW = np.array([.2126, .7152, .0722], np.float32)
S = tifffile.imread('C:/strehl-scratch/impl/qf-closeupp0/runs/svpf/master.tiff') @ LW
Pm = tifffile.imread('C:/Users/chris/Pictures/Strehl/strehl-1797683000194-2892-1/master.tiff') @ LW
M = np.array(json.load(open('tables/reg-survey-published.json'))['M_close_to_wide'])
# name: start point inside the animal, direction (unit) out over the ground
W = {'root of the leg, over the back (parts far apart in depth)': ((2680, 4000), (0.25, -0.97)),
     'back, plain edge': ((3250, 4080), (0.2, -0.98)),
     'top of the leg, plain edge': ((3300, 1300), (0, -1)),
     'under the leg, plain edge': ((3000, 1800), (0, 1)),
     'control: open ground': ((3300, 700), (0, -1))}
L = []
for name, (p0, d) in W.items():
    d = np.array(d) / np.hypot(*d)
    n = np.array([-d[1], d[0]])
    t, u = np.meshgrid(np.arange(0, 900), np.arange(-40, 41), indexing='ij')
    x = (p0[0] + t * d[0] + u * n[0]).astype(np.float32)
    y = (p0[1] + t * d[1] + u * n[1]).astype(np.float32)
    for lab, img, X, Y in (('survey', S, x, y), ('published', Pm, (M[0, 0] * x + M[0, 1] * y + M[0, 2]).astype(np.float32), (M[1, 0] * x + M[1, 1] * y + M[1, 2]).astype(np.float32))):
        v = np.median(cv2.remap(img, X, Y, cv2.INTER_LINEAR), 1)
        v = cv2.blur(v.reshape(-1, 1), (1, 9)).ravel()
        body = np.median(v[:60])
        under = np.nonzero(v > body / 2)[0]
        e = int(under.max()) if name[:7] != 'control' and len(under) else 0
        q = v[e:]
        over = np.nonzero(q > .0005)[0]
        L.append('%-58s %-9s body %.4f, edge at %3d px; %s; width %d px' % (name, lab, body, e, ', '.join('%d px: %.5f' % (k, q[k]) for k in (30, 60, 100, 150, 200, 300, 400) if k < len(q)), over.max() if len(over) else 0))
print('\n'.join(L))
open(sys.argv[1], 'w', newline='\n').write('\n'.join(L) + '\n')

"""Lane qh-shadow, test 3: the level beside an edge where a nearer dark surface meets a deeper bright one, against
the same dark surface at an edge with nothing behind it (the black ground).

    python edge_profile.py <master.tiff> <out.json> <name>:y0,y1,x0,x1:side ...

For each region (rows y0..y1, columns x0..x1, the edge running roughly down the region; side = 'L' if the dark
surface lies left of the edge, 'R' if right): per row, green luminance smoothed along the row (Gaussian 1.5 px),
the edge placed where the level crosses halfway between the dark side's 10th percentile and the bright side's 90th
(the bright side: the ground for a control region, so its 'bright' level is the ground's). The profile is the mean
over rows of the level at distance d px into the dark side, d = 0..80; reported as the excess over the dark side's
level at 60-80 px, in units of the bright side's level at 10-30 px out (the veil's fraction), and in linear units.
The edge is the row's largest smoothed step (from the level itself); a row whose two sides differ by under half the
larger is skipped. For a control the other side may be darker than the surface profiled (the black ground).
"""
import json
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

import shadow as S

m = S.master(sys.argv[1])
out = sys.argv[2]
res = {}
for spec in sys.argv[3:]:
    name, box, side = spec.split(':')
    y0, y1, x0, x1 = (int(v) for v in box.split(','))
    reg_ = S.crop(m, y0, x0, y1 - y0, x1 - x0)
    g = gaussian_filter1d(reg_[..., 1], 1.5, axis=1)
    if side == 'R':
        g = g[:, ::-1]  # the dark side on the left from here on
    prof, used = [], 0
    for row in g:
        # the edge: the largest smoothed step along the row (at least 85 px from the dark side's end)
        gr = np.abs(np.convolve(row, [1, 0, 0, 0, -1], mode='same'))
        gr[:85] = 0
        gr[-32:] = 0
        e = int(np.argmax(gr))
        lo, hi = row[e - 40:e - 20].mean(), row[e + 10:e + 31].mean()
        if abs(hi - lo) < 3 * max(lo, 1e-5) * 0 + 0.5 * max(lo, hi) or e < 85:
            continue
        dark = row[e - 80:e + 1][::-1]  # d = 0..80 into the dark side
        bright = row[e + 10:e + 31].mean()
        prof.append((dark, bright))
        used += 1
    if not used:
        print(name, 'no rows')
        continue
    D = np.array([p[0] for p in prof])
    Bv = np.array([p[1] for p in prof])
    base = D[:, 60:81].mean(axis=1)
    exc = D - base[:, None]
    frac = exc / Bv[:, None]
    r = dict(rows=used, dark_level=float(np.median(base)), bright_level=float(np.median(Bv)),
             excess_frac_by_d={str(d): round(float(np.median(frac[:, d])), 4) for d in (2, 4, 6, 8, 12, 16, 24, 32, 48)},
             excess_lin_by_d={str(d): float(np.median(exc[:, d])) for d in (2, 4, 6, 8, 12, 16, 24, 32, 48)})
    res[name] = r
    print(name, json.dumps(r), flush=True)
json.dump(res, open(out, 'w'), indent=1)

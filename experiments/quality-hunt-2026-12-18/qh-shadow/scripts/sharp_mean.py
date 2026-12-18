"""Lane qh-shadow, test 6: does averaging many groups at one plane blur the picture (registration error or motion
between groups), or keep a single group's detail?

    python sharp_mean.py <render dir> <out.json>

Signal transfer of an average relative to one group, band by band, on textured tiles: with two single groups a
(group 2) and b (group 3) and an average M of other groups (t12x-mean, 12 groups; p6b-mean, 6 groups; p6b-def, the
same 6 groups through the default fold), all registered onto t12x:
    H(M) / H(b) = cross(M, a) / cross(b, a)
The noise of a is independent of M and b, so both crosses are signal only; the ratio reads 1 if the average holds a
single group's detail and falls with any blur the average adds. Controls: cross(b', a) with b' = b blurred by a
Gaussian of sigma 0.5 px must fall at high bands; cross(a2, a) with a2 = a's own repeat is not available, so the
null is p6a-mean against p6b-mean read the same way (two averages of equal size should read about 1 against each
other). Tiles: 64 px, textured by the truth's own band power (independent of the ratio).
"""
import json
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter

import reg
import shadow as S

R, out = sys.argv[1], sys.argv[2]
mp = lambda t: S.master(os.path.join(R, t, 'master.tiff'))  # noqa: E731
T_ = mp('t12x-mean')
names = ['p1a-mean', 'p1b-mean', 'p6a-mean', 'p6b-mean', 'p6b-def']
M = {n: mp(n) for n in names}
F = {n: reg.fit(T_, m) for n, m in M.items()}
for n in names:
    print(n, 'reg rms %.3f shift %s' % (F[n]['rms'], F[n]['mean_shift']), flush=True)
B = [(0.02, 0.06), (0.06, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.45)]
acc = {}
nt = 0
for y in range(256, 6336 - 320, 64):
    for x in range(256, 9504 - 320, 64):
        tl = S.lum(S.crop(T_, y, x, 64))
        if tl.mean() < 0.02 or S.band_power(tl, 0.15, 0.30) < 0.02 * tl.mean() ** 2:
            continue
        c = {n: S.lum(reg.aligned_crop(M[n], F[n], y, x, 64)) for n in names}
        c['t12x'] = tl
        c['b-blur0.5'] = gaussian_filter(c['p1b-mean'], 0.5)
        nt += 1
        for lo, hi in B:
            k = '%.2f' % lo
            ref = S.band_cross(c['p1b-mean'], c['p1a-mean'], lo, hi)
            for n in ('t12x', 'p6b-mean', 'p6b-def', 'b-blur0.5'):
                acc.setdefault(n + k, []).append((S.band_cross(c[n], c['p1a-mean'], lo, hi), ref))
            acc.setdefault('null' + k, []).append((S.band_cross(c['p6a-mean'], c['p1a-mean'], lo, hi),
                                                   S.band_cross(c['p6b-mean'], c['p1a-mean'], lo, hi)))
res = dict(tiles=nt)
for n in ('t12x', 'p6b-mean', 'p6b-def', 'b-blur0.5', 'null'):
    res[n] = {('%.2f-%.2f' % (lo, hi)): round(float(sum(a for a, _ in acc[n + '%.2f' % lo]) /
                                                     sum(b for _, b in acc[n + '%.2f' % lo])), 4) for lo, hi in B}
    print(n, res[n], flush=True)
res['registration'] = F
json.dump(res, open(out, 'w'), indent=1)

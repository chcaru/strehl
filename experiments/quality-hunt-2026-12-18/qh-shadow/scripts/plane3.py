"""Lane qh-shadow, test 2 (the review's question, its cause in the product): three neighbouring planes of the stack
(60 663, 60 680, 60 697: inside one sharp depth, near-repeats), averaged by the engine and by this lane.

    python plane3.py <render dir> <out.json>

As stack_vs_best.py: anchor pp41-off (60 680 alone), independent reference p6b-mean (the repeat set, 40 minutes
later), 128 px tiles textured at 60 680, every arm registered onto the anchor per tile (a coarse integer offset from
a 256 px block, then phase correlation at 1/20 px and a Fourier shift), green cross-spectrum with the reference per
band, as a ratio to the anchor's. Arms: pp40-off and pp42-off alone; their exact local mean with pp41 (Fourier
shifts: placement per tile, no resampling loss); the same mean with 40 and 42 moved through Catmull-Rom at their
local fractional shift (the engine's one resampling, emulated; 41 is the engine's reference in a three-plane stack,
so it is not resampled); the engine's three-plane stack, mean fold (pq3-mean) and default fold (pq3-def).
"""
import json
import os
import sys

import numpy as np

import shadow as S

R, out = sys.argv[1], sys.argv[2]
mp = lambda t: S.master(os.path.join(R, t, 'master.tiff'))  # noqa: E731
best, refm = mp('pp41-off'), mp('p6b-mean')
arms = {t: mp(t) for t in ('pp40-off', 'pp42-off', 'pq3-mean', 'pq3-def') if os.path.exists(
    os.path.join(R, t, 'master.tiff'))}
B = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.45)]
T, P = 128, 24


def coarse(m, y, x):
    cy, cx = min(max(y - 64, 0), 6336 - 256), min(max(x - 64, 0), 9504 - 256)
    return S.phase_corr(S.lum(S.crop(best, cy, cx, 256)), S.lum(S.crop(m, cy, cx, 256)), up=1)


CLIPV = float(os.environ.get('QHS_CLIPV', '0'))  # >0: every panel clipped here (glints made alike)


def loc(m, y, x, a):
    oy, ox = coarse(m, y, x)
    iy, ix = int(round(oy)), int(round(ox))
    c = S.crop(m, y - iy - P, x - ix - P, T + 2 * P)
    if CLIPV:
        c = np.minimum(c, CLIPV)
    dy, dx = S.phase_corr(a, S.lum(c[P:P + T, P:P + T]), up=20)
    return S.fshift(c[..., 1], dy, dx)[P:P + T, P:P + T], c[..., 1], (dy, dx)


acc = {}
n = 0
for y in range(256, 6336 - 256 - T, T):
    for x in range(256, 9504 - 256 - T, T):
        a = S.lum(S.crop(best, y, x, T))
        if a.mean() < 0.02 or S.band_power(a, 0.15, 0.30) < 0.03 * a.mean() ** 2:
            continue
        r, _, _ = loc(refm, y, x, a)
        g41 = S.crop(best, y, x, T)[..., 1]
        if CLIPV:
            g41 = np.minimum(g41, CLIPV)
        got = {}
        for t, m in arms.items():
            got[t] = loc(m, y, x, a)
        if 'pp40-off' not in got or 'pp42-off' not in got:
            continue
        n += 1
        exact = (got['pp40-off'][0] + g41 + got['pp42-off'][0]) / 3
        crs = [S.cr_shift(got[t][1], *got[t][2])[P:P + T, P:P + T] for t in ('pp40-off', 'pp42-off')]
        crmean = (crs[0] + g41 + crs[1]) / 3
        rows = {'pp41 (anchor)': g41, 'local exact mean of 40-42': exact,
                'local mean of 40-42, 40 and 42 through Catmull-Rom': crmean}
        for t in got:
            rows[t] = got[t][0]
        for k, v in rows.items():
            for lo, hi in B:
                acc.setdefault((k, lo), []).append(S.band_cross(v, r, lo, hi))
base = {lo: float(np.sum(acc[('pp41 (anchor)', lo)])) for lo, _ in B}
res = dict(tiles=n, bands=['%.2f-%.2f' % b for b in B])
for k in sorted({k for k, _ in acc}):
    res[k] = [round(float(np.sum(acc[(k, lo)])) / base[lo], 3) for lo, _ in B]
    print('%-55s %s' % (k, res[k]), flush=True)
json.dump(res, open(out, 'w'), indent=1)

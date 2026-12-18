"""Lane qh-shadow, test 2 / 6 (the review's repeat-set finding): the late groups 11-16, each alone, averaged by the
engine (mean fold, default fold) and averaged by this lane, read against a SAME-SESSION reference.

    python sharp2.py <render dir> <out.json>

sharp_mean.py's estimator: H(X) / H(g3) = cross(X, g2) / cross(g3, g2), g2 and g3 the repeat set's groups 2 and 3
alone (independent of every arm here), all registered onto t12x-mean by reg.fit's affine field (Fourier shift, no
resampling loss), 64 px tiles textured in the anchor. Arms: groups 11..16 alone; the engine's mean of them
(p6b-mean) and its default fold (p6b-def); this lane's mean of the six singles after the same affine registration
('affine mean', a global per-frame placement like the engine's, without its resampling), and after a per-tile
phase correlation on 128 px blocks ('local mean'). The reference is 25 seconds from g3 and 5 to 9 minutes from the
late groups, so its own drift lowers every late arm alike; the comparison is among the late arms.
"""
import json
import os
import sys

import numpy as np

import reg
import shadow as S

R, out = sys.argv[1], sys.argv[2]
mp = lambda t: S.master(os.path.join(R, t, 'master.tiff'))  # noqa: E731
T_ = mp('t12x-mean')
names = ['p1a-mean', 'p1b-mean', 'p6b-mean', 'p6b-def'] + ['g%d-off' % g for g in range(11, 17)]
M = {n: mp(n) for n in names}
F = {n: reg.fit(T_, m) for n, m in M.items()}
for n in names:
    print(n, 'reg rms %.3f' % F[n]['rms'], F[n]['mean_shift'], flush=True)
B = [(0.06, 0.15), (0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.45)]
CLIPV = float(os.environ.get('QHS_CLIPV', '0')) or 1e9  # every panel clipped here (glints made alike)
acc = {}
nt = 0
singles = ['g%d-off' % g for g in range(11, 17)]
for y in range(256, 6336 - 320, 64):
    for x in range(256, 9504 - 320, 64):
        tl = S.lum(S.crop(T_, y, x, 64))
        if tl.mean() < 0.02 or S.band_power(tl, 0.15, 0.30) < 0.02 * tl.mean() ** 2:
            continue
        c = {n: np.minimum(reg.aligned_crop(M[n], F[n], y, x, 64)[..., 1], CLIPV) for n in names}
        # per-tile refinement of each single onto the anchor (local mean)
        loc = []
        for n in singles:
            big = reg.aligned_crop(M[n], F[n], y - 32, x - 32, 128)[..., 1]
            ref_big = S.crop(T_, y - 32, x - 32, 128)[..., 1]
            dy, dx = S.phase_corr(ref_big, big, up=20)
            loc.append(np.minimum(S.fshift(big, dy, dx)[32:96, 32:96], CLIPV))
        c['affine mean of 11-16'] = np.mean([c[n] for n in singles], axis=0)
        c['local mean of 11-16'] = np.mean(loc, axis=0)
        nt += 1
        a = c['p1a-mean']
        for lo, hi in B:
            ref = S.band_cross(c['p1b-mean'], a, lo, hi)
            for n in c:
                if n in ('p1a-mean',):
                    continue
                acc.setdefault((n, lo), []).append((S.band_cross(c[n], a, lo, hi), ref))
res = dict(tiles=nt, bands=['%.2f-%.2f' % b for b in B], note='H(X) / H(group 3), cross with group 2')
for n in sorted({k for k, _ in acc}):
    res[n] = [round(float(sum(p for p, _ in acc[(n, lo)]) / sum(q for _, q in acc[(n, lo)])), 3) for lo, _ in B]
    print('%-24s %s' % (n, res[n]), flush=True)
sv = np.array([res[n] for n in singles])
res['singles 11-16 median'] = np.round(np.median(sv, axis=0), 3).tolist()
print('singles median', res['singles 11-16 median'])
json.dump(res, open(out, 'w'), indent=1)

"""Per-glint R/G and B/G offsets over a whole master, clipped and unclipped glints apart.

  python glints-frame.py <subject> <arm> [...]     (run from C:/strehl-scratch/sw/audit-merge)

Every 256 px grid tile whose green peaks above 0.3 x the channel ceiling (99.995th percentile of a
4x-decimated master); glint cores = green above 0.5 x the tile max; per core a 48 px patch, Hann,
phase correlation (1/20 px) of R and B against G (glintsplit.py's estimator: a planted R shift of
(1.0, 0) reads +0.90, (0, -0.5) reads -0.45). A glint is "clipped" if any channel in its patch
exceeds 0.97 x that channel's ceiling. Reports the median offset vector (a common direction:
lateral colour or channel placement) and the median magnitude (per-glint scatter).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage
from skimage.registration import phase_cross_correlation

S, P = 256, 48
han = np.outer(np.hanning(P), np.hanning(P))
subj = sys.argv[1]
for arm in sys.argv[2:]:
    mm = tifffile.memmap(f'out/{subj}-{arm}/master.tiff')
    H, W = mm.shape[:2]
    sub = np.asarray(mm[::4, ::4], float).reshape(-1, 3)
    ceil = np.percentile(sub, 99.995, axis=0)
    res = {'clipped': [], 'unclipped': []}
    for ty in range(0, H - S + 1, S):
        for tx in range(0, W - S + 1, S):
            w = np.asarray(mm[ty:ty + S, tx:tx + S], float)
            G = w[..., 1]
            if G.max() < 0.3 * ceil[1]:
                continue
            core = G > 0.5 * G.max()
            lab, n = ndimage.label(core)
            for k in range(1, n + 1):
                cy, cx = [int(round(v)) for v in ndimage.center_of_mass(core, lab, k)]
                if cy < P // 2 or cx < P // 2 or cy > S - P // 2 or cx > S - P // 2:
                    continue
                p = w[cy - P // 2:cy + P // 2, cx - P // 2:cx + P // 2]
                clipped = (p.reshape(-1, 3) > 0.97 * ceil).any()
                c = [(p[..., i] - p[..., i].mean()) * han for i in range(3)]
                r = []
                for i in (0, 2):
                    s, _, _ = phase_cross_correlation(c[i], c[1], upsample_factor=20, normalization=None)
                    r += [s[1], s[0]]
                res['clipped' if clipped else 'unclipped'].append(r)
    print(arm, 'per-channel ceiling', np.round(ceil, 3))
    for k, v in res.items():
        o = np.array(v)
        if not len(o):
            continue
        h = lambda a, b: np.median(np.hypot(a, b))
        print('  %-9s glints %4d | R-G median (%+.2f,%+.2f) |R-G| %.2f | B-G median (%+.2f,%+.2f) |B-G| %.2f | |R-B| %.2f px' % (
            k, len(o), *np.median(o[:, :2], 0), h(o[:, 0], o[:, 1]), *np.median(o[:, 2:], 0), h(o[:, 2], o[:, 3]),
            h(o[:, 0] - o[:, 2], o[:, 1] - o[:, 3])))

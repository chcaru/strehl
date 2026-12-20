"""qf-veilseam: does the post form lift the dark ground where the label is wrong (above row 4060 the eye's rim meets
the black ground, not the pronotum; the held label calls that ground 'eye side')?

    python -I ground_check.py <out.txt>

Ground = pixels in rows 3600..4060, columns 0..1400 where today's 15 x 15 local maximum is under 0.012 (no
subject detail near). Readings: today's ground mean; arm minus today over the ground: mean, 99th percentile, and
the max of a 9 x 9 mean of the difference; and the same split by distance from the nearest pixel above 0.03 in
today (the subject): 0..16, 16..48, 48..128 px.
"""
import os
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

D = 'C:/strehl-scratch/impl/qf-veilseam/data'
Y0F = 2900
out = open(sys.argv[1], 'w')


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


today = np.load(D + '/today.npy').astype(np.float64)
eye = np.load(D + '/eye18.npy').astype(np.float64)
ev = np.arange(4060, 4321) - Y0F
e_rows = S.row_edges(eye, ev, 700, 800)
eo = np.empty(today.shape[0], np.int64)
eo[:ev[0]] = e_rows[0]
eo[ev[0]:ev[-1] + 1] = e_rows
eo[ev[-1] + 1:] = e_rows[-1]
lab = (np.arange(today.shape[1])[None, :] >= eo[:, None]).astype(np.int8)
gt = S.gauss_levels(today, 5, 'eng')
ge = S.gauss_levels(eye, 5, 'eng')


def up_from(d, K):
    for k in range(K - 1, -1, -1):
        d = S.expand_eng(d, gt[k].shape)
    return d


def post(K, med=0, floor=False):
    sk = lab[::2 ** K, ::2 ** K]
    dist = ndi.distance_transform_edt(sk == 0) * 2 ** K
    a = np.clip((384 - dist) / 128.0, 0, 1) * (sk == 0)
    diff = ge[K] - gt[K]
    if med:
        diff = ndi.median_filter(diff, med, mode='nearest')
    o = today + up_from(a * diff, K)
    if floor:
        o = np.where(up_from(a, K) > 0, np.maximum(o, np.minimum(0.5 * up_from(ge[K], K), today)), o)
    return o


reg = (slice(3600 - Y0F, 4060 - Y0F), slice(0, 1400))
t = today[reg]
gm = ndi.maximum_filter(t, 15) < 0.012
dsub = ndi.distance_transform_edt(t <= 0.03)
say('ground pixels %d; today ground mean %.5f' % (int(gm.sum()), float(t[gm].mean())))
for name, o in (('eye frames', eye), ('K3', post(3)), ('K3M5 floorG', post(3, 5, True)),
                ('K4M5 floorG', post(4, 5, True))):
    d = o[reg] - t
    sm = ndi.uniform_filter(d, 9)
    parts = []
    for lo, hi in ((0, 16), (16, 48), (48, 128)):
        m = gm & (dsub > lo) & (dsub <= hi)
        parts.append('%d..%d px %+.5f' % (lo, hi, float(d[m].mean())) if m.any() else '%d..%d none' % (lo, hi))
    say('%-12s ground diff mean %+.5f, p99 %+.5f, max 9x9 mean %+.5f; by distance from subject: %s' % (
        name, float(d[gm].mean()), float(np.percentile(d[gm], 99)), float(sm[gm].max()), '; '.join(parts)))
out.close()

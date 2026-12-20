"""qf-veilseam: variants of the post form against its voids on today's master (luma). As voids_look.py, plus:
  KkMm      the level-K difference (eye render minus today) median-filtered over m x m cells before the ramp:
            a glint's mismatch is a few cells, the veil's difference is broad
  Kk floorE today's finer levels on top, then never darker than the eye render itself (a diagnostic: the engine
            does not keep the near frames' full-resolution picture)
  Kk floorG never darker than half the eye render's level-K Gaussian expanded (what the engine would have)
The label here is right only in rows 4060..4320 (held outside), so the region above row 4060, where the eye meets
the dark ground, is acted on with a wrong label: the counts are split into rows 3600..4060 and 4060..4800.

    python -I voids2.py <out.txt> <crop dir>
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

D = 'C:/strehl-scratch/impl/qf-veilseam/data'
Y0F = 2900
out = open(sys.argv[1], 'w')
cropdir = sys.argv[2]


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
rows = np.arange(4100, 4250) - Y0F
edges = e_rows[rows + Y0F - 4060]


def up_from(d, K):
    for k in range(K - 1, -1, -1):
        d = S.expand_eng(d, gt[k].shape)
    return d


def post(K, med=0, floor=None):
    sk = lab[::2 ** K, ::2 ** K]
    dist = ndi.distance_transform_edt(sk == 0) * 2 ** K
    a = np.clip((384 - dist) / 128.0, 0, 1) * (sk == 0)
    diff = ge[K] - gt[K]
    if med:
        diff = ndi.median_filter(diff, med, mode='nearest')
    o = today + up_from(a * diff, K)
    if floor == 'E':
        o = np.where(up_from(a, K) > 0, np.maximum(o, np.minimum(eye, today)), o)
    elif floor == 'G':
        o = np.where(up_from(a, K) > 0, np.maximum(o, np.minimum(0.5 * up_from(ge[K], K), today)), o)
    return o


DS = (-256, -150, -96, -64, -48, -32, -24, -16, -8, -4)


def voids(o, y0, y1):
    reg = (slice(y0 - Y0F, y1 - Y0F), slice(0, 1400))
    t, a = today[reg], o[reg]
    vm = (a < 0.5 * t) & (t > np.percentile(t, 20))
    n = ndi.label(vm, np.ones((3, 3)))[1]
    return int(vm.sum()), n


arms = [('K3', post(3))]
for K in (3, 4):
    for m in (3, 5):
        arms.append(('K%dM%d' % (K, m), post(K, m)))
arms += [('K3 floorE', post(3, 0, 'E')), ('K3 floorG', post(3, 0, 'G')), ('K3M5 floorG', post(3, 5, 'G')),
         ('K4M5 floorG', post(4, 5, 'G'))]
for name, o in arms:
    lift = []
    for r, c in zip(rows, edges):
        base = eye[r, c - 150:c - 100].mean()
        lift.append([(o[r, c + d] - eye[r, c + d]) / base for d in DS])
    li = np.median(np.array(lift), 0)
    v_up = voids(o, 3600, 4060)
    v_lo = voids(o, 4060, 4800)
    say('%-12s voids above row 4060 (label wrong): %d px in %d; below: %d px in %d; under 0 %d; lift d=%s: %s' % (
        name, v_up[0], v_up[1], v_lo[0], v_lo[1], int((o[700:1900, :1400] < 0).sum()),
        ','.join(str(d) for d in DS), ' '.join('%+.3f' % v for v in li)))


def show(a, white):
    v = np.clip((a - 0.00025) / (white - 0.00025), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


g = np.full((320, 4), 255, np.uint8)
for (x0, y0), tag in (((439, 3632), 'upper'), ((520, 4000), 'step')):
    tiles = []
    for name, o in [('today', today)] + [a for a in arms if a[0] in ('K3', 'K3M5', 'K3M5 floorG', 'K4M5 floorG')]:
        tiles += [show(o[y0 - Y0F:y0 - Y0F + 320, x0:x0 + 320], 0.3), g]
    Image.fromarray(np.hstack(tiles[:-1])).save('%s/variants-%s-x%d-y%d-320px.png' % (cropdir, tag, x0, y0))
out.close()

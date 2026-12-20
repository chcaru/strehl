"""qf-veilseam: where the post form's voids lie on today's master, and variants that might avoid them.

    python -I voids_look.py <out.txt> <crop dir>

Void rule as post_real.py (arm under half of today where today is above its 20th percentile, rows 3600..4800,
columns 0..1400). Components (8-connected) with their size, centre, distance from the label's edge, and today's
peak luma within 8 px (a glint beside them?). Variants (label +0, all else as post_real.py):
  K3          the form as post_real.py (master K = 3, plane level 2)
  K4, K5      the replacement from a coarser level (16 / 32 master px cells)
  K3 agree    K3, acting only on cells whose today-minus-eye level-1 difference is smooth: the replacement is
              skipped (a = 0) at level-K cells where today's level-1 Gaussian exceeds the eye render's by more
              than 4 x the eye render's local level (a localized bright feature that the eye frames lack)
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
os.makedirs(cropdir, exist_ok=True)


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


def post(K, agree=False, R1m=256, R2m=384):
    sk = lab[::2 ** K, ::2 ** K]
    dist = ndi.distance_transform_edt(sk == 0) * 2 ** K
    a = np.clip((R2m - dist) / (R2m - R1m), 0, 1) * (sk == 0)
    if agree:
        # level-1 excess of today over the eye frames, max-pooled onto the level-K grid
        ex = gt[1] - ge[1]
        loc = ndi.uniform_filter(ge[1], 9) + 1e-4
        bad = (ex > 4 * loc).astype(np.float64)
        badk = ndi.maximum_filter(bad, 2 ** (K - 1) * 2 + 1)[::2 ** (K - 1), ::2 ** (K - 1)]
        badk = ndi.maximum_filter(badk, 3)
        a = a * (1 - badk[:a.shape[0], :a.shape[1]])
    d = a * (ge[K] - gt[K])
    for k in range(K - 1, -1, -1):
        d = S.expand_eng(d, gt[k].shape)
    return today + d


reg = (slice(3600 - Y0F, 4800 - Y0F), slice(0, 1400))
t = today[reg]
p20 = np.percentile(t, 20)
DS = (-256, -150, -96, -64, -48, -32, -24, -16, -8, -4)
for name, o in (('K3', post(3)), ('K4', post(4)), ('K5', post(5)), ('K3 agree', post(3, True)),
                ('K4 agree', post(4, True))):
    a = o[reg]
    vm = (a < 0.5 * t) & (t > p20)
    lbl, n = ndi.label(vm, np.ones((3, 3)))
    sizes = ndi.sum(vm, lbl, range(1, n + 1)) if n else np.array([])
    lift = []
    for r, c in zip(rows, edges):
        base = eye[r, c - 150:c - 100].mean()
        lift.append([(o[r, c + d] - eye[r, c + d]) / base for d in DS])
    li = np.median(np.array(lift), 0)
    diff = np.median(np.array([o[r, c - 460:c - 100] - today[r, c - 460:c - 100] for r, c in zip(rows, edges)]), 0)
    lp = ndi.uniform_filter1d(diff, 16)
    step16 = float(np.max(np.abs(lp[16:] - lp[:-16])) / np.median([eye[r, c - 150:c - 100].mean()
                                                                    for r, c in zip(rows, edges)]))
    say('%-9s void px %d in %d components (largest %d); under 0: %d; lift d=%s: %s; ramp: largest 16 px change '
        'of the smoothed difference, 100..460 px in, share of the eye level %.3f' % (
            name, int(vm.sum()), n, int(sizes.max()) if n else 0, int((a < 0).sum()),
            ','.join(str(d) for d in DS), ' '.join('%+.3f' % v for v in li), step16))
    if name == 'K3' and n:
        order = np.argsort(-sizes)[:12]
        coms = ndi.center_of_mass(vm, lbl, [i + 1 for i in order])
        for i, (cy, cx) in zip(order, coms):
            fy, fx = int(cy) + 3600, int(cx)
            edge_here = eo[fy - Y0F]
            yy, xx = int(cy) + 3600 - Y0F, int(cx)
            peak = float(today[max(yy - 8, 0):yy + 9, max(xx - 8, 0):xx + 9].max())
            say('    component %d px at frame (%d, %d), %d px from the label edge (%s side), today peak within 8 '
                'px %.3f' % (int(sizes[i]), fx, fy, fx - edge_here, 'bright' if fx >= edge_here else 'eye', peak))


def show(a, white):
    v = np.clip((a - 0.00025) / (white - 0.00025), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


o3 = post(3)
vm_full = np.zeros_like(today, bool)
vm_full[reg] = (o3[reg] < 0.5 * t) & (t > p20)
ys, xs = np.nonzero(vm_full)
if len(ys):
    cy, cx = int(np.median(ys)), int(np.median(xs))
    y0, x0 = max(cy - 160, 0), max(cx - 160, 0)
    say('void crop centred at frame (%d, %d), origin (%d, %d), 320 px' % (cx, cy + Y0F, x0, y0 + Y0F))
    for nm, a in (('today', today), ('post-K3', o3), ('post-K4-agree', post(4, True))):
        Image.fromarray(show(a[y0:y0 + 320, x0:x0 + 320], 0.3)).save(
            '%s/voids-%s-x%d-y%d-320px.png' % (cropdir, nm, x0, y0 + Y0F))
out.close()

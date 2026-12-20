"""qf-veilseam: the post-fold form applied to today's real master (luma), with the eye frames' render standing in
for the near bin.

    python -I post_real.py <out.txt> <crop dir>

O = today + EXPAND^K( a * (G_K(eye) - G_K(today)) ): today's finer levels (its own fold: selection, ensemble,
hull, glint layer, restoration all included) with the level-K Gaussian replaced on the eye side near the step by
the eye frames' own (P41to52, the reviewer's plane-window render 41..52, registered on the eye's texture by
phase correlation: (+18, -4), peaks 0.19 to 0.29 over three eye regions). Master px, the engine's operators,
K = 3 (8 master px = plane level 2). a = 1 on eye cells within 32 level-K cells (256 master px) of a bright
cell, a linear ramp to 0 at 48 cells (384 px), 0 on the bright side. The eye/bright label: per-row edges found on
the eye render (rows 4060..4320, held outside), moved by s px (negative: into the eye, a label biased to the
near side).

Readings (rows 4100..4250, the label's own edges, i.e. the eye's silhouette in its own frames):
  lift(d)  median over rows of (arm - eye render) / the eye render's level 100..150 px in, d into the eye
  bright   arm / today over +4..+40 px beyond the edge (the bright side should not move)
  ramp     the largest rise over 16 px of the row-median profile between 200 and 450 px into the eye
  voids    over rows 3600..4800, columns 0..1400 (the eye and the step): pixels where the arm is under half of
           today and today is above its 20th percentile there; pixels under 0
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

W = 'C:/strehl-scratch/impl/qf-review-depthwin/work'
D = 'C:/strehl-scratch/impl/qf-veilseam/data'
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
Y0F = 2900
K = 3
out = open(sys.argv[1], 'w')
cropdir = sys.argv[2]
os.makedirs(cropdir, exist_ok=True)


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


today = np.load(D + '/today.npy').astype(np.float64)
eye_path = D + '/eye18.npy'
if not os.path.exists(eye_path):
    m = tifffile.memmap(W + '/P41to52/master.tiff', mode='r')
    a = np.asarray(m[Y0F - 4:Y0F - 4 + today.shape[0], 18:18 + today.shape[1], :3], dtype=np.float32) @ LUMA
    np.save(eye_path, a)
eye = np.load(eye_path).astype(np.float64)
ev = np.arange(4060, 4321) - Y0F
e_rows = S.row_edges(eye, ev, 700, 800)
rows = np.arange(4100, 4250) - Y0F


def label(shift):
    e = e_rows + shift
    eo = np.empty(today.shape[0], np.int64)
    eo[:ev[0]] = e[0]
    eo[ev[0]:ev[-1] + 1] = e
    eo[ev[-1] + 1:] = e[-1]
    return (np.arange(today.shape[1])[None, :] >= eo[:, None]).astype(np.int8)


g_today = S.gauss_levels(today, K, 'eng')
g_eye = S.gauss_levels(eye, K, 'eng')[K]


def post(shift, R1=32, R2=48):
    sk = label(shift)[::2 ** K, ::2 ** K]
    dist = ndi.distance_transform_edt(sk == 0)
    a = np.clip((R2 - dist) / (R2 - R1), 0, 1) * (sk == 0)
    d = a * (g_eye - g_today[K])
    for k in range(K - 1, -1, -1):
        d = S.expand_eng(d, g_today[k].shape)
    return today + d


edges = e_rows[(rows + Y0F - 4060)]
DS = (-450, -384, -320, -256, -200, -150, -96, -64, -48, -32, -24, -16, -8, -4)


def read(o, label_):
    lift, br, prof = [], [], []
    for r, c in zip(rows, edges):
        base = eye[r, c - 150:c - 100].mean()
        lift.append([(o[r, c + d] - eye[r, c + d]) / base for d in DS])
        br.append(o[r, c + 4:c + 41].mean() / today[r, c + 4:c + 41].mean())
        prof.append(o[r, c - 460:c - 190])
    li = np.median(np.array(lift), 0)
    p = ndi.uniform_filter1d(np.median(np.array(prof), 0), 9)
    rise = float(np.max(p[16:] - p[:-16]) / np.median(p))
    reg = (slice(3600 - Y0F, 4800 - Y0F), slice(0, 1400))
    t, a = today[reg], o[reg]
    p20 = np.percentile(t, 20)
    voids = int(((a < 0.5 * t) & (t > p20)).sum())
    neg = int((a < 0).sum())
    say('%-22s lift d=%s: %s' % (label_, ','.join(str(d) for d in DS), ' '.join('%+.3f' % v for v in li)))
    say('%-22s bright +4..+40 arm/today %.3f; largest 16 px rise 200..450 px in, share of level %.3f; voids %d, '
        'under 0: %d' % ('', float(np.median(br)), rise, voids, neg))


say('eye render registered (+18, -4); label edge median %d (frame column); K = %d (master px cells of %d)' % (
    int(np.median(e_rows)), K, 2 ** K))
read(today, 'today (Coff)')
read(np.load(D + '/win.npy').astype(np.float64), 'window (Cwin)')
read(eye, 'eye frames (P41to52)')
for s in (0, -4, -8, -16, 4, 8, 16):
    read(post(s), 'post, label %+d px' % s)


def show(a, white):
    v = np.clip((a - 0.00025) / (white - 0.00025), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


X0, YC, SZ = 560, 3960, 384
for white, tag in ((1.1539, 'owner'), (0.08, 'bright')):
    strip = []
    for name, a in (('today', today), ('post-label-0', post(0)), ('post-label-minus8', post(-8)),
                    ('eye-frames-P41to52', eye)):
        c = show(a[YC - Y0F:YC - Y0F + SZ, X0:X0 + SZ], white)
        Image.fromarray(c).save('%s/%s-%s-x%d-y%d-%dpx.png' % (cropdir, name, tag, X0, YC, SZ))
        strip += [c, np.full((SZ, 4), 255, np.uint8)]
    Image.fromarray(np.hstack(strip[:-1])).save('%s/post-strip-%s-x%d-y%d-%dpx.png' % (cropdir, tag, X0, YC, SZ))
out.close()

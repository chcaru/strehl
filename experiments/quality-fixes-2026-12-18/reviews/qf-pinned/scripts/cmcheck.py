"""qf-review-pinned: control of the colour transform used by rawflame.py. Compares the fitted M with the standard
transform from the decoder's XYZ -> camera matrix (rows of camera-from-BT.709 normalised to 1, inverted, applied to
white-balanced camera RGB) on the same quads of two sharp base frames, by the chroma of their sums and per colour
bin; and prints what each maps camera neutral (1, 1, 1) and the RAW truths of rawflame.py to.

    python -I cmcheck.py <off master> <frame a> <frame b>
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-pinned/scripts')
import rawtruth as rt  # noqa: E402

offp = sys.argv[1]
fa, fb = int(sys.argv[2]), int(sys.argv[3])
import csv  # noqa: E402
reg = {int(r['frame']): r for r in csv.DictReader(open(rt.ROOT / 'ggs' / 'reg.tsv'), delimiter='\t')}
rs = rt.rows('ggs')
offq = rt.master_quads(offp)


def data(n):
    q, pin = rt.quads('ggs', rs[n])
    dx, dy = int(reg[n]['dx']), int(reg[n]['dy'])
    hq, wq = q.shape[1], q.shape[2]
    mq = offq[dy:dy + hq, dx:dx + wq]
    my = 0.2126 * mq[..., 0] + 0.7152 * mq[..., 1] + 0.0722 * mq[..., 2]
    smooth = np.abs(my - ndi.uniform_filter(my, 3)) <= 0.1 * np.maximum(my, 1e-6)
    lev = q[1] / rt.CPIN
    ok = smooth & ~pin.any(axis=0) & (lev > 0.02) & (lev < 0.8) & ~ndi.binary_dilation(pin.any(axis=0), iterations=2)
    return q[:, ok].T, mq[ok]


X1, Y1 = data(fa)
X2, Y2 = data(fb)
M, *_ = np.linalg.lstsq(X1, Y1, rcond=None)
M = M.T
xyz2cam = np.array(rs[fa]['xyz_to_cam_rgb'], float)[:3]
srgb2xyz = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
                     [0.0193339, 0.1191920, 0.9503041]])
cam709 = xyz2cam @ srgb2xyz
cam709 /= cam709.sum(axis=1, keepdims=True)
S = np.linalg.inv(cam709)
# scale S to the master's units by a least-squares scalar on frame a
sc = float((Y1 * (X1 @ S.T)).sum() / ((X1 @ S.T) ** 2).sum())
S *= sc


def ch(c):
    return np.log2(c[..., 0].sum() / c[..., 1].sum()), np.log2(c[..., 2].sum() / c[..., 1].sum())


print('standard matrix (scaled %.3g):\n%s' % (sc, np.array2string(S, precision=7)))
for name, T in (('fitted M', M), ('standard', S)):
    p = X2 @ T.T
    print('%-9s held-out frame %d: chroma of sums master %+.3f %+.3f predicted %+.3f %+.3f; median rel err %s; '
          'camera neutral -> log2 R/G %+.3f B/G %+.3f' % (
              name, fb, *ch(Y2), *ch(p), np.round(np.median(np.abs(p - Y2) / np.maximum(Y2, 1e-3), axis=0), 3),
              *ch((T @ np.ones(3))[None])))
    # per green-ness bin of the camera colour
    g = np.log2(X2[:, 1] / np.maximum(np.maximum(X2[:, 0], X2[:, 2]), 1e-6))
    for lo, hi in ((-1, 0.1), (0.1, 0.3), (0.3, 0.6), (0.6, 2)):
        s = (g >= lo) & (g < hi)
        if s.sum() > 100:
            print('   camera log2 G/max(R,B) in [%.1f, %.1f): %6d quads, master %+.3f %+.3f predicted %+.3f %+.3f' % (
                lo, hi, s.sum(), *ch(Y2[s]), *ch(p[s])))
for label, cam in (('ladder 1/125 core truth', (-0.221, -0.188)), ('12-05 1/15 core, nothing pinned', (-0.244, 0.076))):
    c = np.array([2 ** cam[0], 1.0, 2 ** cam[1]])
    print('%s, camera WB log2 %+.3f %+.3f -> fitted M %+.3f %+.3f, standard %+.3f %+.3f' % (
        label, *cam, *ch((M @ c)[None]), *ch((S @ c)[None])))

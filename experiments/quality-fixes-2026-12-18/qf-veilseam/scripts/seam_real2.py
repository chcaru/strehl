"""qf-veilseam: the two-truth model in the engine's form on the close-up's eye edge, read against the model's own
target pointwise, with the seam rule and the misplaced-mask controls.

    python -I seam_real2.py <out.txt>

Truths and crop as seam_real.py configuration L (2560 x 2560 master px from frame row 2900, column 0), but the side
mask uses the per-row edges on E unfiltered in rows 4060..4320 (held at the nearest such row outside), so the
target (the hard composite) has its edge where the reading's edges are. Engine form: plane grid (2 x 2 mean), the
engine's operators, 7 bands. The reviewer's form (master grid, Gaussian, 7 levels, the 400 x 512 crop) is repeated
for reference.

Readings, on the fixed edges found on E in rows 4100..4250:
  profile  median over rows of the arm's luma at d px from the edge (absolute), d = -200..+40
  lift     arm - hard composite, as a share of the hard composite's eye level (-150..-100), median over rows
  band     mean of arm - hard over -32..-16 (absolute), eye level change over -150..-100 (absolute)
  bright   arm / hard over +4..+40 (does the bright side lose light), and the minimum of the row-median ratio
Controls of the rule: the side mask moved by -8, -4, -2, +2, +4, +8 px (negative = into the eye), jittered by up to
+-4 px per row, and removed (no mask: the rule falls back to today's operators).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

D = 'C:/strehl-scratch/impl/qf-veilseam/data'
Y0F = 2900
E = np.load(D + '/eye.npy').astype(np.float64)
B = np.load(D + '/bright.npy').astype(np.float64)
TODAY = np.load(D + '/today.npy').astype(np.float64)
WIN = np.load(D + '/win.npy').astype(np.float64)
out = open(sys.argv[1], 'w')
DS = (-200, -160, -128, -96, -64, -48, -32, -24, -16, -8, -4, 4, 8, 16, 32)


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + '\n')


ev = np.arange(4060, 4321) - Y0F
e_rows = S.row_edges(E, ev, 711, 791)  # the reading's own window, so the target's edge is the reading's edge


def mask_from(e_rows, shift=0, jitter=None):
    e = e_rows + shift
    if jitter is not None:
        e = e + jitter
    eo = np.empty(E.shape[0], np.int64)
    eo[:ev[0]] = e[0]
    eo[ev[0]:ev[-1] + 1] = e
    eo[ev[-1] + 1:] = e[-1]
    return (np.arange(E.shape[1])[None, :] >= eo[:, None]).astype(np.int8)


side = mask_from(e_rows)
rows = np.arange(4100, 4250) - Y0F
edges = S.row_edges(E, rows, 711, 791)
H = np.where(side == 1, B, E)
Ep = E.reshape(E.shape[0] // 2, 2, E.shape[1] // 2, 2).mean(axis=(1, 3))
Bp = B.reshape(B.shape[0] // 2, 2, B.shape[1] // 2, 2).mean(axis=(1, 3))


def up(Op, Hp):
    return H + np.repeat(np.repeat(Op - Hp, 2, 0), 2, 1)


def arm_plane(sidem, n=7, K=None, mode='cos'):
    """sidem: the RULE's mask (perhaps misplaced). The selection (which truth each coefficient takes: the fold's
    own choice in this model) always follows the true side."""
    sp = sidem[::2, ::2]
    sides = S.side_levels(sp, n)
    true_sides = S.side_levels(side[::2, ::2], n)
    pe = S.build(Ep, n, 'eng', sides if K is not None else None, K)
    pb = S.build(Bp, n, 'eng', sides if K is not None else None, K)
    m = side[::2, ::2].astype(np.float64)
    lap = []
    for k in range(n + 1):
        sel = (m > 0.5) if mode == 'thr' else (true_sides[k] == 1)
        lap.append(np.where(sel, pb[k], pe[k]))
        m = S.reduce_eng(m)
    Op = S.collapse(lap, 'eng', sides if K is not None else None, K)
    # the target on the plane grid uses the TRUE mask: the arm's error is read against it
    Hp = np.where(side[::2, ::2] == 1, Bp, Ep)
    return up(Op, Hp)


def read(img, label, ref=H, own_edges=False):
    ed = S.row_edges(img, rows, 711, 791) if own_edges else edges
    prof, lift, band, eyed, br, own = [], [], [], [], [], []
    for r, c in zip(rows, ed):
        hb = ref[r, c - 150:c - 100].mean()
        own.append(img[r, c - 32:c - 16].mean() - img[r, c - 150:c - 100].mean())
        prof.append([img[r, c + d] for d in DS])
        lift.append([(img[r, c + d] - ref[r, c + d]) / hb for d in DS])
        band.append(img[r, c - 32:c - 16].mean() - ref[r, c - 32:c - 16].mean())
        eyed.append(img[r, c - 150:c - 100].mean() - hb)
        br.append(img[r, c + 4:c + 41] / np.maximum(ref[r, c + 4:c + 41], 1e-6))
    p = np.median(np.array(prof), 0)
    li = np.median(np.array(lift), 0)
    brm = np.median(np.array(br), 0)
    say('%-26s band-hard %+.5f eye-hard %+.5f | bright +4..+40 mean ratio %.3f min %.3f | reviewer excess %.5f' % (
        label, float(np.mean(band)), float(np.mean(eyed)), float(brm.mean()), float(brm.min()), float(np.mean(own))))
    say('%-26s profile ' % '' + ' '.join('%7.4f' % v for v in p))
    say('%-26s lift    ' % '' + ' '.join('%+7.3f' % v for v in li))


say('d (px from the edge):              ' + ' '.join('%7d' % d for d in DS))
say('edges: reading median %d, mask median %d (frame columns)' % (int(np.median(edges)), int(np.median(e_rows))))
read(H, 'hard (target)')
read(E, 'E alone (eye frames)')
read(B, 'B alone (pronotum frames)')
read(TODAY, 'today Coff, own edges', own_edges=True)
read(WIN, 'window Cwin, own edges', own_edges=True)
say('-- engine form, plane grid, 7 bands')
read(arm_plane(side, 7, None, 'thr'), 'model thr n7')
read(arm_plane(side, 7, None, 'cos'), 'model cos n7')
for n in (3, 4, 5):
    read(arm_plane(side, n, None, 'cos'), 'model cos n%d (cap)' % n)
for K in (0, 1, 2, 3, 4, 5):
    read(arm_plane(side, 7, K), 'rule side K%d' % K)
say('-- controls of the rule (K2), mask misplaced; the today-model with the same mask beside it')
for sh in (-16, -8, -4, -2, 2, 4, 8, 16):
    sm = mask_from(e_rows, sh)
    read(arm_plane(sm, 7, 2), 'rule K2 mask %+d px' % sh)
rng = np.random.default_rng(7)
jit = rng.integers(-4, 5, size=e_rows.shape)
read(arm_plane(mask_from(e_rows, 0, jit), 7, 2), 'rule K2 mask jitter 4')
sm0 = np.zeros_like(side)
read(arm_plane(sm0, 7, 2), 'rule K2 no mask (= model)')
say('-- the one-sided rule: only the eye (near) side restricted, the bright side keeps ordinary operators')
S.ONLY = 0
for K in (1, 2, 3):
    read(arm_plane(side, 7, K), 'near-only K%d' % K)
for sh in (-16, -8, -4, 4, 8, 16):
    read(arm_plane(mask_from(e_rows, sh), 7, 2), 'near-only K2 mask %+d px' % sh)
S.ONLY = None
say('-- the post-fold form: today\'s model, then eye cells within reach of the step take the eye frames\' level-K '
    'Gaussian (full to R1 cells, ramp to 0 at R2), today\'s finer levels on top')


def arm_post(rule_side, K=2, R1=32, R2=48):
    from scipy import ndimage as ndi
    n = 7
    true_sides = S.side_levels(side[::2, ::2], n)
    pe, pb = S.build(Ep, n, 'eng'), S.build(Bp, n, 'eng')
    lap = [np.where(true_sides[k] == 1, pb[k], pe[k]) for k in range(n + 1)]
    gk_model = S.collapse(lap[K:], 'eng')
    gk_eye = S.gauss_levels(Ep, K, 'eng')[K]
    sk = rule_side[::2, ::2][::2 ** K, ::2 ** K]
    dist = ndi.distance_transform_edt(sk == 0)
    a = np.clip((R2 - dist) / (R2 - R1), 0, 1) * (sk == 0)
    Op = S.collapse(lap[:K] + [a * gk_eye + (1 - a) * gk_model], 'eng')
    Hp = np.where(side[::2, ::2] == 1, Bp, Ep)
    return up(Op, Hp)


for K in (1, 2, 3):
    read(arm_post(side, K, 32 * 2 ** (2 - K), 48 * 2 ** (2 - K)), 'post K%d' % K)
for sh in (-16, -8, -4, 4, 8, 16):
    read(arm_post(mask_from(e_rows, sh), 2), 'post K2 mask %+d px' % sh)
say('-- today and the window read on the common edges (found on E; registration as the reviewer\'s)')
read(TODAY, 'today Coff, common edges')
read(WIN, 'window Cwin, common edges')
out.close()

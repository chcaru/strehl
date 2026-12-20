"""qf-veilseam: the two-truth pyramid model on the close-up's eye edge (real frames), the reviewer's form and the
engine's form, and the seam rules.

    python -I seam_real.py <out.txt>

Truths (extract.py, luma, registered as the reviewer did): E = P41to52 (the eye's frames 41..52), B = P10to20
(the pronotum's own frames 10..20). A side mask says which truth a place should show (1 = bright side). Every arm
builds a pyramid of each truth, takes every coefficient from the side its cell lies on, and collapses. "hard" is
the pixel composite with no pyramid (the model's target). Readings on fixed edges found on E (veilblend's rule):
rows 4100..4250, eye level -150..-100 px, veil band -32..-16 px; absolute excess and the profile at 48/32/24/16.

Configurations:
  R  the reviewer's crop (rows 3972..4372, columns 407..919 of the frame), per-row side mask over its 400 rows.
  L  a 2560 x 2560 crop (rows 2900..5460, columns 0..2560: its left side is the frame's own border), 2-D side
     mask: per-row edges on E in rows 4060..4320 (median of 9 rows), held at the nearest such row outside.
     Grids: master px, or plane px (2 x 2 mean of master luma, as the fold runs on 4752 x 3168 planes; the
     plane result is read as hard composite + the plane difference repeated 2 x 2).
"""
import os
import sys
import time

import numpy as np
from scipy.ndimage import median_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

D = 'C:/strehl-scratch/impl/qf-veilseam/data'
Y0F, X0F = 2900, 0  # crop origin in frame coordinates
E_full = np.load(D + '/eye.npy').astype(np.float64)
B_full = np.load(D + '/bright.npy').astype(np.float64)
out = open(sys.argv[1], 'w')


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + '\n')


def blend(E, B, n, ops, sel_mode, side0, K=None):
    """sel_mode: 'thr' the reviewer's (the mask REDUCEd per level, threshold 0.5); 'cos' the side of each cell's
    centre sample; with K, side-restricted operators from level K (selection 'cos')."""
    sides = S.side_levels(side0, n)
    if K is not None:
        pe = S.build(E, n, ops, sides, K)
        pb = S.build(B, n, ops, sides, K)
    else:
        pe = S.build(E, n, ops)
        pb = S.build(B, n, ops)
    red, _ = S.OPS[ops]
    m = side0.astype(np.float64)
    lap = []
    for k in range(n + 1):
        sel = (m > 0.5) if sel_mode == 'thr' else (sides[k] == 1)
        lap.append(np.where(sel, pb[k], pe[k]))
        m = red(m)
    return S.collapse(lap, ops, sides if K is not None else None, K)


def soft_blend(E, B, n, ops, side0):
    """Burt and Adelson's spline: each level weighted by the Gaussian pyramid of the mask (no threshold)."""
    pe, pb = S.build(E, n, ops), S.build(B, n, ops)
    gm = S.gauss_levels(side0.astype(np.float64), n, ops)
    return S.collapse([gm[k] * pb[k] + (1 - gm[k]) * pe[k] for k in range(n + 1)], ops)


# ------------------------------------------------------------------ configuration R
r0, r1, c0, c1 = 3972 - Y0F, 4372 - Y0F, 751 - 344 - X0F, 751 + 168 - X0F
E, B = E_full[r0:r1, c0:c1], B_full[r0:r1, c0:c1]
edges_all = S.row_edges(E, np.arange(E.shape[0]), 304, 384)
side_R = (np.arange(E.shape[1])[None, :] >= edges_all[:, None]).astype(np.int8)
rows = np.arange(4100 - 3972, 4250 - 3972)
edges = edges_all[rows]
say('configuration R: reviewer crop %s, edge column median %d (frame %d)' % (E.shape, int(np.median(edges)),
                                                                         int(np.median(edges)) + 751 - 344))
say('  E alone        ', S.fmt(S.veil_read(E, rows, edges)))
say('  B alone        ', S.fmt(S.veil_read(B, rows, edges)))
hard = np.where(side_R == 1, B, E)
say('  hard           ', S.fmt(S.veil_read(hard, rows, edges)))
for ops in ('rev', 'eng'):
    for n in (3, 4, 5, 6, 7):
        say('  %s thr n%d     ' % (ops, n), S.fmt(S.veil_read(blend(E, B, n, ops, 'thr', side_R), rows, edges)))
    for n in (5, 7):
        say('  %s cos n%d     ' % (ops, n), S.fmt(S.veil_read(blend(E, B, n, ops, 'cos', side_R), rows, edges)))
        say('  %s soft n%d    ' % (ops, n), S.fmt(S.veil_read(soft_blend(E, B, n, ops, side_R), rows, edges)))
    for K in (1, 2, 3, 4):
        say('  %s side K%d n7 ' % (ops, K), S.fmt(S.veil_read(blend(E, B, 7, ops, 'cos', side_R, K), rows, edges)))

# ------------------------------------------------------------------ configuration L
t = time.time()
ev = np.arange(4060, 4321) - Y0F
e_rows = S.row_edges(E_full, ev, 700, 800)
e_rows = median_filter(e_rows, 9, mode='nearest')
e_of_row = np.empty(E_full.shape[0], np.int64)
e_of_row[:ev[0]] = e_rows[0]
e_of_row[ev[0]:ev[-1] + 1] = e_rows
e_of_row[ev[-1] + 1:] = e_rows[-1]
side_L = (np.arange(E_full.shape[1])[None, :] >= e_of_row[:, None]).astype(np.int8)
rowsL = np.arange(4100, 4250) - Y0F
edgesL = S.row_edges(E_full, rowsL, 711, 791)
say('\nconfiguration L: crop %s, mask edge median %d; reading edges median %d' % (
    E_full.shape, int(np.median(e_rows)), int(np.median(edgesL))))
hardL = np.where(side_L == 1, B_full, E_full)
say('  hard             ', S.fmt(S.veil_read(hardL, rowsL, edgesL)))
for ops in ('rev', 'eng'):
    for n in (5, 7, 8):
        say('  master %s thr n%d ' % (ops, n), S.fmt(S.veil_read(blend(E_full, B_full, n, ops, 'thr', side_L), rowsL,
                                                               edgesL)))
# plane grid
Ep = E_full.reshape(E_full.shape[0] // 2, 2, E_full.shape[1] // 2, 2).mean(axis=(1, 3))
Bp = B_full.reshape(B_full.shape[0] // 2, 2, B_full.shape[1] // 2, 2).mean(axis=(1, 3))
sp = side_L[::2, ::2]
Hp = np.where(sp == 1, Bp, Ep)


def plane_read(Op):
    d = np.repeat(np.repeat(Op - Hp, 2, 0), 2, 1)
    return S.veil_read(hardL + d, rowsL, edgesL)


say('  plane hard (control: must equal hard) ', S.fmt(plane_read(Hp)))
for n in (3, 4, 5, 6, 7):
    say('  plane eng thr n%d ' % n, S.fmt(plane_read(blend(Ep, Bp, n, 'eng', 'thr', sp))))
say('  plane eng cos n7 ', S.fmt(plane_read(blend(Ep, Bp, 7, 'eng', 'cos', sp))))
say('  plane eng soft n7', S.fmt(plane_read(soft_blend(Ep, Bp, 7, 'eng', sp))))
for K in (0, 1, 2, 3, 4):
    say('  plane eng side K%d n7' % K, S.fmt(plane_read(blend(Ep, Bp, 7, 'eng', 'cos', sp, K))))
say('elapsed %.1f s' % (time.time() - t))
out.close()

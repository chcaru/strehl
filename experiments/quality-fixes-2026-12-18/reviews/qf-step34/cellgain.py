"""Review of qf-step34: coherent gain by cell class (tilegain.py's per-cell sums), the banding measure redone on
it, and the worst 128 px tiles.

    python -I cellgain.py <out.txt> <label>=<tiles.npz>[:<k>] ...

Cells as the lane's audit: glint cells (any step-17 pixel over 0.8 linear, dilated by one cell) out; subject =
level over 4 x its 10th percentile; detailed = depth contrast > 0 and the mean of the arm's and step 17's B1
power in the top 30 % of subject cells; depth from the step-17 map (fill value and slab ends left out of the
distance classes). k = 2 for a step-34 arm (distance to its kept planes), 4 for step 68, 'odd' for the odd
planes' arm (kept planes 1, 3, ...).

Per class and band: p = sum P_arm / sum P_ref, g = sum <arm, ref> / sum P_ref, rho. Block bootstrap (8 x 8
cells, 400 draws) for "midway minus on-plane" of g. Worst tiles: the 128 px tiles with at least 16 detailed
cells, ranked by g over those cells (B1, then B0).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

RUNS = 'C:/strehl-scratch/impl/qf-step34/runs'
CELLS = 'C:/strehl-scratch/impl/qf-review-step34/cells/s17-giv.npz'
d17 = tifffile.imread(RUNS + '/s17-def/result.depth.tif').astype(np.float64)
v, c = np.unique(d17[0][d17[1] > 0], return_counts=True)
fill = v[np.argmax(c)]
depth, contrast = d17[0], d17[1]
end = (depth < 0.5) | (depth > 62.5)
filled = depth == fill
grad = np.load('C:/strehl-scratch/impl/qf-review-step34/grad.npy')
z = np.load(CELLS)
Lr, PKr = z['L'], z['PK']
glint = ndi.binary_dilation(PKr > 0.8, iterations=1)
subj = (Lr > 4 * np.percentile(Lr, 10)) & ~glint
hc, wc = depth.shape
BLK = 8
bid = (np.arange(hc)[:, None] // BLK) * ((wc + BLK - 1) // BLK) + (np.arange(wc)[None, :] // BLK)
nblk = bid.max() + 1
rng = np.random.default_rng(20261220)
W8 = np.array([np.bincount(rng.integers(0, nblk, nblk), minlength=nblk) for _ in range(400)])
out = []


def say(s=''):
    out.append(s)
    print(s, flush=True)


def dist(k):
    if k == 'odd':
        return np.abs((depth - 1) - 2 * np.round((depth - 1) / 2))
    return np.abs(depth - k * np.round(depth / k))


def gsum(C, P, m):
    num = np.bincount(bid[m], C[m], nblk)
    den = np.bincount(bid[m], P[m], nblk)
    return num.sum() / den.sum(), (W8 @ num) / np.maximum(W8 @ den, 1e-30)


for a in sys.argv[2:]:
    lab, rest = a.split('=', 1)
    path, k = (rest.rsplit(':', 1) if rest.rsplit(':', 1)[-1] in ('2', '4', 'odd') else (rest, '2'))
    k = k if k == 'odd' else int(k)
    t = np.load(path)
    Pr, Pa, Cx = t['cpref'], t['cparm'], t['ccross']
    have = np.isfinite(Pr[1]) & np.isfinite(Pa[1])
    mean1 = np.where(have, (Pa[1] + Pr[1]) / 2, np.nan)
    thr = np.nanpercentile(mean1[subj & have], 70)
    det = subj & have & (contrast > 0) & (mean1 > thr)
    inner = det & ~end & ~filled
    dk = dist(k)
    say('%s (%s, kept planes %s): detailed cells %d' % (lab, path.split('/')[-1], k, det.sum()))
    for i in range(3):
        P, A, C = Pr[i][det].sum(), Pa[i][det].sum(), Cx[i][det].sum()
        say('  B%d all detailed: p %.3f  g %.3f  rho %.3f' % (i, A / P, C / P, C / np.sqrt(A * P)))
    half = 1.0 if k in (2, 'odd') else 2.0
    on, mid = inner & (dk < 0.25), inner & (dk >= 0.75)
    for i in (0, 1):
        go, gob = gsum(Cx[i], Pr[i], on)
        gm, gmb = gsum(Cx[i], Pr[i], mid)
        say('  B%d coherent gain on a kept plane %.3f, midway %.3f: midway minus on %+.4f (SE %.4f; n %d / %d)' % (
            i, go, gm, gm - go, (gmb - gob).std(), on.sum(), mid.sum()))
    edges = np.linspace(0, half, 9)
    for i in (0, 1):
        row = []
        for j in range(8):
            mm = inner & (dk >= edges[j]) & (dk < edges[j + 1] + (1e-9 if j == 7 else 0))
            g, gb = gsum(Cx[i], Pr[i], mm)
            row.append('%.2f %.3f+-%.3f' % (edges[j], g, gb.std()))
        say('  B%d g by distance to the nearest kept plane: ' % i + '; '.join(row))
    dedges = [0.5, 8, 16, 24, 32, 40, 48, 56, 62.5]
    row = []
    for j in range(8):
        mm = inner & (depth >= dedges[j]) & (depth < dedges[j + 1])
        g, gb = gsum(Cx[1], Pr[1], mm)
        p = Pa[1][mm].sum() / Pr[1][mm].sum()
        row.append('%g-%g g %.3f p %.3f' % (dedges[j], dedges[j + 1], g, p))
    say('  B1 by depth: ' + '; '.join(row))
    # finest detail and steep surfaces, midway
    fine = inner & ((Pa[0] + Pr[0]) / 2 > np.nanpercentile(((Pa[0] + Pr[0]) / 2)[inner], 70))
    steep = inner & (grad >= np.nanpercentile(grad[inner], 75))
    for name, mm in (('finest third', fine), ('steep quarter', steep), ('finest and steep', fine & steep)):
        rr = []
        for i in (0, 1):
            g1, b1 = gsum(Cx[i], Pr[i], mm & (dk < 0.25))
            g2, b2 = gsum(Cx[i], Pr[i], mm & (dk >= 0.75))
            rr.append('B%d on %.3f mid %.3f diff %+.3f (SE %.3f)' % (i, g1, g2, g2 - g1, (b2 - b1).std()))
        say('  %s (n %d): %s' % (name, mm.sum(), '; '.join(rr)))
    # worst tiles
    TY, TX = (hc - 2) // 8, (wc - 2) // 8
    rows = []
    for ty in range(TY):
        for tx in range(TX):
            sl = (slice(2 + 8 * ty, 10 + 8 * ty), slice(2 + 8 * tx, 10 + 8 * tx))
            m = det[sl]
            if m.sum() < 16:
                continue
            g1 = Cx[1][sl][m].sum() / Pr[1][sl][m].sum()
            g0 = Cx[0][sl][m].sum() / Pr[0][sl][m].sum()
            p1 = Pa[1][sl][m].sum() / Pr[1][sl][m].sum()
            r0 = Cx[0][sl][m].sum() / np.sqrt(Pa[0][sl][m].sum() * Pr[0][sl][m].sum())
            mm = m & ~end[sl] & ~filled[sl]
            dmed = np.median(depth[sl][mm]) if mm.any() else np.nan
            midf = (dk[sl][mm] >= 0.75).mean() if mm.any() else np.nan
            rows.append((g1, g0, p1, r0, 32 + 128 * tx, 32 + 128 * ty, int(m.sum()), dmed, midf,
                         np.nanmedian(grad[sl][mm]) if mm.any() else np.nan))
    rows = np.array(rows)
    say('  tiles with >= 16 detailed cells: %d; g B1 p1 %.3f p5 %.3f p50 %.3f; g B0 p1 %.3f p5 %.3f p50 %.3f' % (
        len(rows), *np.percentile(rows[:, 0], [1, 5, 50]), *np.percentile(rows[:, 1], [1, 5, 50])))
    for col, name in ((0, 'B1'), (1, 'B0')):
        o = np.argsort(rows[:, col])[:6]
        say('  worst tiles by g %s: ' % name + '; '.join(
            '(x %d, y %d) gB1 %.3f gB0 %.3f pB1 %.3f rhoB0 %.3f n %d depth %.1f midway %.2f grad %.2f' % (
                r[4], r[5], r[0], r[1], r[2], r[3], r[6], r[7], r[8], r[9]) for r in rows[o]))
    np.save(path.replace('.npz', '-tilerows.npy'), rows)
open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')

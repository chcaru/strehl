"""Review of qf-step34: the banding measure, re-done on per-cell band powers (bands.py), with its noise.

    python -I phase.py <cells dir> <out.txt>

1. Reproduces the lane's "midway minus on-plane" (step-17 depth map, symmetric cell choice, glints out).
2. Its sampling error by a block bootstrap (blocks of 8 x 8 cells = 128 px, 400 draws), so a reading can be
   compared with the smallest planted banding it can tell from zero.
3. A finer reading: the B1 ratio in eight bins of distance to the nearest kept plane (0 .. 1 step-17 plane)
   and its slope, with the step-17 map and with step 34's own map x 2 as the depth.
4. The same against absolute depth (is the even loss even?), on steep cells, on the finest-detail cells.
5. Plants: what each reading gives for planted bandings of known size, so the smallest visible one can be
   set against the arm's error.
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

D = sys.argv[1]
RUNS = 'C:/strehl-scratch/impl/qf-step34/runs'
out = []


def say(s=''):
    out.append(s)
    print(s, flush=True)


def load(n):
    z = np.load(os.path.join(D, n + '.npz'))
    return z['P'], z['L'], z['PK']


d17 = tifffile.imread(RUNS + '/s17-def/result.depth.tif').astype(np.float64)
d34m = tifffile.imread(RUNS + '/s34-giv/result.depth.tif').astype(np.float64)


def fillval(d):
    v, c = np.unique(d[0][d[1] > 0], return_counts=True)
    return v[np.argmax(c)]


f17, f34 = fillval(d17), fillval(d34m)
depth, contrast = d17[0], d17[1]
filled = depth == f17
end = (depth < 0.5) | (depth > 62.5)
dep34 = np.where((d34m[1] >= 10) & (d34m[0] != f34), 2 * d34m[0], np.nan)
grad = np.load('C:/strehl-scratch/impl/qf-review-step34/grad.npy')


def dist(dep, k=2):
    return np.abs(dep - k * np.round(dep / k))


BLK = 8
hc, wc = depth.shape
bid = (np.arange(hc)[:, None] // BLK) * ((wc + BLK - 1) // BLK) + (np.arange(wc)[None, :] // BLK)
nblk = bid.max() + 1
rng = np.random.default_rng(20261220)
DRAWS = [rng.integers(0, nblk, nblk) for _ in range(400)]


def ratio_boot(P, Pr, m, band=1):
    """Power ratio sum(P)/sum(Pr) over mask m, and its block-bootstrap draws."""
    num = np.bincount(bid[m], P[band][m], nblk)
    den = np.bincount(bid[m], Pr[band][m], nblk)
    r = num.sum() / den.sum()
    bs = np.array([np.bincount(d, minlength=nblk) for d in DRAWS])  # weights per block
    rb = (bs @ num) / np.maximum(bs @ den, 1e-30)
    return r, rb


def masks(P, Pr, L, PK):
    glint = ndi.binary_dilation(PK > 0.8, iterations=1)
    subj = (L > 4 * np.percentile(L, 10)) & ~glint
    mean1 = (P[1] + Pr[1]) / 2
    det = subj & (contrast > 0) & (mean1 > np.percentile(mean1[subj], 70))
    mean0 = (P[0] + Pr[0]) / 2
    smooth = subj & (mean0 < np.percentile(mean0[subj], 30)) & (L > np.percentile(L[subj], 25)) & (
        L < np.percentile(L[subj], 75))
    return subj, det, smooth


def analyse(lab, arm, ref, k=2, full=True):
    P, _, _ = load(arm)
    Pr, Lr, PKr = load(ref)
    subj, det, smooth = masks(P, Pr, Lr, PKr)
    inner = det & ~end & ~filled
    dk = dist(depth, k)
    say('%s (%s against %s, keep every %d):' % (lab, arm, ref, k))
    r = [ratio_boot(P, Pr, det, b)[0] for b in range(3)]
    say('  all detailed n %d: B0 %.3f B1 %.3f B2 %.3f; smooth n %d: B0 %.3f' % (
        det.sum(), *r, smooth.sum(), ratio_boot(P, Pr, smooth, 0)[0]))
    on, mid = inner & (dk < 0.25), inner & (dk >= 0.75)
    ro, rob = ratio_boot(P, Pr, on)
    rm, rmb = ratio_boot(P, Pr, mid)
    diff, db = rm - ro, rmb - rob
    say('  midway minus on-plane B1 (step-17 map): %+.4f, bootstrap SE %.4f, 95%% interval %+.4f .. %+.4f (on n %d, mid n %d)' % (
        diff, db.std(), *np.percentile(db, [2.5, 97.5]), on.sum(), mid.sum()))
    res = {'diff': diff, 'se': db.std()}
    # B0 too
    ro0, rob0 = ratio_boot(P, Pr, on, 0)
    rm0, rmb0 = ratio_boot(P, Pr, mid, 0)
    say('  midway minus on-plane B0 (step-17 map): %+.4f, SE %.4f' % (rm0 - ro0, (rmb0 - rob0).std()))
    if not full:
        return res
    # with step 34's own map as the depth
    if k == 2:
        ok34 = np.isfinite(dep34)
        dk34 = dist(np.where(ok34, dep34, 0), k)
        on2, mid2 = inner & ok34 & (dk34 < 0.25), inner & ok34 & (dk34 >= 0.75)
        a, ab = ratio_boot(P, Pr, on2)
        b, bb = ratio_boot(P, Pr, mid2)
        say('  midway minus on-plane B1 (step 34 own map x 2): %+.4f, SE %.4f (on n %d, mid n %d)' % (
            b - a, (bb - ab).std(), on2.sum(), mid2.sum()))
        # both maps agree on the class
        on3, mid3 = on & ok34 & (dk34 < 0.25), mid & ok34 & (dk34 >= 0.75)
        a, ab = ratio_boot(P, Pr, on3)
        b, bb = ratio_boot(P, Pr, mid3)
        say('  midway minus on-plane B1 (both maps agree on the class): %+.4f, SE %.4f (on n %d, mid n %d)' % (
            b - a, (bb - ab).std(), on3.sum(), mid3.sum()))
        res['agree'] = (b - a, (bb - ab).std())
    # eight distance bins and the slope
    edges = np.linspace(0, k / 2, 9)
    vals = []
    for i in range(8):
        mm = inner & (dk >= edges[i]) & (dk < edges[i + 1] + (1e-9 if i == 7 else 0))
        rr, rb = ratio_boot(P, Pr, mm)
        vals.append((rr, rb.std(), mm.sum()))
    say('  B1 ratio by distance to the nearest kept plane (step-17 planes): ' + '; '.join(
        '%.2f-%.2f %.3f+-%.3f (n %d)' % (edges[i], edges[i + 1], *vals[i]) for i in range(8)))
    # depth bins
    dedges = [0.5, 8, 16, 24, 32, 40, 48, 56, 62.5]
    row = []
    for i in range(8):
        mm = inner & (depth >= dedges[i]) & (depth < dedges[i + 1])
        rr, rb = ratio_boot(P, Pr, mm)
        row.append('%g-%g %.3f+-%.3f (n %d)' % (dedges[i], dedges[i + 1], rr, rb.std(), mm.sum()))
    say('  B1 ratio by depth (step-17 plane): ' + '; '.join(row))
    # steep and fine
    gq = np.nanpercentile(grad[inner], 75)
    steep = inner & (grad >= gq)
    fine = inner & ((P[0] + Pr[0]) / 2 > np.percentile(((P[0] + Pr[0]) / 2)[inner], 70))
    for name, mm in (('steep (depth gradient >= p75 %.2f plane/cell)' % gq, steep), ('finest (B0 top 30 %)', fine),
                     ('steep and finest', steep & fine)):
        a, ab = ratio_boot(P, Pr, mm & (dk < 0.25))
        b, bb = ratio_boot(P, Pr, mm & (dk >= 0.75))
        r0 = ratio_boot(P, Pr, mm, 0)[0]
        r1 = ratio_boot(P, Pr, mm, 1)[0]
        say('  %s n %d: B0 %.3f B1 %.3f; midway minus on B1 %+.4f SE %.4f' % (name, mm.sum(), r0, r1, b - a,
                                                                              (bb - ab).std()))
    return res


say('== real arms, given cutoff (against s17-giv)')
r34 = analyse('step 34 given', 's34-giv', 's17-giv')
r68 = analyse('step 68 given', 's68-giv', 's17-giv', k=4)
analyse('step 68 given, step-34 phase', 's68-giv', 's17-giv', k=2, full=False)
say('== real arms, restoration off (against s17-off)')
analyse('step 34 off', 's34-off', 's17-off')
analyse('step 68 off', 's68-off', 's17-off', k=4)
say('== plants made from s17-giv (against s17-giv)')
say('(blur: variance-matched Gaussian everywhere; step:a: a px only where the step-17 map puts a cell 0.75 plane or')
say(' more from a step-34 plane, the lane\'s plant; band:a: a x distance px, distance from <truth>: d17 = the map the')
say(' measure uses, d34 = step 34\'s own map x 2 where it measured, an independent estimate of where focus lies)')
for p in ('p-warp-scale', 'p-warp-shift', 'p-blur02', 'p-blur03', 'p-blur04', 'p-blur05', 'p-step07-d17', 'p-band03-d17', 'p-band05-d17', 'p-band07-d17',
          'p-band03-d34', 'p-band05-d34', 'p-band07-d34', 'p-band10-d34'):
    if os.path.exists(os.path.join(D, p + '.npz')):
        analyse(p, p, 's17-giv', full=p in ('p-band05-d34', 'p-band07-d34'))
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')

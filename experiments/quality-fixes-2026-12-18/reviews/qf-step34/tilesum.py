"""Review of qf-step34: summarise tilegain.py outputs; list the worst tiles.

    python -I tilesum.py <out.txt> <label>=<tiles.npz> ...

Tiles: 128 px, glint-free (no reference pixel with linear luma over 0.8 in the tile), detailed (reference B1
power in the top 40 % of glint-free subject tiles). Sums over tiles (power-weighted) and the tile distribution.
Depth per tile from the step-17 depth map (median of its 8 x 8 cells), with the fraction of the tile's measured
cells lying 0.75 plane or more from a step-34 plane ("midway") and the median depth gradient ("steep").
"""
import sys

import numpy as np
import tifffile

RUNS = 'C:/strehl-scratch/impl/qf-step34/runs'
d17 = tifffile.imread(RUNS + '/s17-def/result.depth.tif').astype(np.float64)
v, c = np.unique(d17[0][d17[1] > 0], return_counts=True)
fill = v[np.argmax(c)]
meas = (d17[1] > 0) & (d17[0] != fill)
grad = np.load('C:/strehl-scratch/impl/qf-review-step34/grad.npy')
dist2 = np.abs(d17[0] - 2 * np.round(d17[0] / 2))
out = []


def say(s=''):
    out.append(s)
    print(s, flush=True)


def tile_depth(iy, ix):
    sl = (slice(2 + 8 * iy, 10 + 8 * iy), slice(2 + 8 * ix, 10 + 8 * ix))
    m = meas[sl]
    if m.sum() < 8:
        return np.nan, np.nan, np.nan
    return np.median(d17[0][sl][m]), (dist2[sl][m] >= 0.75).mean(), np.nanmedian(grad[sl][m])


base = None
for a in sys.argv[2:]:
    lab, path = a.split('=', 1)
    z = np.load(path)
    pref, parm, cross = z['pref'], z['parm'], z['cross']
    peak, level, shift = z['peak'], z['level'], z['shift']
    ok = np.isfinite(pref[1]) & (peak <= 0.8) & (level > 4 * np.nanpercentile(level, 10) ** 1)
    thr = np.nanpercentile(pref[1][ok], 60)
    det = ok & (pref[1] >= thr)
    say('%s (%s): detailed glint-free tiles %d' % (lab, path.split('/')[-1], det.sum()))
    for i in range(3):
        P, A, C = pref[i][det].sum(), parm[i][det].sum(), cross[i][det].sum()
        g = cross[i][det] / pref[i][det]
        say('  B%d: power ratio p %.3f  coherent gain g %.3f  rho %.3f  | per tile g p5 %.3f p50 %.3f' % (
            i, A / P, C / P, C / np.sqrt(A * P), *np.percentile(g, [5, 50])))
    sh = shift[:, det]
    say('  registration shift (arm to step 17, px): y median %+.3f p5 %+.3f p95 %+.3f; x median %+.3f p5 %+.3f p95 %+.3f' % (
        np.median(sh[0]), *np.percentile(sh[0], [5, 95]), np.median(sh[1]), *np.percentile(sh[1], [5, 95])))
    # worst tiles by coherent gain in B1 and in B0
    for i in (1, 0):
        g = np.where(det, cross[i] / np.where(det, pref[i], 1), np.inf)
        idx = np.argsort(g.ravel())[:8]
        rows = []
        for j in idx:
            iy, ix = divmod(j, g.shape[1])
            dd, mid, gr = tile_depth(iy, ix)
            rows.append('(x %d, y %d) g %.3f p %.3f rho %.3f depth %.1f midway %.2f grad %.2f' % (
                32 + 128 * ix, 32 + 128 * iy, g[iy, ix], parm[i][iy, ix] / pref[i][iy, ix],
                cross[i][iy, ix] / np.sqrt(parm[i][iy, ix] * pref[i][iy, ix]), dd, mid, gr))
        say('  worst 8 tiles by g in B%d: ' % i + '; '.join(rows))
    # g against the tile's midway fraction and steepness (B0 and B1)
    T = [(iy, ix) for iy, ix in zip(*np.nonzero(det))]
    info = np.array([tile_depth(iy, ix) for iy, ix in T])
    for i in (0, 1):
        gi = np.array([cross[i][t] / pref[i][t] for t in T])
        okk = np.isfinite(info[:, 1])
        mid = info[:, 1]
        steep = info[:, 2]
        hi, lo = okk & (mid >= 0.5), okk & (mid <= 0.1)
        st = okk & (steep >= np.nanpercentile(steep[okk], 75))
        say('  B%d coherent gain, tiles mostly midway (>= 50 %% of cells, n %d) %.3f; mostly on a kept plane (<= 10 %%, n %d) %.3f; steepest quarter (n %d) %.3f, of them mostly midway (n %d) %.3f' % (
            i, hi.sum(), np.median(gi[hi]), lo.sum(), np.median(gi[lo]), st.sum(), np.median(gi[st]),
            (st & hi).sum(), np.median(gi[st & hi]) if (st & hi).any() else np.nan))
    np.save(path.replace('.npz', '-detmask.npy'), det)
open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')

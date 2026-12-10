"""The footprint of per-plane gains in a master: master B over master A against the depth map.

  python footprint.py <out prefix> <render dir A> <render dir B> <factor json of B> [--kernel K.json] [--fit-kernel]
                      [--scale PCT]

A and B are two renders of one stack (render.py --master) that differ only in the per-plane factors the
diagnostic engine divided the groups by (mkgains.py's <out>.json: `factor`, by plane; A's factors are 1
unless --factor-a). Per depth-map cell (16 x 16 sensor px): green of B over green of A, where A is lit
(above 2 % of its 99.5th percentile). The depth map (A's result.depth.tif, page 0: fractional index into
the stacked frames) gives each cell's plane d.

Model: ratio - 1 = sum over planes k of K(d - k) * (q_k - 1), q_k = 1 / factor_k (what plane k's samples
were multiplied by), K the fold's mixing of planes along depth at the scale of the mean level.
  --fit-kernel   B is a delta plant (a few planes scaled, far apart): bin (ratio - 1) / (q - 1) by d - k for
                 the planted planes, write K.json (bins of 0.25 plane over +-10).
  --kernel       predict the ratio with a stored K and report correlation, slope and residual against the
                 measured ratio, and against 200 placebos (the series shuffled across planes).
Always: rms, percentiles and largest values of ratio - 1 over lit cells with a depth peak; the gradient of
the ratio between neighbouring cells (how sharp the footprint is); maps <prefix>-ratio.png (diverging,
+-SCALE %, default 3) and <prefix>-pred.png.
"""
import argparse
import json
import pathlib

import numpy as np
import tifffile
from PIL import Image

CELL = 16


def cells_of(master, shape_cells):
    """Green of the master, block-meaned onto the depth grid (the master is the central crop of the frame)."""
    g = master[..., 1] if master.ndim == 3 else master
    H, W = g.shape
    ny, nx = shape_cells
    fy, fx = ny * CELL, nx * CELL
    oy, ox = (fy - H) // 2, (fx - W) // 2
    full = np.full((fy, fx), np.nan, np.float32)
    full[oy:oy + H, ox:ox + W] = g
    with np.errstate(invalid='ignore'):
        return np.nanmean(full.reshape(ny, CELL, nx, CELL), axis=(1, 3))


def diverging(v, scale):
    t = np.clip(v / scale, -1, 1)
    r = np.where(t > 0, 1.0, 1.0 + t)
    b = np.where(t < 0, 1.0, 1.0 - t)
    g = 1.0 - np.abs(t)
    img = np.stack([r, g, b], -1)
    img[~np.isfinite(v)] = 0.25
    return (img * 255 + 0.5).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('a')
    ap.add_argument('b')
    ap.add_argument('factors')
    ap.add_argument('--factor-a')
    ap.add_argument('--kernel')
    ap.add_argument('--fit-kernel', action='store_true')
    ap.add_argument('--scale', type=float, default=3.0)
    ap.add_argument('--drop-demoted', action='store_true')
    a = ap.parse_args()
    A, B = pathlib.Path(a.a), pathlib.Path(a.b)
    with tifffile.TiffFile(A / 'result.depth.tif') as t:
        depth, contrast = t.pages[0].asarray(), t.pages[1].asarray()
    meta = json.load(open(A / 'result.depth.json'))
    frames = [f.split('.')[0] for f in meta['frames']]
    # The master is the field of view scaled by the coverage factor about the centre and resampled to the
    # full size; the depth map is on the unscaled plane. Bring the depth map onto the master's cells.
    import re
    log = (A / 'log.txt').read_text(encoding='utf-8', errors='replace')
    m = re.search(r'field of view scaled to ([0-9.]+)', log)
    cover = float(m.group(1)) if m else 1.0
    ny, nx = depth.shape
    jj = np.clip(np.round((ny - 1) / 2 + (np.arange(ny) - (ny - 1) / 2) * cover).astype(int), 0, ny - 1)
    ii = np.clip(np.round((nx - 1) / 2 + (np.arange(nx) - (nx - 1) / 2) * cover).astype(int), 0, nx - 1)
    depth, contrast = depth[np.ix_(jj, ii)], contrast[np.ix_(jj, ii)]
    # groups the engine demoted to member 1 are not assembled, so the diagnostic factor does not reach them
    logb = (B / 'log.txt').read_text(encoding='utf-8', errors='replace')
    demoted = sorted(set(int(v) for v in re.findall(r'frame (\d+) demoted to member 1', logb)))
    fj = json.load(open(a.factors))
    fac = {f.split('.')[0]: c for f, c in zip(fj['files'], fj['factor'])}
    q = np.array([1.0 / fac.get(f, 1.0) for f in frames])
    if a.drop_demoted:      # only if the per-plane responses show the factor did not reach them
        for k in demoted:
            if k < len(q):
                q[k] = 1.0
    if a.factor_a:
        ja = json.load(open(a.factor_a))
        fa = {f.split('.')[0]: c for f, c in zip(ja['files'], ja['factor'])}
        q = q * np.array([fa.get(f, 1.0) for f in frames])
    ga = cells_of(tifffile.imread(A / 'master.tiff'), depth.shape)
    gb = cells_of(tifffile.imread(B / 'master.tiff'), depth.shape)
    lit = np.isfinite(ga) & np.isfinite(gb) & (ga > 0.02 * np.nanpercentile(ga, 99.5))
    ok = lit & (contrast > 0)
    ratio = np.where(lit, gb / np.where(lit, ga, 1.0), np.nan)
    v = ratio - 1
    res = {'a': str(A), 'b': str(B), 'frames': len(frames), 'coverage': cover, 'demoted': demoted, 'cells_lit': int(lit.sum()), 'cells_with_depth': int(ok.sum()),
           'series_rms': float(np.std(q)), 'series_p2p': float(q.max() - q.min()),
           'series_neighbour_step_rms': float(np.sqrt(np.mean(np.diff(q) ** 2)))}
    x = v[ok]
    res.update({'ratio_rms': float(np.sqrt(np.mean((x - x.mean()) ** 2))), 'ratio_mean': float(x.mean()),
                'ratio_p1': float(np.percentile(x, 1)), 'ratio_p99': float(np.percentile(x, 99)),
                'ratio_min': float(x.min()), 'ratio_max': float(x.max())})
    both = ok[:, 1:] & ok[:, :-1]
    gx = np.abs(v[:, 1:] - v[:, :-1])[both]
    res.update({'cell_step_median': float(np.median(gx)), 'cell_step_p99': float(np.percentile(gx, 99)),
                'cell_step_max': float(gx.max())})
    # all-lit statistics too (ground and filled cells included)
    xl = v[lit]
    res['ratio_rms_all_lit'] = float(np.sqrt(np.mean((xl - xl.mean()) ** 2)))
    bins = np.arange(-10, 10.0001, 0.25)
    centres = 0.5 * (bins[1:] + bins[:-1])
    if a.fit_kernel:
        hit = np.nonzero(np.abs(q - 1) > 1e-6)[0]
        num = np.zeros(len(centres))
        cnt = np.zeros(len(centres))
        for k in hit:
            dz = depth[ok] - k
            idx = np.digitize(dz, bins) - 1
            use = (idx >= 0) & (idx < len(centres))
            np.add.at(num, idx[use], v[ok][use] / (q[k] - 1))
            np.add.at(cnt, idx[use], 1)
        K = np.where(cnt > 50, num / np.maximum(cnt, 1), 0.0)
        per = {}
        for k in hit:      # each planted plane's own response where it is in focus (|d - k| < 0.5)
            sel = ok & (np.abs(depth - k) < 0.5)
            per[int(k)] = (int(sel.sum()), float(np.mean(v[sel] / (q[k] - 1))) if sel.sum() else float('nan'))
        print('  response at each planted plane (cells, mean (ratio - 1) / plant):', ' '.join('%d: %d, %.2f' % (k, n, r) for k, (n, r) in per.items()),
              '| demoted list holds:', [k for k in per if k in demoted])
        res['kernel'] = {'centres': centres.tolist(), 'K': K.tolist(), 'count': cnt.tolist(), 'planted': hit.tolist(),
                         'sum_at_integer_spacing': float(K.sum() * 0.25), 'peak': float(K.max()),
                         'fwhm_planes': float((K > 0.5 * K.max()).sum() * 0.25)}
        json.dump(res['kernel'], open(a.out + '-kernel.json', 'w'))
        print('kernel: peak %.3f, integral %.3f (1 = every band follows its plane), FWHM %.2f planes'
              % (res['kernel']['peak'], res['kernel']['sum_at_integer_spacing'], res['kernel']['fwhm_planes']))
        print('  K(dz):', ' '.join('%+.1f:%.2f' % (c, k) for c, k in zip(centres[::2], K[::2]) if abs(c) <= 6))
    pred = None
    if a.kernel or a.fit_kernel:
        kj = res['kernel'] if a.fit_kernel else json.load(open(a.kernel))
        kc, kk = np.array(kj['centres']), np.array(kj['K'])

        def predict(series):
            p = np.zeros(depth.shape)
            for k in range(len(series)):
                if abs(series[k] - 1) < 1e-9:
                    continue
                p += np.interp(depth - k, kc, kk, left=0.0, right=0.0) * (series[k] - 1)
            return p

        pred = predict(q)
        y, p = v[ok], pred[ok]
        slope = float(np.polyfit(p, y, 1)[0])
        corr = float(np.corrcoef(p, y)[0, 1])
        resid = float(np.sqrt(np.mean((y - p) ** 2)))
        rng = np.random.default_rng(5)
        pc = []
        for _ in range(200):
            pp = predict(rng.permutation(q))[ok]
            pc.append(float(np.corrcoef(pp, y)[0, 1]))
        res.update({'pred_slope': slope, 'pred_corr': corr, 'pred_resid_rms': resid, 'pred_rms': float(p.std()),
                    'placebo_corr_p95_abs': float(np.percentile(np.abs(pc), 95)), 'placebo_corr_max_abs': float(np.max(np.abs(pc)))})
        print('prediction: corr %.3f slope %.3f residual rms %.5f (measured rms %.5f, predicted rms %.5f); placebo |corr| p95 %.3f max %.3f'
              % (corr, slope, resid, res['ratio_rms'], res['pred_rms'], res['placebo_corr_p95_abs'], res['placebo_corr_max_abs']))
    print('series: rms %.4f p2p %.4f neighbour step rms %.4f | ratio - 1 over %d cells: rms %.5f p1 %+.4f p99 %+.4f min %+.4f max %+.4f | cell-to-cell step median %.5f p99 %.5f max %.4f'
          % (res['series_rms'], res['series_p2p'], res['series_neighbour_step_rms'], res['cells_with_depth'], res['ratio_rms'],
             res['ratio_p1'], res['ratio_p99'], res['ratio_min'], res['ratio_max'], res['cell_step_median'], res['cell_step_p99'],
             res['cell_step_max']))
    # the developed photograph (result.tiff, the engine's --srgb output): difference in 8-bit codes per cell
    ra, rb = A / 'result.tiff', B / 'result.tiff'
    if ra.exists() and rb.exists():
        ia, ib = tifffile.imread(ra), tifffile.imread(rb)
        top = 255.0 / float(np.iinfo(ia.dtype).max) if np.issubdtype(ia.dtype, np.integer) else 255.0
        ca = cells_of(ia.astype(np.float32) * top, depth.shape)
        cb = cells_of(ib.astype(np.float32) * top, depth.shape)
        dc = (cb - ca)[ok]
        res.update({'codes_rms': float(np.sqrt(np.mean((dc - dc.mean()) ** 2))), 'codes_p1': float(np.percentile(dc, 1)),
                    'codes_p99': float(np.percentile(dc, 99)), 'codes_min': float(dc.min()), 'codes_max': float(dc.max()),
                    'codes_level_median': float(np.median(ca[ok]))})
        print('developed photograph, green, 8-bit codes per cell: difference rms %.2f p1 %+.2f p99 %+.2f min %+.2f max %+.2f (median level %.0f)'
              % (res['codes_rms'], res['codes_p1'], res['codes_p99'], res['codes_min'], res['codes_max'], res['codes_level_median']))
    Image.fromarray(diverging(100 * np.where(lit, v, np.nan), a.scale)).save(a.out + '-ratio.png')
    if pred is not None:
        Image.fromarray(diverging(100 * np.where(ok, pred, np.nan), a.scale)).save(a.out + '-pred.png')
    # orientation: A's green on the cell grid, sRGB-ish
    t = np.clip(ga / np.nanpercentile(ga, 99.5), 0, 1)
    t = np.where(np.isfinite(t), t, 0) ** (1 / 2.2)
    Image.fromarray((t * 255 + 0.5).astype(np.uint8)).save(a.out + '-a.png')
    json.dump(res, open(a.out + '.json', 'w'))


if __name__ == '__main__':
    main()

"""A footprint test that needs only ONE ordinary master: does its brightness follow the lamp's series along depth?

  python contour.py <out json> <render dir> <kernel json> <series json> [--lag 4 8 16] [--which wander|g]
                    [--factors F.json]

The master's green on the depth map's cells (16 px), M; the depth map d; the measured level series of the
stack (series.py: `wander` by default, or the whole level `g`), w_k; the fold's mixing kernel K from a
delta plant (footprint.py --fit-kernel). Prediction of the footprint at a cell: P = sum_k K(d - k) w_k.
For pairs of lit cells L cells apart (horizontally and vertically) with a depth peak in both:
    ln M_1 - ln M_2  =  (scene)  +  T (P_1 - P_2)
T is fitted by least squares through the origin over all pairs (the scene term is noise for this
regression: it does not know the lamp), with a Huber reweighting, and compared with 300 placebos in which
the series is shuffled across planes (same values, wrong planes). T = 1 means the master carries the whole
predicted footprint; T = 0 none. --factors: the series the diagnostic engine removed or planted in this
render (mkgains json), applied on top (so an equalised render should read T near 0 and a planted one near 1
against its own planted series).
"""
import argparse
import json
import pathlib
import re

import numpy as np
import tifffile

CELL = 16


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('render')
    ap.add_argument('kernel')
    ap.add_argument('series')
    ap.add_argument('--lag', type=int, nargs='+', default=[4, 8, 16])
    ap.add_argument('--which', default='wander')
    ap.add_argument('--planted', help='use this mkgains json\'s planted series (minus 1) as w instead of the measured one')
    a = ap.parse_args()
    R = pathlib.Path(a.render)
    with tifffile.TiffFile(R / 'result.depth.tif') as t:
        depth, contrast = t.pages[0].asarray(), t.pages[1].asarray()
    meta = json.load(open(R / 'result.depth.json'))
    frames = [f.split('.')[0] for f in meta['frames']]
    log = (R / 'log.txt').read_text(encoding='utf-8', errors='replace')
    m = re.search(r'field of view scaled to ([0-9.]+)', log)
    cover = float(m.group(1)) if m else 1.0
    ny, nx = depth.shape
    jj = np.clip(np.round((ny - 1) / 2 + (np.arange(ny) - (ny - 1) / 2) * cover).astype(int), 0, ny - 1)
    ii = np.clip(np.round((nx - 1) / 2 + (np.arange(nx) - (nx - 1) / 2) * cover).astype(int), 0, nx - 1)
    depth, contrast = depth[np.ix_(jj, ii)], contrast[np.ix_(jj, ii)]
    g = tifffile.memmap(R / 'master.tiff')[..., 1]
    M = np.array(g[:ny * CELL, :nx * CELL]).reshape(ny, CELL, nx, CELL).mean((1, 3))
    lit = (M > 0.02 * np.percentile(M, 99.5)) & (contrast > 0)
    lm = np.log(np.where(lit, M, 1.0))
    sj = json.load(open(a.series))
    if a.planted:
        pj = json.load(open(a.planted))
        w_by = {f.split('.')[0]: v - 1.0 for f, v in zip(pj['files'], pj['planted'])}
    else:
        e = sj['estimators']['med']
        vals = np.array(e['wander']) if a.which == 'wander' else np.log(np.array(e['g']))
        w_by = {f.split('.')[0]: v for f, v in zip(sj['files'], vals)}
    w = np.array([w_by.get(f, 0.0) for f in frames])
    w = w - w.mean()
    kj = json.load(open(a.kernel))
    kc, kk = np.array(kj['centres']), np.array(kj['K'])
    # the kernel as weights of each plane at each cell: (planes) loop is cheap on a 396 x 594 grid
    W = [np.interp(depth - k, kc, kk, left=0.0, right=0.0) for k in range(len(frames))]

    def predict(series):
        p = np.zeros(depth.shape)
        for k in range(len(series)):
            p += W[k] * series[k]
        return p

    def fit(P, lag):
        xs, ys = [], []
        for dy, dx in ((0, lag), (lag, 0)):
            a1 = (slice(0, ny - dy), slice(0, nx - dx))
            a2 = (slice(dy, ny), slice(dx, nx))
            ok = lit[a1] & lit[a2]
            xs.append((P[a1] - P[a2])[ok])
            ys.append((lm[a1] - lm[a2])[ok])
        x, y = np.concatenate(xs), np.concatenate(ys)
        wt = np.ones_like(y)
        for _ in range(4):
            T = float((wt * x * y).sum() / max((wt * x * x).sum(), 1e-30))
            r = y - T * x
            s = 1.4826 * np.median(np.abs(r)) + 1e-12
            wt = 1.0 / np.maximum(1.0, np.abs(r) / (2.0 * s))
        return T, len(x), float(x.std())

    rng = np.random.default_rng(9)
    res = {'render': str(R), 'series_rms': float(w.std()), 'lags': {}}
    P = predict(w)
    res['predicted_footprint_rms'] = float(P[lit].std())
    res['predicted_footprint_p2p'] = float(np.percentile(P[lit], 99.5) - np.percentile(P[lit], 0.5))
    print('series rms %.4f -> predicted footprint over lit cells: rms %.4f, 0.5-99.5 %% range %.4f' % (w.std(), res['predicted_footprint_rms'], res['predicted_footprint_p2p']))
    shuffles = [predict(rng.permutation(w)) for _ in range(300)]
    for lag in a.lag:
        T, n, sx = fit(P, lag)
        pl = np.array([fit(Q, lag)[0] for Q in shuffles])
        z = (T - pl.mean()) / (pl.std() + 1e-12)
        res['lags'][str(lag)] = {'T': T, 'pairs': n, 'predicted_difference_rms': sx, 'placebo_mean': float(pl.mean()),
                                 'placebo_sd': float(pl.std()), 'z': float(z)}
        print('lag %2d cells (%4d px): T = %+.3f over %d pairs (predicted difference rms %.4f); placebo %+.3f +- %.3f; z = %+.1f'
              % (lag, lag * CELL, T, n, sx, pl.mean(), pl.std(), z))
    json.dump(res, open(a.out, 'w'))


if __name__ == '__main__':
    main()

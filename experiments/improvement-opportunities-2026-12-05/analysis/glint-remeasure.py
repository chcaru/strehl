"""Second measurement of the glint tracks on red and green photosites together.

  python glint-remeasure.py <cache folder> <glints.npz> <out.npz>

The first pass normalised every colour to green and so needed a blue gain; on the green scarab
the glints carry almost no blue (blue over green is under 0.02 for four tracks in five), and only
3 % of tracks got an all-site measurement. Here blue photosites get weight zero and red ones are
divided by the glint's own red/green ratio: three sites in four, which still samples a glint in
focus (control below). A track with no usable red ratio is measured on green alone and flagged.

Control (printed first): synthetic Gaussians read on the three-in-four lattice.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np

spec = importlib.util.spec_from_file_location('gt', pathlib.Path(__file__).with_name('glint-track.py'))
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)
HALF, YY, XX = gt.HALF, gt.YY, gt.XX


def control(rng):
    n = 400
    rows = []
    for cyy, cxx, cyx in ((0.6, 0.6, 0.0), (1.0, 0.7, 0.2), (0.45, 0.45, 0.0), (2.5, 2.5, 0.0)):
        oy, ox = rng.uniform(-0.5, 0.5, n).astype(np.float32), rng.uniform(-0.5, 0.5, n).astype(np.float32)
        det = cyy * cxx - cyx * cyx
        dy, dx = YY[None] - oy[:, None, None], XX[None] - ox[:, None, None]
        img = 600 * np.exp(-0.5 * (cxx * dy * dy + cyy * dx * dx - 2 * cyx * dy * dx) / det)
        img = rng.poisson(np.maximum(img, 0) * 4 + 8).astype(np.float32) / 4 - 2
        img -= np.median(img[:, gt.RING], axis=1)[:, None, None]
        py, px = rng.integers(0, 2, n), rng.integers(0, 2, n)
        blue = (((YY.astype(int)[None] + py[:, None, None]) % 2) == 1) & (((XX.astype(int)[None] + px[:, None, None]) % 2) == 1)
        cen, C, S, ok = gt.adaptive(img, ~blue, np.zeros(n, np.float32), np.zeros(n, np.float32))
        rows.append({'truth': [cyy, cxx, cyx], 'read_median': np.median(C[ok], 0).round(3).tolist(),
                     'read_scatter': C[ok].std(0).round(3).tolist(), 'ok': int(ok.sum()),
                     'centroid_rms': float(np.sqrt(((cen[ok] - np.stack([oy, ox], 1)[ok]) ** 2).mean()))})
    return rows


def main():
    cache = pathlib.Path(sys.argv[1])
    d = np.load(sys.argv[2])
    out = sys.argv[3]
    meta = json.loads((cache / 'meta.json').read_text())
    cube = np.load(cache / 'cube.npy', mmap_mode='r')
    F = len(meta['frames'])
    shape = cube.shape[1:]
    black = meta['black'][0]
    pat, cols = np.array(meta['pattern']), meta['colours']
    letter = np.array([[cols[pat[0, 0]], cols[pat[0, 1]]], [cols[pat[1, 0]], cols[pat[1, 1]]]])
    ctl = control(np.random.default_rng(5))
    print('control', json.dumps(ctl), flush=True)
    frame, pos, gain = d['frame'], d['pos'], d['gain']
    offs = d['offsets']
    n, O = pos.shape[:2]
    red = np.where(np.isfinite(gain[:, 0]) & (gain[:, 0] > 0.08), gain[:, 0], np.nan)
    cen = np.full((n, O, 2), np.nan, np.float32)
    C = np.full((n, O, 3), np.nan, np.float32)
    S = np.full((n, O), np.nan, np.float32)
    ok = np.zeros((n, O), bool)
    peak = np.full((n, O), np.nan, np.float32)
    encircled = np.full((n, O, 4), np.nan, np.float32)        # flux inside r < 1.5, 2.5, 4, 9 px
    keep = np.nonzero(np.isfinite(red))[0]
    stamp_of = {}
    stamps = []
    # frame-major: every track/offset that lands in frame j
    tj = frame[:, None] + offs[None, :]
    for j in range(F):
        t, o = np.nonzero(tj == j)
        if not len(t):
            continue
        idx, v, col, fy, fx, iy, ix = gt.patches(cube, j, pos[t, o], shape, black, letter)
        if not len(idx):
            continue
        t, o = t[idx], o[idx]
        r = red[t]
        w = (col == 'G') | ((col == 'R') & np.isfinite(r)[:, None, None])
        vn = np.where(col == 'R', v / np.where(np.isfinite(r), r, 1)[:, None, None], v)
        c1, C1, S1, ok1 = gt.adaptive(vn, w, fy, fx)
        cen[t, o], C[t, o], S[t, o], ok[t, o] = c1 + np.stack([iy, ix], 1), C1, S1, ok1
        rr = np.hypot(YY[None] - c1[:, 0, None, None], XX[None] - c1[:, 1, None, None])
        wf = w.astype(np.float32)
        for k, rad in enumerate((1.5, 2.5, 4.0, 9.0)):
            m = wf * (rr < rad)
            # mean over sampled sites times the disc's area: flux inside the radius
            encircled[t, o, k] = (vn * m).sum((1, 2)) / np.maximum(m.sum((1, 2)), 1) * np.pi * rad * rad
        peak[t, o] = np.where(w & (rr < 2.5), vn, -np.inf).max((1, 2))
        if j % 10 == 0:
            print('frame', j, len(t), flush=True)
    np.savez_compressed(out, cen=cen, C=C, S=S, ok=ok, peak=peak, encircled=encircled, red=red,
                        control=json.dumps(ctl))
    print('tracks', n, 'with red', int(np.isfinite(red).sum()), 'ok any', int(ok.any(1).sum()))


if __name__ == '__main__':
    main()

"""Lane restore-level: how much a render's restoration lifts mid-band and fine detail, against the same frames
rendered with the restoration off (registration-free: the two masters share every frame and every placement).

    python -I gain.py <out.json> <off tag> <restored tag> [<restored tag> ...]

Masters: C:/strehl-scratch/impl/restore-level/render/<tag>/master.tiff (linear RGB float32), green only.
Tiles: 64 px on a 32 px grid, Hann window, mean removed (lane step-pair's measure). Bands in cycles per master px:
B2 0.15-0.30, B3 0.30-0.41.
Selection, on the OFF render only, before any restored render is read:
- subject: tile mean green over 0.01 (the ground is near 0.0005);
- detail: B2 power over 100 x a level floor (tiles binned by mean green into 20 log bins; the 10th percentile of
  B2 power in each bin);
- flat (control): subject tiles with B2 power under 3 x the floor.
Per tile, the restoration's amplitude gain g_b = sqrt(P_b(restored) / P_b(off)). Reported per restored tag: the
median and the 10th/90th percentiles of g over the detail tiles and over the flat tiles, and the mean of
P_b(restored) / P_b(off) (power-weighted: sum over tiles of restored power over sum of off power).
The per-tile gains are written to <out.json> for the crops' choice of places.
"""
import json
import pathlib
import sys

import numpy as np
import scipy.fft as sfft
import tifffile

RENDER = pathlib.Path('C:/strehl-scratch/impl/restore-level/render')
S, G, EDGE = 64, 32, 48
f1 = np.fft.fftfreq(S)
FY, FX = np.meshgrid(f1, f1, indexing='ij')
FR = np.hypot(FY, FX)
BANDS = {'B2': (0.15, 0.30), 'B3': (0.30, 0.41)}
MASK = {k: (FR >= lo) & (FR < hi) for k, (lo, hi) in BANDS.items()}
WIN = np.outer(np.hanning(S), np.hanning(S)).astype(np.float32)


def green(tag):
    m = tifffile.memmap(str(RENDER / tag / 'master.tiff'))
    g = np.array(m[..., 1], dtype=np.float32)
    del m
    return np.nan_to_num(g)


def band_powers(img, ys, xs):
    out = {k: np.empty(len(ys), np.float64) for k in BANDS}
    mean = np.empty(len(ys), np.float64)
    for i0 in range(0, len(ys), 4096):
        yy, xx = ys[i0:i0 + 4096], xs[i0:i0 + 4096]
        t = np.stack([img[y:y + S, x:x + S] for y, x in zip(yy, xx)]).astype(np.float32)
        mean[i0:i0 + len(yy)] = t.mean((1, 2))
        t -= t.mean((1, 2), keepdims=True)
        F = sfft.fft2(t * WIN, workers=8)
        for k in BANDS:
            out[k][i0:i0 + len(yy)] = (np.abs(F[:, MASK[k]]) ** 2).sum(1)
    return out, mean


def main(out, off, *restored):
    g0 = green(off)
    h, w = g0.shape
    ys, xs = np.meshgrid(np.arange(EDGE, h - S - EDGE, G), np.arange(EDGE, w - S - EDGE, G), indexing='ij')
    ys, xs = ys.ravel(), xs.ravel()
    p0, mean = band_powers(g0, ys, xs)
    del g0
    subject = mean > 0.01
    lv = np.log(np.clip(mean, 1e-6, None))
    bins = np.linspace(lv[subject].min(), lv[subject].max() + 1e-9, 21)
    idx = np.clip(np.digitize(lv, bins) - 1, 0, 19)
    floor = np.zeros(20)
    for b in range(20):
        sel = subject & (idx == b)
        floor[b] = np.percentile(p0['B2'][sel], 10) if sel.sum() >= 20 else np.nan
    centres = np.arange(20)
    ok = ~np.isnan(floor)
    floor = np.interp(centres, centres[ok], floor[ok])
    fl = floor[idx]
    detail = subject & (p0['B2'] > 100 * fl)
    flat = subject & (p0['B2'] < 3 * fl)
    res = {'off': off, 'tiles': int(len(ys)), 'detail': int(detail.sum()), 'flat': int(flat.sum()), 'arms': {}}
    per_tile = {'ys': ys[detail].tolist(), 'xs': xs[detail].tolist(), 'mean': mean[detail].tolist()}
    for tag in restored:
        g1 = green(tag)
        p1, _ = band_powers(g1, ys, xs)
        del g1
        arm = {}
        for k in BANDS:
            gain = np.sqrt(np.clip(p1[k], 0, None) / np.clip(p0[k], 1e-30, None))
            for name, sel in (('detail', detail), ('flat', flat)):
                if sel.sum() == 0:
                    continue
                q = np.percentile(gain[sel], [10, 50, 90])
                arm['%s_%s' % (k, name)] = {'p10': float(q[0]), 'median': float(q[1]), 'p90': float(q[2]),
                                           'power_ratio': float(p1[k][sel].sum() / p0[k][sel].sum())}
            per_tile['%s_%s' % (tag, k)] = gain[detail].tolist()
        res['arms'][tag] = arm
        print(tag, json.dumps(arm))
    pathlib.Path(out).write_text(json.dumps({'summary': res, 'per_tile': per_tile}))
    print('detail tiles', res['detail'], 'flat tiles', res['flat'])


if __name__ == '__main__':
    main(*sys.argv[1:])

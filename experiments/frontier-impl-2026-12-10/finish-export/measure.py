"""D5 measurements on the product's own exports (lane finish-export).

  python measure.py <full-dir> <today-dir> <new-dir> <out.json>

<full-dir> holds the full-size references `full-s.png` (sRGB, 16 bit) and `full-h.avif` (Rec.2020 PQ);
<today-dir> and <new-dir> hold the reduced copies of measure.json, exported with the switch unset and
with `STREHL_RESIZE_ORDER=linear-first`.

Per reduced copy, against the full-size picture of the same rendition (display-linear luminance; SDR
relative to display white, HDR in nits):
- mean luminance, and its ratio to the full-size picture's;
- the 200 brightest glints: local maxima of the full-size luminance, at least two reduced pixels
  apart, the 200 highest; each glint's peak in the reduced copy is the largest value in the 3 x 3
  reduced pixels round its position. Reported: median and mean over the 200;
- the ground: reduced pixels whose whole footprint in the full-size picture is exactly black (all
  three codes 0). Share of them exactly black in the copy; in the band of 16 reduced px beside the
  silhouette (ground pixels within 16 px of a pixel that is not ground), the count above zero and
  the largest 8-bit code;
- the share of pixels over display 0.8 (SDR), over all and in the two scarab regions of the frontier
  round's prototype when the copy is a reduction by 4 (`s2376`).
"""
import json
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np
from scipy import ndimage

full_dir, today_dir, new_dir = (pathlib.Path(a) for a in sys.argv[1:4])
out_path = pathlib.Path(sys.argv[4])


def srgb_decode(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def pq_decode(e):
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    p = np.power(np.clip(e, 0, 1), 1 / m2)
    return 10000.0 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)


def load_png(path):
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    assert a is not None and a.dtype == np.uint16, path
    return a[..., ::-1].copy()


def sdr_luma(codes):
    lin = srgb_decode(codes.astype(np.float32) / 65535.0)
    return (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]).astype(np.float32)


def load_avif(path):
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
    return a


def hdr_luma(a):
    scale = 1023.0 if a.dtype == np.uint16 else 255.0
    nits = pq_decode(a[..., :3].astype(np.float32) / scale)
    return (0.2627 * nits[..., 0] + 0.6780 * nits[..., 1] + 0.0593 * nits[..., 2]).astype(np.float32)


def glints(yfull, ratio, n=200):
    size = int(2 * np.ceil(ratio)) + 1
    peak = ndimage.maximum_filter(yfull, size=size, mode='constant')
    ys, xs = np.nonzero((yfull == peak) & (yfull > 0))
    order = np.argsort(yfull[ys, xs])[::-1][:n]
    return ys[order], xs[order], yfull[ys[order], xs[order]]


def reduced_peaks(yred, ys, xs, ratio):
    h, w = yred.shape
    ry = np.clip(np.round((ys + 0.5) / ratio - 0.5).astype(int), 1, h - 2)
    rx = np.clip(np.round((xs + 0.5) / ratio - 0.5).astype(int), 1, w - 2)
    win = ndimage.maximum_filter(yred, size=3, mode='nearest')
    return win[ry, rx]


def footprint_any(nonzero_full, shape):
    """Whether any full-size pixel under each reduced pixel's footprint is non-zero."""
    h, w = shape
    area = cv2.resize(nonzero_full.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    return area > 0


def ground_stats(nonzero_full, codes_red, shape):
    ground = ~footprint_any(nonzero_full, shape)
    if ground.mean() < 0.01:
        return {'ground_share': float(ground.mean())}
    black = (codes_red == 0).all(axis=-1)
    dist = ndimage.distance_transform_edt(ground)
    band = ground & (dist <= 16)
    c8 = np.round(codes_red.astype(np.float64) / 257.0).max(axis=-1)
    return {
        'ground_share': float(ground.mean()),
        'ground_exact_black_share': float(black[ground].mean()),
        'band_pixels': int(band.sum()),
        'band_above_zero': int((~black[band]).sum()),
        'band_max_code8': float(c8[band].max()) if band.any() else 0.0,
        'ground_max_code8': float(c8[ground].max()),
    }


REGIONS = [(6600, 2200, 1520), (4800, 2600, 1520)]
res = {}
full_s = load_png(full_dir / 'full-s.png')
y_s = sdr_luma(full_s)
nonzero = (full_s != 0).any(axis=-1)
del full_s
y_h = hdr_luma(load_avif(full_dir / 'full-h.avif')) if (full_dir / 'full-h.avif').exists() else None
H, W = y_s.shape
res['full'] = {'sdr_mean': float(y_s.mean()), 'hdr_mean_nits': None if y_h is None else float(y_h.mean()),
               'sdr_share_over_0.8': float((y_s > 0.8).mean())}
for (x, y, s) in REGIONS:
    res['full']['sdr_share_over_0.8 x%d y%d' % (x, y)] = float((y_s[y:y + s, x:x + s] > 0.8).mean())
for name in ('s2546', 's2546-sh', 's1188', 's2376', 'h2546', 'h1188'):
    hdr = name.startswith('h')
    yfull = y_h if hdr else y_s
    if yfull is None:
        continue
    row = {}
    for arm, d in (('today', today_dir), ('new', new_dir)):
        p = d / (name + ('.avif' if hdr else '.png'))
        if not p.exists():
            continue
        if hdr:
            a = load_avif(p)
            yred = hdr_luma(a)
            codes = None
        else:
            codes = load_png(p)
            yred = sdr_luma(codes)
        ratio = W / yred.shape[1]
        ys, xs, vals = glints(yfull, ratio)
        pk = reduced_peaks(yred, ys, xs, ratio)
        r = {
            'size': list(yred.shape[::-1]), 'ratio': ratio,
            'mean': float(yred.mean()), 'mean_vs_full': float(yred.mean() / yfull.mean()),
            'glint_full_median': float(np.median(vals)), 'glint_median': float(np.median(pk)),
            'glint_mean': float(pk.mean()), 'glint_full_mean': float(vals.mean()),
        }
        if not hdr:
            r['share_over_0.8'] = float((yred > 0.8).mean())
            r.update(ground_stats(nonzero, codes, yred.shape))
            if name == 's2376':
                for (x, y, s) in REGIONS:
                    q = (slice(y // 4, (y + s) // 4), slice(x // 4, (x + s) // 4))
                    r['share_over_0.8 x%d y%d' % (x, y)] = float((yred[q] > 0.8).mean())
                    r['mean x%d y%d' % (x, y)] = float(yred[q].mean())
        else:
            # The ground in nits: footprint all black in the SDR picture.
            ground = ~footprint_any(nonzero, yred.shape)
            if ground.mean() > 0.01:
                r['ground_share'] = float(ground.mean())
                r['ground_max_nits'] = float(yred[ground].max())
                r['ground_zero_share'] = float((yred[ground] == 0).mean())
        row[arm] = r
    res[name] = row
    print(name, json.dumps(row))
out_path.write_text(json.dumps(res, indent=1))

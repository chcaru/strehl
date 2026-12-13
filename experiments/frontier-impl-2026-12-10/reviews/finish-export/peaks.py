"""The lane's glint-peak measure, re-run against the references, and its
failing input (lane finish-export review).

  python peaks.py <full-dir> <ref-dir> <today-dir> <new-dir> <out.json>

<full-dir> holds the lane's full-size exports `full-s.png` and `full-h.avif`. The lane's measure
(measure.py): the 200 brightest local maxima of the full-size luminance, each read as the largest
reduced pixel in the 3 x 3 round its position. Run here on today's copy, the new copy, the scene
reference (footprint average, then developed), the display reference (full-size picture averaged
in display light) and the tent alone; and on two copies built to fool it from the full-size picture:
nearest-neighbour decimation (no averaging at all) and the display reference sharpened hard.
SDR in display-linear luminance (1 = white), HDR in nits. When the copy folders hold `web.avif` (the
owner's Web preset: HDR, sharpened), it is read too.
"""
import json
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np
from scipy import ndimage

full_dir, ref_dir, today_dir, new_dir = (pathlib.Path(a) for a in sys.argv[1:5])
out_path = pathlib.Path(sys.argv[5])
meta = json.loads((ref_dir / 'meta.json').read_text())
W, H = meta['width'], meta['height']

M1, M2, C1, C2, C3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875


def srgb_decode(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def pq_decode(e):
    p = np.power(np.clip(e, 0, 1), 1 / M2)
    return 10000.0 * np.power(np.maximum(p - C1, 0) / (C2 - C3 * p), 1 / M1)


def sdr_y_coded(c):
    lin = srgb_decode(c)
    return (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]).astype(np.float32)


def hdr_y_nits(n):
    return (0.2627 * n[..., 0] + 0.6780 * n[..., 1] + 0.0593 * n[..., 2]).astype(np.float32)


def png(p):
    a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    return a[..., ::-1].astype(np.float32) / 65535.0


def avif(p):
    a = imagecodecs.avif_decode(pathlib.Path(p).read_bytes())
    return a[..., :3].astype(np.float32) / 1023.0


def ref(name):
    return np.fromfile(ref_dir / f'{name}.f32', np.float32).reshape(H, W, 3)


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
    return ndimage.maximum_filter(yred, size=3, mode='nearest')[ry, rx]


res = {}
for kind in ('sdr', 'hdr'):
    if kind == 'sdr':
        yfull = sdr_y_coded(png(full_dir / 'full-s.png'))
        copies = {
            'today': sdr_y_coded(png(today_dir / 's2546.png')),
            'new': sdr_y_coded(png(new_dir / 's2546.png')),
            'ref-scene': sdr_y_coded(ref('sdr-scene')),
            'ref-display': sdr_y_coded(ref('sdr-display')),
            'ref-tent': sdr_y_coded(ref('sdr-tent')),
        }
    else:
        yfull = hdr_y_nits(pq_decode(avif(full_dir / 'full-h.avif')))
        copies = {
            'today': hdr_y_nits(pq_decode(avif(today_dir / 'h2546.avif'))),
            'new': hdr_y_nits(pq_decode(avif(new_dir / 'h2546.avif'))),
            'ref-scene': hdr_y_nits(ref('hdr-scene')),
            'ref-display': hdr_y_nits(ref('hdr-display')),
            'ref-tent': hdr_y_nits(ref('hdr-tent')),
        }
        for arm, dd in (('today', today_dir), ('new', new_dir)):
            if (dd / 'web.avif').exists():
                copies[arm + '-web'] = hdr_y_nits(pq_decode(avif(dd / 'web.avif')))
    fh, fw = yfull.shape
    ratio = fw / W
    # Fooling copies, built from the full-size picture.
    cy = np.clip(((np.arange(H) + 0.5) * fh / H).astype(int), 0, fh - 1)
    cx = np.clip(((np.arange(W) + 0.5) * fw / W).astype(int), 0, fw - 1)
    copies['fool-nearest'] = yfull[np.ix_(cy, cx)]
    d = copies['ref-display']
    copies['fool-sharpened-display'] = np.maximum(d + 1.5 * (d - ndimage.gaussian_filter(d, 1.0)), 0)
    ys, xs, vals = glints(yfull, ratio)
    row = {'full_median': float(np.median(vals)), 'full_at_peak_share': float(np.mean(vals >= vals.max() * 0.999))}
    for k, y in copies.items():
        row[k] = round(float(np.median(reduced_peaks(y, ys, xs, ratio))), 4)
        row[k + ' mean'] = round(float(y.mean()), 5)
    res[kind] = row
    print(kind, json.dumps(row))
out_path.write_text(json.dumps(res, indent=1))

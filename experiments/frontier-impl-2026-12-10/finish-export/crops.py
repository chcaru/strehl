"""D5 crops: today's reduced copy, the linear-first one and the full-size picture, same region.

  python crops.py <name> <full.png> <today.png> <new.png> <out-dir> [x,y]

All three are the product's 16-bit sRGB PNG exports, shown with one display transform: the sRGB codes
as written, rounded to 8 bits. The reduced crops are 400 x 400 native pixels of the reduced copy at
origin (x, y) in reduced pixels; when no origin is given, the 400 px window (on a 50 px lattice) that
holds the most of the full-size picture's 2000 brightest glints is taken. The full-size crop is 400 x
400 native pixels of the full-size picture centred on the same place: it shows the middle
400 / ratio reduced pixels of the reduced crops at full resolution.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
from scipy import ndimage

name = sys.argv[1]
full_p, today_p, new_p = (pathlib.Path(a) for a in sys.argv[2:5])
out = pathlib.Path(sys.argv[5])
out.mkdir(parents=True, exist_ok=True)
S = 400


def load(p):
    a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    assert a is not None and a.dtype == np.uint16, p
    return a[..., ::-1]


def save(path, a):
    eight = np.round(a.astype(np.float64) / 257.0).astype(np.uint8)
    cv2.imwrite(str(path), np.ascontiguousarray(eight[..., ::-1]))


full = load(full_p)
today = load(today_p)
new = load(new_p)
assert today.shape == new.shape
H, W = full.shape[:2]
h, w = today.shape[:2]
ratio = W / w
if len(sys.argv) > 6:
    x0, y0 = (int(t) for t in sys.argv[6].split(','))
else:
    lin = (full.astype(np.float32) / 65535.0) ** 2.2
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    size = int(2 * np.ceil(ratio)) + 1
    peak = ndimage.maximum_filter(y, size=size, mode='constant')
    ys, xs = np.nonzero((y == peak) & (y > 0))
    order = np.argsort(y[ys, xs])[::-1][:2000]
    gy, gx = (ys[order] + 0.5) / ratio, (xs[order] + 0.5) / ratio
    best = (-1, 0, 0)
    for yy in range(0, h - S + 1, 50):
        for xx in range(0, w - S + 1, 50):
            n = int(((gx >= xx) & (gx < xx + S) & (gy >= yy) & (gy < yy + S)).sum())
            best = max(best, (n, xx, yy))
    _, x0, y0 = best
cx, cy = (x0 + S / 2) * ratio, (y0 + S / 2) * ratio
fx, fy = int(round(cx - S / 2)), int(round(cy - S / 2))
fx, fy = min(max(fx, 0), W - S), min(max(fy, 0), H - S)
tag = '%s-r%d-x%d-y%d-s%d' % (name, w if w >= h else h, x0, y0, S)
save(out / ('d5-%s-today.png' % tag), today[y0:y0 + S, x0:x0 + S])
save(out / ('d5-%s-new.png' % tag), new[y0:y0 + S, x0:x0 + S])
save(out / ('d5-%s-full-x%d-y%d.png' % (tag, fx, fy)), full[fy:fy + S, fx:fx + S])
info = {'name': name, 'reduced_size': [w, h], 'ratio': ratio, 'reduced_origin': [x0, y0], 'size': S,
        'full_origin': [fx, fy], 'files': sorted(p.name for p in out.glob('d5-%s-*' % tag))}
print(json.dumps(info))
(out / ('d5-%s.json' % tag)).write_text(json.dumps(info, indent=1))

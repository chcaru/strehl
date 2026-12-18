"""Colour spill outside a bright structure, split by the side it faces, in a linear master (BT.709 float TIFF).

  python -I edgeside.py <master.tiff> <x> <y> <size> [frac]     (crop origin and size; frac of peak green, 0.25)
  python -I edgeside.py --control

The structure is green over frac x the crop's 99.9th percentile of green. Each outside pixel is assigned to the
nearest structure pixel and to the side it faces: toward the picture's centre (inward) or away from it
(outward), and up / down / left / right. Per side: red and blue light at 1-3 px and 4-8 px outside over the
light at 1-3 px inside, relative to green's (1.00 = neutral fall-off).
Reading: axial colour gives the same excess on every side; lateral colour (a channel displaced radially) gives
an excess on one radial side and a deficit on the other; a sigma-1 px chroma smoothing (colour carry) reaches
1-3 px only. Fooled by: real colour on the structure's outermost pixels (a bluer rim reads as blue spill at
1-3 px) and by other structures in the crop (pick crops with one structure on an empty ground).
"""
import sys

import numpy as np
from scipy import ndimage as ndi

W_FULL, H_FULL = 9504, 6336


def analyse(a, x0, y0, frac=0.25, label=''):
    g = a[..., 1]
    m = g > frac * np.percentile(g, 99.9)
    m = ndi.binary_opening(m, iterations=1)
    dout, (iy, ix) = ndi.distance_transform_edt(~m, return_indices=True)
    din = ndi.distance_transform_edt(m)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    dy, dx = yy - iy, xx - ix
    # direction toward the picture centre from the structure pixel
    cy, cx = H_FULL / 2 - (iy + y0), W_FULL / 2 - (ix + x0)
    inward = (dx * cx + dy * cy) > 0
    sides = {
        'inward': inward, 'outward': ~inward,
        'up': (np.abs(dy) >= np.abs(dx)) & (dy < 0), 'down': (np.abs(dy) >= np.abs(dx)) & (dy > 0),
        'left': (np.abs(dx) > np.abs(dy)) & (dx < 0), 'right': (np.abs(dx) > np.abs(dy)) & (dx > 0),
    }
    inner = (din >= 1) & (din <= 3)
    i = a[inner].mean(axis=0)
    print('%s structure %d px; inside 1-3 px mean R %.4f G %.4f B %.4f' % (label, int(m.sum()), *i))
    for name, s in sides.items():
        cells = []
        for lo, hi in ((1, 3), (4, 8)):
            sel = s & (dout >= lo) & (dout <= hi)
            if sel.sum() < 20:
                cells.append('%d-%d px: n<20' % (lo, hi))
                continue
            o = a[sel].mean(axis=0)
            r = o / np.maximum(i, 1e-12)
            cells.append('%d-%d px red/green %.2f blue/green %.2f (n %d)' % (lo, hi, r[0] / r[1], r[2] / r[1],
                                                                             int(sel.sum())))
        print('  %-8s %s' % (name, ' | '.join(cells)))


def control():
    yy, xx = np.mgrid[0:200, 0:200]
    bar = ((np.abs(xx - 100) <= 6)).astype(np.float64)
    base = np.stack([bar, bar, bar], -1) * 0.5
    blur = lambda c, s: ndi.gaussian_filter(c, s)
    # neutral blur: every channel the same PSF
    a = np.stack([blur(base[..., k], 2.0) for k in range(3)], -1)
    analyse(a, 4652, 3068, label='control neutral blur (sigma 2):')
    # axial: blue and red blurred more than green
    a = np.stack([blur(base[..., 0], 3.0), blur(base[..., 1], 2.0), blur(base[..., 2], 3.5)], -1)
    analyse(a, 4652, 3068, label='control axial (R sigma 3, G 2, B 3.5):')
    # lateral: blue shifted +1.5 px in x, red -1.5 px (bar right of centre region -> x+ is outward)
    a = np.stack([ndi.shift(blur(base[..., 0], 2.0), (0, -1.5)), blur(base[..., 1], 2.0),
                  ndi.shift(blur(base[..., 2], 2.0), (0, 1.5))], -1)
    analyse(a, 4652 + 300, 3068, label='control lateral (B +1.5 px x, R -1.5 px x; structure right of centre):')
    # real colour: a neutral bar with a 2 px bluer rim, neutral blur
    rim = ((np.abs(xx - 100) <= 6) & (np.abs(xx - 100) >= 5)).astype(np.float64)
    b = base.copy()
    b[..., 2] += rim * 0.5
    a = np.stack([blur(b[..., k], 2.0) for k in range(3)], -1)
    analyse(a, 4652, 3068, label='control real blue rim, neutral blur:')


if sys.argv[1] == '--control':
    control()
    sys.exit()
import tifffile  # noqa: E402

x, y, s = (int(v) for v in sys.argv[2:5])
frac = float(sys.argv[5]) if len(sys.argv) > 5 else 0.25
arr = np.asarray(tifffile.memmap(sys.argv[1])[y:y + s, x:x + s]).astype(np.float64)
analyse(arr, x, y, frac, label='%s origin (%d,%d) size %d frac %.2f:' % (sys.argv[1], x, y, s, frac))

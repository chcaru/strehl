"""Native crops of two linear masters with one display transform, around the sites in a level band.

  python ladder-crops.py <a/master.tiff> <b/master.tiff> <out.png> <lo> <hi> [--size 320] [--n 3] [--white W]

Crops are centred on the 320 px blocks (of the mean master, brightest colour) holding the most sites in
[lo, hi); each crop is shown a | b | (a - b) with the same transform: linear / W, clipped, sRGB curve
(W defaults to hi), the difference as 0.5 + (a - b) / W. Origins are printed.
"""
import sys

import numpy as np
import tifffile
from PIL import Image


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def main():
    a = np.asarray(tifffile.memmap(sys.argv[1]), dtype=np.float32)
    b = np.asarray(tifffile.memmap(sys.argv[2]), dtype=np.float32)
    out, lo, hi = sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
    arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    size, n, white = arg('--size', 320), arg('--n', 3), arg('--white', hi)
    m = (0.5 * (a + b)).max(2)
    band = (m >= lo) & (m < hi)
    H, W = band.shape
    bh, bw = H // size, W // size
    counts = band[:bh * size, :bw * size].reshape(bh, size, bw, size).sum((1, 3))
    order = np.argsort(counts.ravel())[::-1][:n]
    rows = []
    for k in order:
        y0, x0 = (k // bw) * size, (k % bw) * size
        ca, cb = a[y0:y0 + size, x0:x0 + size], b[y0:y0 + size, x0:x0 + size]
        print('crop origin x %d y %d size %d: %d sites in band; a/b median there %.4f'
              % (x0, y0, size, counts.ravel()[k], float(np.median(ca[band[y0:y0 + size, x0:x0 + size]].max(1) / np.maximum(cb[band[y0:y0 + size, x0:x0 + size]].max(1), 1e-6)))))
        d = np.clip(0.5 + (ca - cb) / white, 0, 1)
        row = np.concatenate([srgb(ca / white), np.ones((size, 4, 3)), srgb(cb / white), np.ones((size, 4, 3)), d], 1)
        rows.append(row)
        rows.append(np.ones((4, row.shape[1], 3)))
    img = (np.concatenate(rows[:-1], 0) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(img).save(out)
    print('wrote', out, img.shape)


main()

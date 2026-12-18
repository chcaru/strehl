"""Lane qf-cutoff: rule 57 pairs, native crops of two or more masters with one display transform.

    python -I pairs.py <out.png> <x> <y> <size> <black> <white> <label=render dir> ...
    python -I pairs.py --find <restored dir> <other dir> <size> <x0> <x1> <y0> <y1>

The masters share their frames and alignment (same capture, same map), so the crop is taken at the same master
pixels in each, no registration. Display: (v - black) / (white - black), clipped, sRGB curve, the same for every
panel (the render's own tone points, read from its log); native scale, panels left to right, 6 px white gaps. A JSON
beside the PNG records origins, size and transform.

--find: the size x size window (step size / 2) inside the box where the two masters differ most in green high-pass
energy (green minus its 2 px Gaussian), to put the crop on the finest detail the switch changes.
"""
import json
import os
import sys

import numpy as np
import tifffile
from PIL import Image


def srgb_enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def find(a, b, s, x0, x1, y0, y1):
    from scipy.ndimage import gaussian_filter
    A = tifffile.memmap(os.path.join(a, 'master.tiff'))
    B = tifffile.memmap(os.path.join(b, 'master.tiff'))
    ga = np.asarray(A[y0:y1, x0:x1, 1], np.float64)
    gb = np.asarray(B[y0:y1, x0:x1, 1], np.float64)
    da = ga - gaussian_filter(ga, 2.0)
    db = gb - gaussian_filter(gb, 2.0)
    best = None
    for y in range(0, y1 - y0 - s + 1, s // 2):
        for x in range(0, x1 - x0 - s + 1, s // 2):
            ea = float((da[y:y + s, x:x + s] ** 2).mean())
            eb = float((db[y:y + s, x:x + s] ** 2).mean())
            d = float(((da - db)[y:y + s, x:x + s] ** 2).mean())
            if best is None or d > best[0]:
                best = (d, x0 + x, y0 + y, ea, eb)
    print('window x %d y %d size %d: high-pass energy %.3g / %.3g, difference %.3g' % (best[1], best[2], s, best[3],
                                                                                        best[4], best[0]))


def main():
    if sys.argv[1] == '--find':
        a, b, s, x0, x1, y0, y1 = sys.argv[2], sys.argv[3], *map(int, sys.argv[4:9])
        find(a, b, s, x0, x1, y0, y1)
        return
    out, x, y, s = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    black, white = float(sys.argv[5]), float(sys.argv[6])
    items = [a.split('=', 1) for a in sys.argv[7:]]
    panels, rec = [], []
    for lab, d in items:
        m = tifffile.memmap(os.path.join(d, 'master.tiff'))
        c = np.asarray(m[y:y + s, x:x + s, :3], np.float64)
        panels.append(srgb_enc((c - black) / (white - black)))
        rec.append(dict(label=lab, master=os.path.join(d, 'master.tiff'), origin_xy=[x, y]))
    row = []
    for i, p in enumerate(panels):
        if i:
            row.append(np.ones((s, 6, 3)))
        row.append(p)
    img = np.concatenate(row, 1)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out)
    json.dump(dict(size=s, transform='(v - %g) / (%g - %g), clipped, sRGB curve, native scale' % (black, white, black),
                   panels=rec), open(out[:-4] + '.json', 'w'), indent=1)
    print(out)


if __name__ == '__main__':
    main()

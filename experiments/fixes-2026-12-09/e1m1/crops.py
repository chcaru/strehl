"""Owner-facing native crops from a render's sRGB output (result.tiff, 16-bit, the product's own tone and
display transform), no resampling: 16-bit values >> 8 to 8-bit PNG, the same transform for every crop.

  python crops.py <result.tiff> <out dir> <prefix> [--auto] [--box name,x,y,size ...] [--overview N]

--auto picks, on the green channel's local detail (|Laplacian| summed over 400 px cells), the most
detailed cell on the PLA (left of the razor's cutting edge, x < 0.554 y + 4488 - 300 photosites) and the
cell on the cutting edge itself (centred on the line) with the most detail. --overview N writes the
whole frame box-averaged N x N (orientation only; crop boxes outlined). A json beside lists origins.
"""
import argparse
import json
import pathlib

import numpy as np
import tifffile
from PIL import Image, ImageDraw
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument('tiff')
ap.add_argument('out')
ap.add_argument('prefix')
ap.add_argument('--auto', action='store_true')
ap.add_argument('--box', action='append', default=[])
ap.add_argument('--overview', type=int, default=0)
ap.add_argument('--size', type=int, default=400)
a = ap.parse_args()
out = pathlib.Path(a.out)
out.mkdir(parents=True, exist_ok=True)
img = tifffile.imread(a.tiff)
H, W = img.shape[:2]
img8 = (img >> 8).astype(np.uint8) if img.dtype == np.uint16 else np.clip(img * 255, 0, 255).astype(np.uint8)
boxes = []
for b in a.box:
    n, x, y, s = b.split(',')
    boxes.append((n, int(x), int(y), int(s)))
if a.auto:
    S = a.size
    g = img[..., 1].astype(np.float32)
    lap = np.abs(ndimage.laplace(ndimage.gaussian_filter(g, 0.7)))
    ny, nx = H // S, W // S
    e = lap[:ny * S, :nx * S].reshape(ny, S, nx, S).sum((1, 3))
    best_pla, best_edge = None, None
    for j in range(ny):
        for i in range(nx):
            yc, xc = j * S + S / 2, i * S + S / 2
            line = 0.554 * yc + 4488
            if i * S + S < line - 300 and (best_pla is None or e[j, i] > best_pla[0]):
                best_pla = (e[j, i], i * S, j * S)
    for j in range(1, ny - 1):
        yc = j * S + S / 2
        xc = int(0.554 * yc + 4488 - S / 2)
        sc = lap[j * S:(j + 1) * S, xc:xc + S].sum()
        if best_edge is None or sc > best_edge[0]:
            best_edge = (sc, xc, j * S)
    boxes.append(('pla', best_pla[1], best_pla[2], S))
    boxes.append(('razor-edge', best_edge[1], best_edge[2], S))
rec = []
for n, x, y, s in boxes:
    p = out / ('%s-%s-x%d-y%d-%dpx.png' % (a.prefix, n, x, y, s))
    Image.fromarray(img8[y:y + s, x:x + s]).save(p)
    rec.append({'name': n, 'x': x, 'y': y, 'size': s, 'file': p.name})
    print(p)
if a.overview:
    N = a.overview
    ov = img8[:H // N * N, :W // N * N].reshape(H // N, N, W // N, N, 3).mean((1, 3)).astype(np.uint8)
    im = Image.fromarray(ov)
    d = ImageDraw.Draw(im)
    for n, x, y, s in boxes:
        d.rectangle([x // N, y // N, (x + s) // N, (y + s) // N], outline=(255, 64, 64))
    p = out / ('%s-overview-1-to-%d.png' % (a.prefix, N))
    im.save(p)
    print(p)
json.dump({'source': a.tiff, 'transform': 'result.tiff 16-bit sRGB >> 8, no resampling', 'crops': rec},
          open(out / ('%s-crops.json' % a.prefix), 'w'), indent=1)

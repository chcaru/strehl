"""Native crops of two or more masters with one display transform, and the amplified ratio of each to the first.

  python crops.py <out.png> <x> <y> <size> <white or 0> <render dir A> <render dir B> [...] [--amp 20] [--reduce N]

Panels left to right: each master's crop (linear / white, sRGB curve; white = A's 99.5th percentile of the
crop's green if 0), then for every B: mid grey + AMP x (B / A - 1), so +-1 % reads +-0.2 of the range at
AMP 20. --reduce N block-means the crop region by N first (the region is then size x N on the master):
orientation views only; native crops use N = 1.
"""
import argparse
import pathlib

import numpy as np
import tifffile
from PIL import Image


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('x', type=int)
    ap.add_argument('y', type=int)
    ap.add_argument('size', type=int)
    ap.add_argument('white', type=float)
    ap.add_argument('dirs', nargs='+')
    ap.add_argument('--amp', type=float, default=20.0)
    ap.add_argument('--reduce', type=int, default=1)
    a = ap.parse_args()
    n = a.reduce
    crops = []
    for d in a.dirs:
        m = tifffile.memmap(pathlib.Path(d) / 'master.tiff')
        c = np.array(m[a.y:a.y + a.size * n, a.x:a.x + a.size * n], np.float32)
        if n > 1:
            c = c.reshape(a.size, n, a.size, n, 3).mean((1, 3))
        crops.append(c)
    white = a.white or float(np.percentile(crops[0][..., 1], 99.5))
    panels = [(srgb(c / white) * 255 + 0.5).astype(np.uint8) for c in crops]
    for c in crops[1:]:
        r = c[..., 1] / np.maximum(crops[0][..., 1], 1e-9) - 1
        g = np.clip(0.5 + a.amp * r, 0, 1)
        panels.append((np.repeat(g[..., None], 3, 2) * 255 + 0.5).astype(np.uint8))
        lit = crops[0][..., 1] > 0.02 * white
        print(pathlib.Path(a.dirs[len(panels) - len(crops)]).name if False else '', 'ratio - 1 over lit px of the crop: mean %+.4f rms %.4f p1 %+.4f p99 %+.4f'
              % (r[lit].mean(), r[lit].std(), np.percentile(r[lit], 1), np.percentile(r[lit], 99)))
    gap = np.full((a.size, 6, 3), 40, np.uint8)
    row = []
    for p in panels:
        row += [p, gap]
    Image.fromarray(np.concatenate(row[:-1], 1)).save(a.out)
    print('wrote', a.out, 'white', white, 'origin', (a.x, a.y), 'size', a.size, 'reduce', n)


if __name__ == '__main__':
    main()

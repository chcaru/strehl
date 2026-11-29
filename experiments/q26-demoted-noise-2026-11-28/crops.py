"""Native crops of two renders at the same coordinates, one display transform for both.

  python crops.py A.tiff B.tiff OUT.png --at X,Y [--at X,Y ...] [--size 384] [--gain 1]

Reads the 16-bit sRGB TIFFs, takes SIZE x SIZE crops (no resampling) at each X,Y (top-left,
output pixels), multiplies by GAIN in 8-bit display units (the same for both), and writes the
crops as rows of A | B. Prints each crop's origin.
"""
import argparse

import numpy as np
import tifffile
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('a')
    ap.add_argument('b')
    ap.add_argument('out')
    ap.add_argument('--at', action='append', required=True)
    ap.add_argument('--size', type=int, default=384)
    ap.add_argument('--gain', type=float, default=1.0)
    a = ap.parse_args()
    ims = [tifffile.imread(p) for p in (a.a, a.b)]
    s = a.size
    rows = []
    for at in a.at:
        x, y = (int(v) for v in at.split(','))
        pair = [np.clip(im[y:y + s, x:x + s].astype(np.float32) / 257.0 * a.gain, 0, 255).astype(np.uint8)
                for im in ims]
        rows.append(np.concatenate([pair[0], np.full((s, 8, 3), 255, np.uint8), pair[1]], axis=1))
        print(f'crop at x={x} y={y} size {s}')
    Image.fromarray(np.concatenate(rows, axis=0)).save(a.out)


if __name__ == '__main__':
    main()

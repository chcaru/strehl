"""Q26: native crops where a demoted plane is in focus, default against switch.

  python crops.py DEFAULT_SRGB SWITCH_SRGB DEPTH_TIF DEMOTED_CSV OUTDIR [--n 4] [--size 384]

Picks, for the demoted planes, the depth cells (16 output px) whose in-focus index lies
within 0.3 of a demoted plane with the highest contrast, at most one crop per plane, and
writes each crop of both renders side by side (default left, switch right, a 4 px gap) as
an unresampled 8-bit PNG (the 16-bit sRGB TIFF's top byte: the same transform on both).
Prints each crop's origin and size.
"""
import argparse
import pathlib

import numpy as np
import tifffile
from PIL import Image

CELL = 16


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('default')
    ap.add_argument('switch')
    ap.add_argument('depth')
    ap.add_argument('demoted')
    ap.add_argument('out', type=pathlib.Path)
    ap.add_argument('--n', type=int, default=4)
    ap.add_argument('--size', type=int, default=384)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    demoted = [int(v) for v in a.demoted.split(',')]
    with tifffile.TiffFile(a.depth) as t:
        focus, contrast = t.pages[0].asarray(), t.pages[1].asarray()
    d = tifffile.imread(a.default)
    s = tifffile.imread(a.switch)
    h, w = d.shape[:2]
    picks = []
    for p in demoted:
        m = np.isfinite(focus) & (np.abs(focus - p) <= 0.3) & (contrast > 0)
        if not m.any():
            continue
        c = np.where(m, contrast, -1)
        cy, cx = np.unravel_index(int(np.argmax(c)), c.shape)
        picks.append((float(contrast[cy, cx]), p, cy, cx))
    picks.sort(reverse=True)
    for _, p, cy, cx in picks[:a.n]:
        y0 = int(np.clip(cy * CELL + CELL // 2 - a.size // 2, 0, h - a.size))
        x0 = int(np.clip(cx * CELL + CELL // 2 - a.size // 2, 0, w - a.size))
        crop = lambda im: (im[y0:y0 + a.size, x0:x0 + a.size] >> 8).astype(np.uint8)  # noqa: E731
        both = np.zeros((a.size, 2 * a.size + 4, 3), np.uint8)
        both[:, :a.size] = crop(d)
        both[:, a.size + 4:] = crop(s)
        name = a.out / f'plane-{p:03d}-x{x0}-y{y0}-{a.size}.png'
        Image.fromarray(both).save(name)
        diff = np.abs(d[y0:y0 + a.size, x0:x0 + a.size].astype(np.int32) - s[y0:y0 + a.size, x0:x0 + a.size])
        print(f'plane {p}: origin ({x0}, {y0}) size {a.size}; |switch - default| 16-bit mean {diff.mean():.1f} '
              f'p99 {np.percentile(diff, 99):.0f} max {diff.max()} -> {name}')


if __name__ == '__main__':
    main()

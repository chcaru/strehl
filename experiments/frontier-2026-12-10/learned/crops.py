"""Native crops, one display transform, side by side.

  python crops.py <out dir> <tag> --pics name=path [name=path ...] --at y,x[,size] [y,x ...] [--white W]
                  [--diff name1-name2 ...] [--gain 8]

Each crop is one PNG strip: the pictures left to right in the order given, at native scale (no resampling),
all with the same transform: linear value / white, clipped to 0..1, sRGB curve. `white` defaults to 3 x the
mean luminance of the first picture's crop (stated in the file name). --diff adds panels of
0.5 + gain x (a - b) / white (grey = no difference): what one picture has that the other does not.
A text file beside the strips records origin, size, white and panel order.
"""
import argparse
import pathlib

import numpy as np
import tifffile
from PIL import Image

import lib


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('tag')
    ap.add_argument('--pics', nargs='+', required=True)
    ap.add_argument('--at', nargs='+', required=True)
    ap.add_argument('--white', type=float)
    ap.add_argument('--diff', nargs='*', default=[])
    ap.add_argument('--gain', type=float, default=8.0)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pics = {}
    for e in a.pics:
        k, v = e.split('=', 1)
        pics[k] = np.load(v, mmap_mode='r') if v.endswith('.npy') else tifffile.memmap(v, mode='r')
    names = list(pics)
    notes = []
    for spec in a.at:
        p = [int(v) for v in spec.split(',')]
        y, x = p[0], p[1]
        n = p[2] if len(p) > 2 else 384
        c = {k: np.asarray(pics[k][y:y + n, x:x + n, :3], dtype=np.float32) for k in names}
        white = a.white or 3.0 * float((c[names[0]] @ lib.LUMA).mean())
        panels = [srgb(c[k] / white) for k in names]
        for d in a.diff:
            u, v = d.split('-')
            panels.append(np.clip(0.5 + a.gain * (c[u] - c[v]) / white, 0, 1))
        sep = np.ones((n, 4, 3), np.float32)
        strip = []
        for i, pnl in enumerate(panels):
            strip += [pnl] + ([sep] if i < len(panels) - 1 else [])
        img = (np.concatenate(strip, 1) * 255 + 0.5).astype(np.uint8)
        name = '%s-y%d-x%d-%d.png' % (a.tag, y, x, n)
        Image.fromarray(img).save(out / name)
        notes.append('%s origin (y %d, x %d) size %d white %.5g panels: %s%s' % (
            name, y, x, n, white, ' | '.join(names), (' | diff x%g: ' % a.gain + ' | '.join(a.diff)) if a.diff else ''))
    with open(out / (a.tag + '-crops.txt'), 'a') as f:
        f.write('\n'.join(notes) + '\n')
    print('\n'.join(notes))


if __name__ == '__main__':
    main()

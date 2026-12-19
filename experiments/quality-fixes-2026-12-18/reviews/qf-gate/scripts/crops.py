"""Reviewer qf-review-gate, attack 8: crops from masters with one display transform.

    python -I crops.py <out dir> <label> <x> <y> <size> <scale> <ref master> <master> [<master> ...]

One transform for every panel: (v - black) / (white - black) per channel, clipped, sRGB curve, with black and white
the reference master's luminance (Rec. 709 weights) at its 0.1st and 99.9th percentiles over the whole frame
(sampled every 7th pixel). Each master's crop of `size` px at (x, y) is written enlarged `scale` times by pixel
repetition (no resampling), named <label>-<tag>-x<x>-y<y>-<size>px-x<scale>.png, tag the master's folder name. With
two or more masters after the reference, a difference panel of the first two is written too: |a - b| in the
same linear units times 16, through the same curve.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def main(out, label, x, y, size, scale, ref, *masters):
    x, y, size, scale = int(x), int(y), int(size), int(scale)
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    r = tifffile.memmap(ref, mode='r')
    lum = (0.2126 * r[::7, ::7, 0] + 0.7152 * r[::7, ::7, 1] + 0.0722 * r[::7, ::7, 2]).astype(np.float64)
    black, white = np.percentile(lum, 0.1), np.percentile(lum, 99.9)
    print('transform black %.6f white %.6f (from %s)' % (black, white, ref))
    crops = []
    for m in masters:
        a = np.asarray(tifffile.memmap(m, mode='r')[y:y + size, x:x + size, :], dtype=np.float64)
        crops.append(a)
        img = (srgb((a - black) / (white - black)) * 255 + 0.5).astype(np.uint8)
        img = img.repeat(scale, 0).repeat(scale, 1)
        tag = pathlib.Path(m).parent.name
        name = '%s-%s-x%d-y%d-%dpx-x%d.png' % (label, tag, x, y, size, scale)
        Image.fromarray(img).save(out / name)
        print(name)
    if len(crops) >= 2:
        d = np.abs(crops[0] - crops[1]) * 16
        img = (srgb(d / (white - black)) * 255 + 0.5).astype(np.uint8).repeat(scale, 0).repeat(scale, 1)
        name = '%s-diff16-%s-%s-x%d-y%d-%dpx-x%d.png' % (label, pathlib.Path(masters[0]).parent.name,
                                                       pathlib.Path(masters[1]).parent.name, x, y, size, scale)
        Image.fromarray(img).save(out / name)
        print(name)


if __name__ == '__main__':
    main(*sys.argv[1:])

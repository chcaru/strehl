"""Colour-focus lane: native strips of the arms of fold_arms.py for viewing.

  python view_arms.py <prefix>-folds.npz <out png> [--origin y,x] [--size 256] [--zoom 1] [--wb r,g,b]
                      [--arms shared,shifted,own,placebo] [--white W]

One display transform for every arm: white-balance gains, divide by ``white`` (default the 99.7th
percentile of the shared arm's green in the region), clip, sRGB curve. ``zoom`` is nearest-neighbour.
"""
import argparse

import numpy as np
from PIL import Image


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


ap = argparse.ArgumentParser()
ap.add_argument('folds')
ap.add_argument('out')
ap.add_argument('--origin', default='128,128')
ap.add_argument('--size', type=int, default=256)
ap.add_argument('--zoom', type=int, default=1)
ap.add_argument('--wb', default='2.134,1,2.256')
ap.add_argument('--arms', default='shared,shifted,own,placebo')
ap.add_argument('--white', type=float, default=None)
a = ap.parse_args()
z = np.load(a.folds)
y, x = (int(v) for v in a.origin.split(','))
wb = np.array([float(v) for v in a.wb.split(',')])
arms = a.arms.split(',')
white = a.white or float(np.percentile(z['shared'][1, y:y + a.size, x:x + a.size], 99.7))
tiles = []
for name in arms:
    img = z[name][:, y:y + a.size, x:x + a.size].transpose(1, 2, 0) * wb / white
    im = (srgb(img) * 255 + 0.5).astype(np.uint8)
    if a.zoom > 1:
        im = im.repeat(a.zoom, 0).repeat(a.zoom, 1)
    tiles.append(im)
    tiles.append(np.full((im.shape[0], 4, 3), 255, np.uint8))
Image.fromarray(np.concatenate(tiles[:-1], 1)).save(a.out)
print(a.out, 'arms', arms, 'origin', (y, x), 'size', a.size, 'zoom', a.zoom, 'white', round(white, 2), 'wb', wb)

"""Review of qf-step34: native crops of linear masters, side by side, one transform for every panel.

    python -I rcrops.py <out.png> <x> <y> <size> <zoom> <panel> ...

panel: a master.tiff path, or blur<s>:<master.tiff> (that master blurred by a variance-matched Gaussian of s px:
the eye's calibration). Transform: the lane's rv.py T1 for a linear master (the master's unit as reference white,
identity to 0.8 then a soft shoulder, sRGB encode, 8 bit); nearest-neighbour zoom; 4 px white gaps.
"""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi


def show(lin):
    x = np.where(lin <= 0.8, lin, 0.8 + 0.2 * (1 - np.exp(-(lin - 0.8) / 0.8)))
    x = np.clip(x, 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    return (x * 255 + 0.5).astype(np.uint8)


def blur(x, s):
    a = s * s / 2
    k = np.array([a, 1 - 2 * a, a], np.float32)
    return ndi.convolve1d(ndi.convolve1d(x, k, axis=0, mode='reflect'), k, axis=1, mode='reflect')


out, x, y, s, z = sys.argv[1], *map(int, sys.argv[2:6])
m = 8
panels = []
for p in sys.argv[6:]:
    sig = None
    if p.startswith('blur'):
        sig, p = p[4:].split(':', 1)
        sig = float(sig)
    a = np.asarray(tifffile.memmap(p)[y - m:y + s + m, x - m:x + s + m]).astype(np.float32)
    if sig:
        a = np.stack([blur(a[..., c], sig) for c in range(3)], -1)
    d = show(a[m:m + s, m:m + s])
    if z > 1:
        d = d.repeat(z, 0).repeat(z, 1)
    panels += [d, np.full((d.shape[0], 4, 3), 255, np.uint8)]
Image.fromarray(np.concatenate(panels[:-1], axis=1)).save(out)
print(out, 'origin', x, y, 'size', s, 'zoom', z, sys.argv[6:])

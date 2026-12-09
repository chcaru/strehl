"""Where the dark holes beside glints are, and a nearest-neighbour zoom of the worst (gather lane, fix round 2026-12-09).

  python holes.py <subject> <ref arm> <arm> [<arm> ...] [--n=3] [--size=48] [--zoom=6]

Same definitions as arms.py: glint = green >= 0.5 x the ref arm's 99.99th percentile; ring = 1-3 px
around glints; dark = green <= 0.25 x the ref arm's 9 x 9 local median. Ranks 64 px cells by the
count of dark ring pixels in the LAST arm, prints the top cells' counts for every arm, and writes for
the top --n cells a strip of --size px native crops (every arm, one display transform: linear / the
default render's tone white, sRGB curve), each enlarged --zoom x by pixel replication so single pixels
are visible: C:/strehl-scratch/sw/shared/fix2-gather/<subject>-hole-x<x>-y<y>-zoom.png. The zoom is for
inspection only; the native crops are crops.py's.
"""
import pathlib
import re
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

O = pathlib.Path('C:/strehl-scratch/sw/fix2-gather/out')
D = pathlib.Path('C:/strehl-scratch/sw/shared/fix2-gather')
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = {a[2:].split('=')[0]: a.split('=')[1] for a in sys.argv[1:] if a.startswith('--')}
subj, ref, arms = args[0], args[1], args[1:]
N, S, Z = int(opt.get('n', 3)), int(opt.get('size', 48)), int(opt.get('zoom', 6))
white = float(re.search(r'^tone +: black \S+, white ([0-9.]+) \(linear\)',
                        (O / f'{subj}-def' / 'log.txt').read_text(), re.M).group(1))
M = {a: tifffile.memmap(O / f'{subj}-{a}' / 'master.tiff') for a in arms}
g0 = np.asarray(M[ref][:, :, 1], np.float32)
glint = g0 >= 0.5 * np.quantile(g0, 0.9999)
ring = ndimage.binary_dilation(glint, iterations=3) & ~glint
med = ndimage.median_filter(g0, size=9)
C = 64
counts = {}
for a in arms:
    g = g0 if a == ref else np.asarray(M[a][:, :, 1], np.float32)
    dark = ring & (g <= 0.25 * med)
    h, w = dark.shape
    counts[a] = dark[:h - h % C, :w - w % C].reshape(h // C, C, w // C, C).sum(axis=(1, 3))
last = counts[arms[-1]]
order = np.argsort(last, axis=None)[::-1][:N]


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


for idx in order:
    cy, cx = np.unravel_index(idx, last.shape)
    print(f'cell x{cx * C} y{cy * C}: ' + ', '.join(f'{a} {int(counts[a][cy, cx])}' for a in arms))
    # centre the crop on the cell's dark pixels of the last arm
    g = np.asarray(M[arms[-1]][cy * C:(cy + 1) * C, cx * C:(cx + 1) * C, 1], np.float32)
    d = ring[cy * C:(cy + 1) * C, cx * C:(cx + 1) * C] & (g <= 0.25 * med[cy * C:(cy + 1) * C, cx * C:(cx + 1) * C])
    yy, xx = np.nonzero(d)
    y0 = int(np.clip(cy * C + yy.mean() - S / 2, 0, g0.shape[0] - S))
    x0 = int(np.clip(cx * C + xx.mean() - S / 2, 0, g0.shape[1] - S))
    tiles = []
    for a in arms:
        rgb = np.asarray(M[a][y0:y0 + S, x0:x0 + S, :3], np.float32) / white
        im = (srgb(rgb) * 255 + 0.5).astype(np.uint8)
        tiles.append(np.kron(im, np.ones((Z, Z, 1), np.uint8)))
        tiles.append(np.full((S * Z, 4, 3), 128, np.uint8))
    p = D / f'{subj}-hole-x{x0}-y{y0}-zoom.png'
    Image.fromarray(np.concatenate(tiles[:-1], axis=1)).save(p)
    print('  ', p.name, 'arms', arms)

"""Native crops of linear masters, one display transform for every arm (gather lane, fix round 2026-12-09; from the audit's merge/crops.py).

  python crops.py <subject> <x> <y> <name> <arm-or-fK> [<arm-or-fK> ...] [--size=384] [--gain=1]

Each crop is <size> x <size> master px at (x, y), unresampled. Display transform, identical for all
images of one call: linear RGB / W, W the default render's tone white (its log line
`tone : black .., white W (linear)`), times --gain, clipped to [0, 1], sRGB curve, 8 bit. Single planes
are registered to the default master by an integer phase correlation of the crop's green (so the
same subject patch is shown); the shift is recorded in the file name.
Writes C:/strehl-scratch/sw/shared/fix2-gather/<subject>-<name>-<arm>-x<x>-y<y>[-dy..dx..].png and a
strip of all arms side by side (-strip.png).
"""
import pathlib
import re
import sys

import numpy as np
import tifffile
from PIL import Image
from skimage.registration import phase_cross_correlation

O = pathlib.Path('C:/strehl-scratch/sw/fix2-gather/out')
D = pathlib.Path('C:/strehl-scratch/sw/shared/fix2-gather')
D.mkdir(parents=True, exist_ok=True)
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = {a[2:].split('=')[0]: a.split('=')[1] for a in sys.argv[1:] if a.startswith('--')}
subj, x, y, name, arms = args[0], int(args[1]), int(args[2]), args[3], args[4:]
S = int(opt.get('size', 384))
gain = float(opt.get('gain', 1))
white = float(re.search(r'^tone +: black \S+, white ([0-9.]+) \(linear\)',
                        (O / (f'{subj}-' + opt.get('white_from', 'def')) / 'log.txt').read_text(errors='replace'), re.M).group(1))
ref = np.asarray(tifffile.memmap(O / f'{subj}-def' / 'master.tiff')[y:y + S, x:x + S], np.float64)
tiles = []
for arm in arms:
    mm = tifffile.memmap(O / f'{subj}-{arm}' / 'master.tiff')
    dy = dx = 0
    if arm.startswith('f'):
        win = np.asarray(mm[y - 64:y + S + 64, x - 64:x + S + 64, 1], np.float64)
        r = np.pad(ref[..., 1], 64)
        s, _, _ = phase_cross_correlation(r, win, normalization=None)
        dy, dx = int(round(s[0])), int(round(s[1]))
    c = np.asarray(mm[y - dy:y - dy + S, x - dx:x - dx + S], np.float64)
    v = np.clip(c / white * gain, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    im = (v * 255 + 0.5).astype(np.uint8)
    tag = f'{subj}-{name}-{arm}-x{x}-y{y}' + (f'-dy{dy}dx{dx}' if (dy or dx) else '') + (f'-g{gain:g}' if gain != 1 else '')
    Image.fromarray(im).save(D / f'{tag}.png')
    tiles.append(im)
strip = np.concatenate([np.pad(t, ((0, 0), (0, 4), (0, 0)), constant_values=128) for t in tiles], 1)
Image.fromarray(strip).save(D / f'{subj}-{name}-x{x}-y{y}{"-g%g" % gain if gain != 1 else ""}-strip.png')
print('white', white, 'gain', gain, 'arms', arms)

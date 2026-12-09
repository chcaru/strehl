"""Native crops of linear masters, one display transform for every arm (placement lane; from the audit
merge lane's crops.py).

  python crops.py <ref-tag> <x> <y> <name> <tag> [<tag> ...] [--size=256] [--zoom=1] [--gain=1]

<tag> = out/<tag>/master.tiff. Each crop is size x size master px at (x, y), unresampled, then
optionally enlarged by nearest neighbour (--zoom). Display: linear RGB / W, W the ref render's tone
white (log line `tone : black .., white W (linear)`), times --gain, clipped, sRGB curve, 8 bit,
identical for every image of a call. Writes C:/strehl-scratch/sw/shared/placement/<name>-x<x>-y<y>-strip.png
(arms left to right, 4 px grey gaps) and prints each arm's crop sha256 of the float data.
"""
import hashlib
import pathlib
import re
import sys

import numpy as np
import tifffile
from PIL import Image

O = pathlib.Path('C:/strehl-scratch/sw/placement/out')
D = pathlib.Path('C:/strehl-scratch/sw/shared/placement')
D.mkdir(parents=True, exist_ok=True)
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = {a[2:].split('=')[0]: a.split('=')[1] for a in sys.argv[1:] if a.startswith('--')}
ref, x, y, name, arms = args[0], int(args[1]), int(args[2]), args[3], args[4:]
S = int(opt.get('size', 256))
Z = int(opt.get('zoom', 1))
gain = float(opt.get('gain', 1))
white = float(re.search(r'^tone +: black \S+, white ([0-9.]+) \(linear\)',
                        (O / ref / 'log.txt').read_text(errors='replace'), re.M).group(1))
tiles = []
for arm in arms:
    c = np.asarray(tifffile.memmap(O / arm / 'master.tiff')[y:y + S, x:x + S], np.float64)
    print(arm, hashlib.sha256(c.astype(np.float32).tobytes()).hexdigest()[:12])
    v = np.clip(c / white * gain, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    im = (v * 255 + 0.5).astype(np.uint8)
    if Z > 1:
        im = im.repeat(Z, 0).repeat(Z, 1)
    tiles.append(im)
strip = np.concatenate([np.pad(t, ((0, 0), (0, 4), (0, 0)), constant_values=128) for t in tiles], 1)
out = D / f'{name}-x{x}-y{y}{"-z%d" % Z if Z > 1 else ""}{"-g%g" % gain if gain != 1 else ""}-strip.png'
Image.fromarray(strip).save(out)
print('white', white, 'gain', gain, '->', out)

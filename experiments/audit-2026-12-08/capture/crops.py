"""Native crops for the owner: the assembled green of two or more four-shot groups at one spot.

  python crops.py <stack> <out.png> <y0> <x0> <size<=400> <journal index>[:label] ...

Each group's green = (green_a + green_b) / 2 from ``bands.assemble_greens`` (fixed A7CR sequence, no
sub-photosite correction), divided by its own mean over the crop (so exposures compare), then one display
transform for every panel: the same black/white points (0.5 and 99.8 percentiles over all panels) and a
1/2.2 power. Panels are written side by side without resampling; origins (y0, x0) are in member 0's
active-area photosites (the crop of the assembled image starts 2 px in: subtract 2).
"""
import sys

import numpy as np
from PIL import Image

import bands
import common
import register

stack, out = sys.argv[1], sys.argv[2]
y0, x0, n = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
assert n <= 400
G = common.groups(stack)
panels, labels = [], []
for spec in sys.argv[6:]:
    gi, _, lab = spec.partition(':')
    g = G[int(gi)]
    cfas = [common.decode(stack, f)[0] for f in g['files']]
    pattern = common.decode(stack, g['files'][0])[2]
    ga, gb, _, _ = bands.assemble_greens(cfas, register.A7CR_SEQUENCE, pattern)
    c = 0.5 * (ga + gb)[y0 - 2:y0 - 2 + n, x0 - 2:x0 - 2 + n]
    panels.append(c / c.mean())
    labels.append(lab or g['group'])
lo, hi = np.percentile(np.concatenate([p.ravel() for p in panels]), [0.5, 99.8])
row = np.concatenate([np.pad((np.clip((p - lo) / (hi - lo), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), ((0, 0), (0, 4)), constant_values=255) for p in panels], 1)
Image.fromarray(row).save(out)
print(out, 'origin y0 x0', y0, x0, 'size', n, 'panels', labels, 'display lo hi (mean-normalised)', round(float(lo), 4), round(float(hi), 4))

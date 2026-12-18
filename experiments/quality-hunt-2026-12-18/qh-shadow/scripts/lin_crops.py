"""Lane qh-shadow (qh-compute's lin_crops.py, unchanged but for this line): native-scale crops of several scene-linear masters under ONE fixed display transform.

    python -I lin_crops.py <out dir> <tag> <name=master.tiff> ... -- <y,x[,size]> ... [--lift K] [--diff i,j,K] [--tone black,white]

Transform (identical for every panel): (v - 0.0001) / (0.39387 - 0.0001), the render's own tone points for
this stack (its log: "tone: black 0.00010, white 0.39387 (linear)"), clipped, sRGB encoded; BT.709 linear
master, so no matrix. Optional lift K multiplies before the clip. Optional difference panel: (j - i) x K
about mid grey, in the same encoded space. Panels left to right in the order given.
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image

BLACK, WHITE = 0.0001, 0.39387


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


args = sys.argv[1:]
lift = 1.0
diff = None
if '--lift' in args:
    i = args.index('--lift'); lift = float(args[i + 1]); del args[i:i + 2]
if '--tone' in args:
    i = args.index('--tone'); BLACK, WHITE = [float(t) for t in args[i + 1].split(',')]; del args[i:i + 2]
if '--diff' in args:
    i = args.index('--diff'); diff = [float(t) for t in args[i + 1].split(',')]; del args[i:i + 2]
out, tag = args[0], args[1]
sep = args.index('--')
masters = [a.split('=', 1) for a in args[2:sep]]
specs = args[sep + 1:]
os.makedirs(out, exist_ok=True)
mm = [(n, tifffile.memmap(p)) for n, p in masters]
for spec in specs:
    v = [int(t) for t in spec.split(',')]
    y, x = v[0], v[1]
    s = v[2] if len(v) > 2 else 384
    panels = []
    encs = []
    for n, m in mm:
        lin = np.asarray(m[y:y + s, x:x + s, :3], dtype=np.float64)
        e = enc(lift * (lin - BLACK) / (WHITE - BLACK))
        encs.append(e)
        panels.append(e)
        panels.append(np.ones((s, 6, 3)))
    if diff:
        i, j, k = int(diff[0]), int(diff[1]), diff[2]
        panels.append(np.clip(0.5 + k * (encs[j] - encs[i]), 0, 1))
    else:
        panels = panels[:-1]
    row = np.concatenate(panels, 1)
    fn = os.path.join(out, '%s-%s-x%d-y%d-%dpx%s.png' % (tag, '-'.join(n for n, _ in mm), x, y, s,
                                                        '' if lift == 1 else '-lift%g' % lift))
    Image.fromarray((row * 255 + 0.5).astype(np.uint8)).save(fn)
    print(fn)

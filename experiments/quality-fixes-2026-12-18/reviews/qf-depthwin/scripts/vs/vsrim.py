"""qf-review-depthwin, the veil-seam check: which frames are in focus in the veil's band (a witness for the depth).

    python -I vsrim.py <out.txt> <render>@dx,dy [...]

For each plane-window render (read at its shift onto today's grid), the rms of the fine band (difference of
Gaussians, sigma 0.7 and 1.4 master px, luma) in distance bins from the eye's edge (edges found per row on today,
rows 4100..4250, the veil_profile rule), and the same divided by the bin's mean level (a contrast). The render
whose frames are in focus at a bin carries the most fine energy there. Fooled by: a bright edge's own ringing in
the bins next to it (so the bins start 8 px in), registration error (each shift found on the rim region), and the
level (both readings given).
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
W = 'C:/strehl-scratch/impl/qf-review-depthwin/work/'
Y0, Y1, X0, X1 = 3900, 4450, 0, 1200
out = open(sys.argv[1], 'w')


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


def load(spec):
    name, sh = spec.rsplit('@', 1)
    dx, dy = (int(v) for v in sh.split(','))
    m = tifffile.memmap(W + name + '/master.tiff', mode='r')
    return name, np.asarray(m[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx, :3], dtype=np.float32).astype(np.float64) @ LUMA


_, today = load('Coff@0,0')
rows = np.arange(4100, 4250) - Y0
edges = S.row_edges(today, rows, 700, 800)
BINS = ((-16, -8), (-32, -16), (-48, -32), (-96, -48), (-160, -96), (-320, -160), (8, 40), (40, 120))
say('edges on today: median %d (master x)' % int(np.median(edges)))
say('%-12s %s' % ('render', '  '.join('%5d..%-5d' % b for b in BINS)))
for spec in ['Coff@0,0'] + sys.argv[2:]:
    name, a = load(spec)
    dog = ndi.gaussian_filter(a, 0.7) - ndi.gaussian_filter(a, 1.4)
    rms, con = [], []
    for lo, hi in BINS:
        e2, lv = [], []
        for r, c in zip(rows, edges):
            e2.append(dog[r, c + lo:c + hi] ** 2)
            lv.append(a[r, c + lo:c + hi])
        rr = float(np.sqrt(np.mean(np.concatenate(e2))))
        rms.append(rr)
        con.append(rr / float(np.mean(np.concatenate(lv))))
    say('%-12s rms  %s' % (name, '  '.join('%11.5f' % v for v in rms)))
    say('%-12s cont %s' % ('', '  '.join('%11.4f' % v for v in con)))
out.close()

"""qf-closeupp0: what the bright dots on the survey stack's ground are.

    python -I dots.py <out txt> <x,y of a dot in the master> [...]

Decodes all 141 single shots of the arm (its record names them), and for each dot follows the picture point into every
frame (placement table, coverage 0.9444): the raw excess of the brightest site within 4 px over the median of the 5 x 5
sites of its own colour, in DN over black, and where on the sensor that site is. A fault at a fixed sensor site is seen
only in the frames where the point crosses it; dust on the subject follows the point through many frames; a particle hit
is in one frame only and its site is quiet in all others. Then the site's own excess in every frame.
Also the sensor's fixed bright sites: excess over 40 DN in at least 12 of 14 frames spread over the capture.
"""
import csv
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import rawpy
from scipy.ndimage import median_filter

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import ownscore as O

out, *dots = sys.argv[1:]
arm = json.load(open('C:/strehl-scratch/impl/qf-closeupp0/arms/svp.arm.json'))
rows = list(csv.DictReader(open('tables/placement/svp-frames.csv')))
W, H, K = 9504, 6336, 0.9444


def raw(i):
    n = arm['files'][i][1]
    with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/impl/qf-closeupp0/tmp') as t:
        subprocess.run([O.TOOL, 'restore', str(pathlib.Path(arm['capture']) / (n + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / n)) as r:
            return r.raw_image[20:20 + H, 32:32 + W].astype(np.int32).copy() - 512


def excess(a):
    e = np.empty(a.shape, np.float32)
    for y in (0, 1):
        for x in (0, 1):
            p = a[y::2, x::2]
            e[y::2, x::2] = p - median_filter(p, 5)
    return e


L = []
D = [tuple(float(v) for v in d.split(',')) for d in dots]
hits = {d: [] for d in D}
sites, near = {}, 0
cube = []
every = set(np.linspace(0, 140, 14).round().astype(int))
frames = {}
for i in range(141):
    a = raw(i)
    r = rows[i]
    s, tx, ty = 1 + float(r['g']), float(r['tx']), float(r['ty'])
    if i in every:
        cube.append(excess(a) > 40)
    keep = {}
    for d in D:
        qx, qy = ((v + .5 - c / 2) * K * s + 2 * t + c / 2 - .5 for v, c, t in ((d[0], W, tx), (d[1], H, ty)))
        x0, y0 = int(round(qx)) & ~1, int(round(qy)) & ~1
        b = excess(a[max(y0 - 24, 0):y0 + 26, max(x0 - 24, 0):x0 + 26])
        oy, ox = min(y0, 24), min(x0, 24)
        c = b[oy - 4:oy + 6, ox - 4:ox + 6]
        j = np.unravel_index(np.argmax(c), c.shape)
        hits[d].append((float(c[j]), int(x0 - 4 + j[1]), int(y0 - 4 + j[0])))
    frames[i] = a[:900].astype(np.int16)          # the top strip, for the sites' own history
for d in D:
    h = np.array(hits[d])
    o = np.argsort(-h[:, 0])[:6]
    L.append('dot (%d, %d): frames with an excess over 60 DN at the point: %d of 141; strongest: %s' % (*d, (h[:, 0] > 60).sum(), '; '.join('frame %d %.0f DN at sensor (%d, %d)' % (i, *h[i]) for i in o)))
    x, y = int(h[o[0], 1]), int(h[o[0], 2])
    if 6 < y < 890:
        v = np.array([excess(frames[i][(y & ~1) - 6:(y & ~1) + 8, (x & ~1) - 6:(x & ~1) + 8].astype(np.int32))[6 + (y & 1), 6 + (x & 1)] for i in range(141)])
        L.append('   its sensor site over the whole capture: median excess %.0f DN, over 60 DN in %d of 141 frames, largest %.0f' % (np.median(v), (v > 60).sum(), v.max()))
n = np.sum(cube, 0)
L.append('fixed bright sites (excess over 40 DN in 12 or more of 14 frames): %d of %.1f million; seen once only: %d' % ((n >= 12).sum(), W * H / 1e6, (n == 1).sum()))
np.save('C:/strehl-scratch/impl/qf-closeupp0/tmp/fixed-sites.npy', np.argwhere(n >= 12))
print('\n'.join(L))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')

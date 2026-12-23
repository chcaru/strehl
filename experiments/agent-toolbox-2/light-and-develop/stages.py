"""The schedule by hand: the planned pair of panels, moved a few times during one pass.

    python stages.py OUT.json

The pass is cut into 1, 2, 3 or 4 runs of planes with equal numbers of shell cells. For each run the elevation (20 to 80 degrees, in steps of 5) and the pair's place (left and right, or before and
behind) that light the most of the cells in focus there are chosen. shown: share of the wing cases lit in the run where they are sharp. stray: out-of-focus shell (more than 4 planes from
the plane being shot) that mirrors the panels, over all out-of-focus shell. The last block swaps the order of the runs' settings: the control."""
import json
import sys

import numpy as np

from sources import panel
from shape import SCALE, mirror, surface

s = surface(8)
e = s['elytra']
r, z = mirror(s['n'])[e], (s['z'] / SCALE)[e]
rot = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]])
lens = np.degrees(np.arccos(r[:, 2].clip(-1, 1))) < 14
sets = {}
for up in range(20, 85, 5):
    for turn in (0, 1):
        q = np.vstack([panel(200, up, 300, 200, 1), panel(200, up, 300, 200, -1)])
        q = q @ rot if turn else q
        c = np.zeros(len(r), bool)
        for i in range(0, len(q), 400):
            c |= (r @ q[i:i + 400].T).max(1) > np.cos(np.radians(7))
        sets[(up, 'head and tail' if turn else 'left and right')] = c & ~lens
out = {}


def score(cut, pick):
    shown, lit, tot = 0, 0, 0
    P = np.arange(np.floor(z.min()), np.ceil(z.max()) + 1)
    for k, (a, b) in enumerate(zip(cut, cut[1:])):
        q = (z >= a) & (z < b)
        shown += (sets[pick[k]] & q).sum()
        for p in P[(P >= a) & (P < b)]:
            far = np.abs(z - p) > 4
            tot += far.sum(); lit += (sets[pick[k]] & far).sum()
    return dict(shown=float(shown / len(z)), stray=float(lit / tot))


for n in (1, 2, 3, 4):
    cut = np.quantile(z, np.linspace(0, 1, n + 1)); cut[-1] += 1
    pick = [max(sets, key=lambda k: (sets[k] & (z >= a) & (z < b)).sum()) for a, b in zip(cut, cut[1:])]
    out['%d runs' % n] = dict(cuts=cut.round(1).tolist(), pick=[list(p) for p in pick], **score(cut, pick))
    print(n, 'runs', out['%d runs' % n])
    if n == 3:
        out['3 runs, settings in the wrong order'] = score(cut, pick[::-1])
        print('  wrong order', out['3 runs, settings in the wrong order'])
for up in (35, 55):
    out['fixed %d' % up] = score(np.array([z.min(), z.max() + 1]), [(up, 'left and right')])
    print('fixed', up, out['fixed %d' % up])
m = np.stack(list(sets.values()))
print('shown by the union of all settings', m.any(0).mean())
# shape against its own mirror image, about the midline of symmetry.py (upright master px: 2 x (1648 to 1704))
zz = s['z'] / SCALE
H, W = zz.shape
yy, xx = np.mgrid[:H, :W]
mid = (2 * 1648 + (yy * 16 - 2000) * (2 * 56 / 7200)) / 16
from scipy import ndimage as nd      # noqa: E402
f = nd.map_coordinates(zz, [yy, 2 * mid - xx], order=1, mode='nearest')
ok = e & (nd.map_coordinates(s['body'].astype(float), [yy, 2 * mid - xx], order=1) > .99)
d = (zz - f)[ok]
out['shape symmetry'] = dict(rms_planes=float(np.sqrt((d ** 2).mean())), after_tilt=None, range_planes=float(np.ptp(np.percentile(zz[ok], [2, 98]))))
A = np.stack([(xx - mid)[ok]], 1)
d2 = d - A @ np.linalg.lstsq(A, d, rcond=None)[0]
out['shape symmetry']['after_tilt'] = float(np.sqrt((d2 ** 2).mean()))
print(out['shape symmetry'])
json.dump(out, open(sys.argv[1], 'w'), indent=1)

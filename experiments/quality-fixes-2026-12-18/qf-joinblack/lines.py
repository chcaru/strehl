"""Lines B, C, D and F on a whole plane, from the strips that join.py wrote with the switch off and on; line A is the engine's own count.
    python -B lines.py <name> <plane>      reads out/<name>-off-<0..3> and out/<name>-long-<0..3>"""
import json
import sys

import numpy as np
from scipy import ndimage

name, plane = sys.argv[1], int(sys.argv[2])
OUT = 'G:/strehl-work/qf-joinblack/out/'
H, W, N = 792, 4752, 12
SITES = json.load(open(OUT + '%s-off-0/shots.json' % name))['joined']['sites']


def strips(arm, what, p, kind='<f4'):
    """One of the fold's twelve planes, whole."""
    n = H * W * np.dtype(kind).itemsize
    return np.concatenate([np.fromfile(OUT + '%s-%s-%d/%s-%d.%s' % (name, arm, k, what, plane, 'u8' if kind == 'u1' else 'f32'), kind, H * W, offset=p * n).reshape(H, W) for k in range(4)])


def colour(arm, c, what='joined', kind='<f4'):
    out = np.zeros((8 * H, 2 * W), kind)
    for p, (dx, dy, q) in enumerate(SITES):
        if q == c:
            out[dy::2, dx::2] = strips(arm, what, p, kind)
    return out


counts = {}
for arm in ('off', 'long'):
    told = [t for k in range(4) for t in json.load(open(OUT + '%s-%s-%d/shots.json' % (name, arm, k)))['joined']['told']]
    for way in ('joined', 'base'):
        counts[arm, way] = [sum(t[k] for t in told if t['arm'] == way) for k in ('near', 'under', 'over')]
bad = lambda k: sum(counts[k][1:])
print('F  near a clipped sample %d; under, over what the shots hold: today %d, %d; mend %d, %d; gone %.2f %%' % (
    counts['off', 'joined'][0], *counts['off', 'joined'][1:], *counts['long', 'joined'][1:], 100 * (1 - bad(('long', 'joined')) / bad(('off', 'joined')))))
print('   the long exposure alone %d, %d' % tuple(counts['off', 'base'][1:]))
ramp = {k: [sum(t['ramp'][i] for q in range(4) for t in json.load(open(OUT + '%s-%s-%d/shots.json' % (name, k, q)))['joined']['told'] if t['arm'] == 'joined') for i in range(3)] for k in ('off', 'long')}
print('   near a sample on the ramp, none clipped: %d; under, over: today %d, %d; mend %d, %d' % (ramp['off'][0], *ramp['off'][1:], *ramp['long'][1:]))
same = far = calm = kept = 0
D = True
for p in range(N):
    near, a, b = strips('off', 'near', p, 'u1'), strips('off', 'joined', p), strips('long', 'joined', p)
    far += (near % 2 == 0).sum()
    same += ((a == b) & (near % 2 == 0)).sum()
    calm += (near == 0).sum()
    kept += ((a == b) & (near == 0)).sum()
    D &= bool(np.array_equal(strips('off', 'base', p), strips('long', 'base', p)))
print('C  further than 4 px from a clipped sample: %.4f %% the same bits (bound 99.9)' % (100 * same / far))
print('   further than 4 px from any sample on the ramp: %.4f %%' % (100 * kept / calm))
print('D  without its short exposure: the same bytes', D)
# Glints: patches of four clipped photosites or more.
greens = [colour(arm, 1) for arm in ('off', 'long')]
seen, n = ndimage.label(colour('off', 1, 'near', 'u1') >= 4, np.ones((3, 3)))
boxes = ndimage.find_objects(seen)
size = np.bincount(seen.ravel())
for c, word in ((1, 'green'), (0, 'red'), (2, 'blue')):
    a, b = greens if c == 1 else [colour(arm, c) for arm in ('off', 'long')]
    peak, area, one, half = [], [], [], []
    for k, box in enumerate(boxes, 1):
        if size[k] < 4:
            continue
        box = tuple(slice(max(s.start - 2, 0), s.stop + 2) for s in box)
        at = ndimage.binary_dilation(seen[box] == k, np.ones((3, 3)), 2)
        x, y = a[box][at], b[box][at]
        h = x.max() / 2
        peak.append(y.max() / x.max()), half.append(h), area.append(((x > h).sum(), (y > h).sum()))
    peak, half, area = map(np.array, (peak, half, area))
    for of, at in (('whose half is over the long exposure\'s clip', half >= 15869), ('fainter', half < 15869)):
        x, y = area[at].T
        off = abs(y / x - 1) > .02
        print('B  %-5s %4d glints %-44s peak under 0.99 on %d (least %.3f), area off by more than 2 %% on %d, of them by one pixel %d; areas summed %.4f' % (
            word, at.sum(), of, (peak[at] < .99).sum(), peak[at].min(initial=9), off.sum(), (off & (abs(y - x) == 1)).sum(), y.sum() / max(x.sum(), 1)), flush=True)

"""Noise in one colour near glints, which judge.py (green) cannot see: how far a pixel's red, or blue, against its green lies from the middle of the 5 x 5 round it, within 8 px of the review's glints and not in their cores.
    python -B hue.py <name>=<light.npy|engine:<window>> ...        the share of pixels off by over a quarter; a made input must raise it: the first arm with the shorter exposure's whole steps (81 DN) laid on its red"""
from scipy import ndimage as nd

from merge import *
from mine import guard
import win

guard(6)


def laid(v):
    out = np.empty((2 * v.shape[1], 2 * v.shape[2], 3), '<f4')
    for p, (dx, dy, c) in zip(v, win.SITES):
        out[dy::2, dx::2, c] = p
    return out


A = {}
for a in sys.argv[1:]:
    k, f = a.split('=')
    A[k] = laid(engine(f[7:]) if f.startswith('engine:') else np.load(f))
first = next(iter(A.values()))
P = np.load('G:/strehl-work/qf-review-joinblack/glints-mend.npy')
near = np.ones(first.shape[:2], bool)
near[P[:, 0], P[:, 1]] = False
d = nd.distance_transform_edt(near)
at = (d < 14) & (first[..., 1] < 6000) & (first[..., 1] > 200)
made = first.copy()
made[..., 0] = np.round(made[..., 0] / 81) * 81
for k, v in {**A, 'made: first with whole steps in red': made}.items():
    row = []
    for c in (0, 2):
        r = np.log2((np.maximum(v[..., c], 0) + 20) / (np.maximum(v[..., 1], 0) + 20))
        e = np.abs(r - nd.median_filter(r, 5))[at]
        row.append('%.2f %% off by over a quarter, 99th part %.2f stops' % (100 * (e > np.log2(1.25)).mean(), np.percentile(e, 99)))
    print('%-36s red %s | blue %s' % (k, *row), flush=True)
print(at.sum(), 'pixels; peak %.2f' % guard.peak)

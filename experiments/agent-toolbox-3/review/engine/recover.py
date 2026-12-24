"""Picture 3 of the proposal: how much of the scratches in one captured plane stands in each finished master?

    python -B recover.py [<name>=<master.tiff> ...]
The place is the picture's own crop (turned picture 2700,3608,400,400), its upper 280 rows, away from the ridge. The
fine detail (log2 of the light, less its 6 px blur) of each master is set beside that of captured plane 106, and, as a
placebo, beside the same plane moved by 24 px. All arrays are read only.
"""
import os
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

SITES = [(0, 4, 5), (6, 1, 7), (8, 2, 9), (10, 11, 3)]
tap = np.memmap('G:/strehl-work/tb3-engine-ports/tap.f32', '<f4', 'r', shape=(131, 12, 768, 768))
y, h = map(int, os.environ.get('ROWS', '3608,280').split(','))
x, w = 2700, 400


def crop(m, x=x, y=y):
    W = m.shape[1]
    return np.rot90(np.asarray(m[x:x + w, W - y - h:W - y], 'f8'))


def plane(k):
    o = np.zeros((1536, 1536), 'f8')
    for s, c in enumerate(SITES):
        o[s >> 1::2, s & 1::2] = tap[k, c[1]]                       # green at each of the four sites
    full = np.zeros((x + w + 40, 9504), 'f8')
    full[2000:2000 + 1536, 5400:5400 + 1536][: full.shape[0] - 2000] = o[: full.shape[0] - 2000]
    return full[..., None]


def fine(v, floor):
    g = np.log2(np.maximum(v, 0) + floor)
    d = gaussian_filter(g, .8) - gaussian_filter(g, 6)
    return d[12:-12, 12:-12]


plane_in_focus = plane(106)
ref = fine(crop(plane_in_focus)[..., 0], 30)
moved = fine(crop(plane_in_focus, y=y + 24)[..., 0], 30)
print('light of plane 106 there: median %.0f DN' % np.median(crop(plane_in_focus)[..., 0]))
print('%-26s %-26s %-22s %s' % ('master', 'correlation with plane 106', 'placebo, moved 24 px', 'gain of detail (slope)'))
for a in sys.argv[1:]:
    name, path = a.split('=', 1)
    m = crop(tifffile.memmap(path, mode='r'))[..., 1]
    d = fine(m, 30 * np.median(m) / np.median(crop(plane_in_focus)[..., 0]))
    c = lambda a, b: np.corrcoef(a.ravel(), b.ravel())[0, 1]      # noqa: E731
    print('%-26s %-26.3f %-22.3f %.2f' % (name, c(d, ref), c(d, moved), (d * ref).sum() / (ref * ref).sum()))
# The tones: the broad light of each master against the same captured plane, blocks of 16 px, less their median offset.
b = lambda v: np.log2(np.maximum(v[:h // 16 * 16, :].reshape(h // 16, 16, 25, 16).mean((1, 3)), 1e-6))      # noqa: E731
r = b(crop(plane_in_focus)[..., 0])
print('broad light against plane 106, stops: median |error| and 90th percentile, after one common factor')
for a in sys.argv[1:]:
    name, path = a.split('=', 1)
    e = b(crop(tifffile.memmap(path, mode='r'))[..., 1]) - r
    e = np.abs(e - np.median(e))
    print('%-26s %.2f %.2f' % (name, np.median(e), np.percentile(e, 90)))

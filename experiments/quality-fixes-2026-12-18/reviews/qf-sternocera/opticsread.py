"""Question 1, read off optics.py: python opticsread.py OPTICS.npz OUT.json

Tiles whose finest-band energy peaks inside the pass at over 6 times its own floor (the product's test for its sharp depth), with 20 planes of room on both sides.
Amplitude = sqrt(energy less noise). (1) The mean curve against distance from the tile's own peak. (2) The width at half height of the energy, the product's figure. (3) What thinning can cost at all: the best
amplitude among the planes kept over the best of all, tile by tile, every phase of the thinning. (4) The same by how steep the tile's surface is, from how far the peaks of the neighbouring tiles lie apart."""
import json
import sys

import numpy as np
from scipy import ndimage as nd

z = np.load(sys.argv[1])
S = np.maximum(z['E'] - z['N'], 0)
P, H, W, _ = S.shape
S = nd.convolve1d(S, [.25, .5, .25], axis=0)[..., :]          # 3 planes together; widens the curve by under 1 % at this width
fine = S[..., 2]
pk = fine.argmax(0)
floor = np.percentile(fine, 10, 0)
ok = (fine.max(0) > 6 * floor) & (pk >= 20) & (pk < P - 20)
# a tile that a glint rules does not count: its three bands must peak within 6 planes of one another
ok &= (np.ptp(S.argmax(0), -1) <= 6)
yx = np.argwhere(ok)
off = np.arange(-20, 21)
C = np.array([[S[pk[y, x] + off, y, x, b] for b in range(3)] for y, x in yx])
A = np.sqrt(C / C[:, :, 20:21])
res = {'tiles': len(yx), 'amplitude at distance (units), median over tiles': {}}
for d in (4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96):
    j = d / 8
    v = [[np.array([np.interp(20 + s * j, np.arange(41), a[b]) for a in A]) for s in (-1, 1)] for b in range(3)]
    res['amplitude at distance (units), median over tiles'][d] = [round(float(np.nanmedian(np.mean(q, 0))), 3) for q in v]


def width(c):
    c = c / c.max()
    i = c.argmax()
    lo = i
    while lo > 0 and c[lo] > .5:
        lo -= 1
    hi = i
    while hi < len(c) - 1 and c[hi] > .5:
        hi += 1
    if c[lo] > .5 or c[hi] > .5:
        return np.nan
    return (hi - 1 + (c[hi - 1] - .5) / (c[hi - 1] - c[hi]) - (lo + (.5 - c[lo]) / (c[lo + 1] - c[lo]))) * 8


w = np.array([[width(np.maximum(S[:, y, x, b] - np.percentile(S[:, y, x, b], 10), 0)) for b in range(3)] for y, x in yx])
res['width at half height of the energy, units, 10 50 90 %'] = [np.nanpercentile(w[:, b], [10, 50, 90]).round(1).tolist() for b in range(3)]
m = np.where(ok, pk, np.nan).astype(float)
steep = np.full((H, W), np.nan)
for y, x in yx:
    n = m[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
    if np.isfinite(n).sum() >= 4:
        steep[y, x] = np.nanmax(np.abs(n - m[y, x])) * 8 / 64
st = np.array([steep[y, x] for y, x in yx])
q = np.nanpercentile(st, [0, 50, 80, 95, 100])
res['steepness, units a px, 0 50 80 95 100 %'] = q.round(2).tolist()
res['kept'] = {}
for n in (3, 6, 9, 12):
    g = []
    for ph in range(n):
        k = np.arange(ph, P, n)
        t = np.sqrt(S[k][:, ok] / S[:, ok].max(0, keepdims=True)).max(0)
        g.append(t)
    g = np.array(g)          # phase, tile, band
    r = {'mean': g.mean((0, 1)).round(4).tolist(), 'worst tenth of tiles and phases': np.percentile(g, 10, (0, 1)).round(4).tolist(), 'phase of the pass itself, mean': g[0].mean(0).round(4).tolist()}
    r['finest band by steepness (flattest half, next 30 %, next 15 %, steepest 5 %)'] = [round(float(g[:, (st >= a) & (st <= b), 2].mean()), 4) for a, b in zip(q, q[1:])]
    res['kept']['step %d' % (8 * n)] = r
nf = np.sqrt(z['N'][:, ok, 2].mean(0) / S[:, ok, 2].max(0))
res['noise over signal at the peak, amplitude, median'] = round(float(np.median(nf)), 3)
print(json.dumps(res, indent=1))
json.dump(res, open(sys.argv[2], 'w'), indent=1)

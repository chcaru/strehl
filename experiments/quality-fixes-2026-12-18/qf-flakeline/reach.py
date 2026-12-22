"""How far from the replaced samples the light is lost (flakes window, 200 px). python reach.py
A site's weight as highlight-fusion.rs sets it: a ramp 0.75 to 0.90 of the pin on the brightest raw sample of the 6 s shots in an 8 x 8 window."""
import numpy as np, tifffile
from scipy import ndimage as ndi
import rawpic
from prof import C
x0, y0, s = 3180, 4995, 192
cam = lambda t: (np.asarray(tifffile.memmap(f'runs/{t}/master.tiff', mode='r')[y0:y0+s, x0:x0+s]).astype(float) @ C.T)[..., 1]
W = {}; B = {}
for p in rawpic.P:
    g, top = rawpic.gather('flakes', 'base', int(p), x0, y0, s, s); m = ndi.maximum_filter(top, size=8); q = np.clip((m - .75) / .15, 0, 1); W[int(p)] = q * q * (3 - 2 * q); B[int(p)] = (g[..., 1], m)
base, var, no, off = (cam(t) for t in ('base', 'varbase', 'nohl', 'restoreoff'))
raw = rawpic.gather('flakes', 'short', 74, x0, y0, s, s)[0][..., 1] * 9.94
any_ = np.max([W[p] for p in W], 0); n_ = np.sum([W[p] > 0 for p in W], 0)
print('planes', len(W), 'replaced at all: px of window in plane 74: %.1f %%, in any plane %.1f %%' % (100 * (W[74] > 0).mean(), 100 * (any_ > 0).mean()))
for x, y in ((3310, 5075), (3265, 5030), (3250, 5115), (3260, 5170), (3245, 5145), (3290, 5050)):
    j, i = y - y0, x - x0; k = np.s_[j-1:j+2, i-1:i+2]
    print((x, y), '6 s green pl 74 %.3f; brightest 6 s sample in the 8 px window %.3f; weight pl 74 %.2f; planes replaced here %d of %d; nearest replaced px in plane 74 %.1f px; nearest pinned %.1f px' % (
        B[74][0][k].mean(), B[74][1][j, i], W[74][j, i], n_[j, i], len(W), ndi.distance_transform_edt(W[74] <= 0)[j, i], ndi.distance_transform_edt(rawpic.gather('flakes', 'base', 74, x0, y0, s, s)[1] < .999)[j, i]))
bright = raw > .15
for nm, d in (('distance outside the px replaced in plane 74', ndi.distance_transform_edt(W[74] <= 0)), ('outside those replaced in any plane', ndi.distance_transform_edt(any_ <= 0))):
    print(nm)
    for lo, hi in ((-1, 0), (0, 1.5), (1.5, 3), (3, 5), (5, 8), (8, 12), (12, 16), (16, 24), (24, 32), (32, 48), (48, 80)):
        m = (d > lo) & (d <= hi)
        if m.sum() > 30: print('  %4.1f to %4.1f px: %6d px; default less base-arm, median %+.4f mean %+.4f of white; median |change| over raw %.3f; share changed by over 5 %% of the raw: %.3f' % (max(lo, 0), hi, m.sum(), np.median((base - var)[m]), (base - var)[m].mean(), np.median(np.abs(base - var)[m] / raw[m]), (np.abs(base - var)[m] > .05 * raw[m]).mean()))

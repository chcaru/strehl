"""Review of qf-step34: noise and the ground in the owner's exports (the lane's decoded AVIFs or the review's
SDR TIFFs), arm against arm.

    python -I noise-export.py <out.txt> <kind: hdr|sdr> <label>=<file> ...   (the first is the reference)

hdr: a decoded AVIF (`rv.py cache`: 10-bit PQ codes, Rec.2020). sdr: a 16-bit sRGB TIFF (step-pair-develop).
Per 16 px cell of the reference: the level (display luminance) and the high-pass grain (standard deviation of
the image minus its 1.5 px Gaussian, on the green channel's code values). Units: 10-bit PQ codes for hdr,
8-bit sRGB code values (16-bit / 257) for sdr; one 10-bit PQ code is near the threshold of a visible step in
the darks.
Cells: ground = the reference cell's peak below 0.2 % of reference white; dark smooth subject = level between
0.5 % and 8 % of reference white, outside the ground, and in the lowest 30 % of reference grain at that level.
Reported: per arm the ground's code distribution (share at code 0, p99.9, max) and the median grain of dark
smooth cells, in three level bins.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

CELL = 16
out, kind = sys.argv[1], sys.argv[2]
arms = [a.split('=', 1) for a in sys.argv[3:]]
M1, M2, C1, C2, C3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32


def load(p):
    if p.endswith('.npy'):
        return np.load(p, mmap_mode='r')
    import tifffile
    return tifffile.memmap(p)


def rel(code):
    """display luminance relative to reference white, from the green channel's code value (approximate)."""
    if kind == 'hdr':
        e = np.clip(code / 1023.0, 0, 1)
        p = np.power(e, 1 / M2)
        return 10000 * np.power(np.maximum(p - C1, 0) / (C2 - C3 * p), 1 / M1) / 203.0
    x = code / 65535.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def scale(code):
    return code if kind == 'hdr' else code / 257.0


def cells(p):
    a = load(p)
    H, W = a.shape[:2]
    hc, wc = H // CELL, W // CELL
    lev, grain, peak, zero = (np.zeros((hc, wc)) for _ in range(4))
    for s0 in range(0, hc * CELL, 512):
        s1 = min(s0 + 512, hc * CELL)
        y0, y1 = max(0, s0 - 8), min(H, s1 + 8)
        g = np.asarray(a[y0:y1, :, 1], dtype=np.float32)
        hp = scale(g - ndi.gaussian_filter(g, 1.5))
        r = rel(g)
        sl = slice(s0 - y0, s0 - y0 + (s1 - s0))
        def cs(x, f):
            return f(x[sl, : wc * CELL].reshape(-1, CELL, wc, CELL), axis=(1, 3))
        lev[s0 // CELL:s1 // CELL] = cs(r, np.mean)
        grain[s0 // CELL:s1 // CELL] = cs(hp, np.std)
        peak[s0 // CELL:s1 // CELL] = cs(r, np.max)
        zero[s0 // CELL:s1 // CELL] = cs((np.asarray(a[y0:y1], dtype=np.float32).max(axis=2) == 0).astype(np.float32), np.mean)
    return lev, grain, peak, zero


res = {lab: cells(p) for lab, p in arms}
lab0 = arms[0][0]
lev, grain, peak, _ = res[lab0]
ground = ndi.binary_erosion(peak < 0.002, iterations=2)
lines = ['%s exports; reference %s; cells %d x %d; ground cells %d' % (kind, lab0, *lev.shape, ground.sum())]
for lab, (l, g, pk, z) in res.items():
    lines.append('  %-6s ground: share of pixels at code 0 (all channels) %.4f; ground cell level p50 %.2e p99.9 %.2e max %.2e (relative to reference white)' % (
        lab, z[ground].mean(), np.median(l[ground]), np.percentile(pk[ground], 99.9), pk[ground].max()))
for lo, hi in ((0.005, 0.015), (0.015, 0.035), (0.035, 0.08)):
    m = ~ground & (lev >= lo) & (lev < hi)
    if m.sum() < 50:
        lines.append('  level %.3f-%.3f: %d cells, too few' % (lo, hi, m.sum()))
        continue
    sm = m & (grain <= np.percentile(grain[m], 30))
    row = '  dark smooth cells, level %.3f-%.3f of reference white (n %d): median grain ' % (lo, hi, sm.sum())
    row += '; '.join('%s %.3f' % (lab, np.median(r[1][sm])) for lab, r in res.items())
    unit = '10-bit PQ codes' if kind == 'hdr' else '8-bit sRGB codes'
    lines.append(row + ' (%s)' % unit)
open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('\n'.join(lines))

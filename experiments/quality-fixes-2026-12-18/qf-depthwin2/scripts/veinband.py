"""qf-depthwin2: where a tile's band-pass loss sits (the prototype's "softer vein" tile).

    python -I veinband.py <today master.tiff> <arm master.tiff> x y size

Luma (BT.709) of both masters over the tile plus a 16 px margin; the audit's bands (difference of Gaussians,
0.7-1.4 and 1.4-2.8 px). For each band: rms ratio arm / today over the tile; today's band energy sorted by
pixel and the arm's energy over the same pixels, for the top 1, 5 and 20 % of today's pixels and the rest;
the same with the pixels split by today's colour (cyan-ish: B and G both over 1.15 R; the rest). Read only.
"""
import sys

import numpy as np
import scipy.ndimage as ndi
import tifffile


def crop(path, x0, y0, w, h):
    m = tifffile.memmap(path)
    return np.asarray(m[y0:y0 + h, x0:x0 + w, :3], dtype=np.float64)


def bands(y):
    g07, g14, g28 = (ndi.gaussian_filter(y, s) for s in (0.7, 1.4, 2.8))
    return g07 - g14, g14 - g28


today_p, arm_p = sys.argv[1], sys.argv[2]
x, y, s = (int(v) for v in sys.argv[3:6])
M = 16
t = crop(today_p, x - M, y - M, s + 2 * M, s + 2 * M)
a = crop(arm_p, x - M, y - M, s + 2 * M, s + 2 * M)
lum = lambda c: c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
inner = (slice(M, M + s), slice(M, M + s))
tc = t[inner]
cyan = ((tc[..., 2] > 1.15 * tc[..., 0]) & (tc[..., 1] > 1.15 * tc[..., 0])).ravel()
print('tile (%d, %d) %d px; today luma mean %.4f, arm %.4f; cyan-ish share of today %.3f' % (
    x, y, s, lum(t)[inner].mean(), lum(a)[inner].mean(), cyan.mean()))
for name, bt, ba in zip(('band 1 (0.7-1.4)', 'band 2 (1.4-2.8)'), bands(lum(t)), bands(lum(a))):
    et, ea = (bt[inner] ** 2).ravel(), (ba[inner] ** 2).ravel()
    print('%s: rms ratio %.3f' % (name, np.sqrt(ea.sum() / et.sum())))
    order = np.argsort(et)[::-1]
    n = et.size
    prev = 0
    for q in (0.01, 0.05, 0.20, 1.0):
        sel = order[prev:int(round(q * n))]
        print('   today top %5.1f %%..%5.1f %%: share of today energy %.3f, arm energy / today there %.3f, '
              'share of today energy lost here %.3f' % (
                  100 * prev / n, 100 * q, et[sel].sum() / et.sum(), ea[sel].sum() / max(et[sel].sum(), 1e-30),
                  (et[sel].sum() - ea[sel].sum()) / max(et.sum() - ea.sum(), 1e-30)))
        prev = int(round(q * n))
    for lab, msk in (('cyan-ish', cyan), ('other', ~cyan)):
        if msk.any():
            print('   %-8s px %4d: share of today energy %.3f, arm / today %.3f' % (
                lab, msk.sum(), et[msk].sum() / et.sum(), ea[msk].sum() / max(et[msk].sum(), 1e-30)))

"""Light the merge adds on dark ground beside in-focus silhouettes, against the plane in focus there.

  python halo.py <bt-config.json> <result.depth.tif> <out.json>

Uses bt.py's config (arms, frames, the chosen pairs) and the default render's depth map.
Edge tile: 256 master px; at least 15 % of its depth cells have a measured peak with focus in
[a - 0.5, a + 1.5] (an edge in focus at plane a, a chosen pair) and at least 25 % have none (ground).
Per edge tile, in linear green, with plane a registered to the arm as in bt.py:
  * silhouette = plane a smoothed (sigma 2 px) above g0 + 0.25 (s50 - g0), g0 the tile's 10th
    percentile, s50 the median inside the brighter half: the subject as the in-focus plane draws it;
  * ground rings by distance from the silhouette: 2-6, 6-12, 12-24, 24-48 px, outside the silhouette,
    and only where the depth map has no measured peak (no other subject part); far = 48-96 px;
  * excess(image, ring) = (mean(ring) - mean(far)) / (s50 - g0): light on the ground, in units of
    the edge's own contrast.
Reported: excess of each arm and of plane a, and arm minus plane (what the merge adds). Plane b (a + 1)
is scored too: two planes of the same edge must agree to within the instrument's noise (control).
Placebo: plane a against itself reads 0 by construction (not reported). Planted halo: the arm plus
a Gaussian (sigma 8 px) of the silhouette x 0.02 must read about +0.02 x its ring profile.
"""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage
from skimage.registration import phase_cross_correlation

cfg = json.load(open(sys.argv[1]))
dtif = sys.argv[2]
side = json.load(open(dtif.replace('.depth.tif', '.depth.json')))
pages = tifffile.TiffFile(dtif).pages
depth, contrast = pages[0].asarray(), pages[1].asarray()
ox, oy = side['analysis_origin_plane_px']
cell = side['cell_plane_px']
T, P = 256, 32
R = T + 2 * P
masters = {k: tifffile.memmap(p) for k, p in cfg['masters'].items()}
frames = {str(k): tifffile.memmap(p) for k, p in cfg['frames'].items()}
ref = cfg.get('ref', 'def')
H, W = masters[ref].shape[:2]
pairs = cfg['pairs']
RINGS = [(2, 6), (6, 12), (12, 24), (24, 48)]


def green(mm, x, y, w, h):
    hh, ww = mm.shape[:2]
    ya, yb, xa, xb = max(0, y), min(hh, y + h), max(0, x), min(ww, x + w)
    out = np.zeros((h, w))
    if yb > ya and xb > xa:
        out[ya - y:yb - y, xa - x:xb - x] = np.asarray(mm[ya:yb, xa:xb, 1], np.float64)
    return out


bp = lambda g: ndimage.gaussian_filter(g, 1.0) - ndimage.gaussian_filter(g, 4.0)


def fshift(img, dy, dx):
    ky = np.fft.fftfreq(img.shape[0])[:, None]
    kx = np.fft.fftfreq(img.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (ky * dy + kx * dx))).real


def cells(x, y, w, h):
    c0x, c1x = (x // 2 - ox) // cell, ((x + w) // 2 - ox) // cell
    c0y, c1y = (y // 2 - oy) // cell, ((y + h) // 2 - oy) // cell
    if c0x < 0 or c0y < 0 or c1y > depth.shape[0] or c1x > depth.shape[1]:
        return None
    return c0x, c1x, c0y, c1y


def glob_offset(k, x, y):
    a = bp(green(masters[ref], x - 256, y - 256, 768, 768))
    f = bp(green(frames[k], x - 256, y - 256, 768, 768))
    s, _, _ = phase_cross_correlation(a, f, upsample_factor=1, normalization=None)
    return int(round(s[0])), int(round(s[1]))


out = {'rings': RINGS, 'tiles': []}
for a in pairs:
    ka, kb = str(a), str(a + 1)
    if ka not in frames or kb not in frames:
        continue
    offs = {}
    for y in range(64, H - T - 64, T // 2):
        for x in range(64, W - T - 64, T // 2):
            c = cells(x, y, T, T)
            if c is None:
                continue
            d = depth[c[2]:c[3], c[0]:c[1]]
            ok = contrast[c[2]:c[3], c[0]:c[1]] > 0
            near = ok & (d >= a - 0.5) & (d <= a + 1.5)
            if near.mean() < 0.15 or (~ok).mean() < 0.25:
                continue
            row = {'x': x, 'y': y, 'a': a, 'arms': {}}
            imgs = {}
            for k in (ka, kb):
                if k not in offs:
                    offs[k] = (0, 0) if cfg.get('frames_native') else glob_offset(k, x + T // 2, y + T // 2)
                dy, dx = offs[k]
                f = green(frames[k], x - P - dx, y - P - dy, R, R)
                refw = green(masters[ref], x - P, y - P, R, R)
                s, _, _ = phase_cross_correlation(bp(refw), bp(f), upsample_factor=20, normalization=None)
                if np.max(np.abs(s)) > 6:
                    s = np.zeros(2)
                imgs['plane' + ('A' if k == ka else 'B')] = fshift(f, s[0], s[1])
            for arm, mm in masters.items():
                imgs[arm] = green(mm, x - P, y - P, R, R)
            A = imgs['planeA']
            sm = ndimage.gaussian_filter(A, 2.0)
            g0 = np.percentile(sm, 10)
            hi = sm[sm > np.percentile(sm, 50)]
            s50 = float(np.median(hi))
            if s50 - g0 <= 0:
                continue
            sil = sm > g0 + 0.25 * (s50 - g0)
            if sil.mean() < 0.05 or sil.mean() > 0.7:
                continue
            dist = ndimage.distance_transform_edt(~sil)
            # depth cells without a peak, upsampled to master px over the window
            iy = ((np.arange(y - P, y - P + R) // 2 - oy) // cell).clip(0, depth.shape[0] - 1)
            ix = ((np.arange(x - P, x - P + R) // 2 - ox) // cell).clip(0, depth.shape[1] - 1)
            cg = contrast[iy[:, None], ix[None, :]] <= 0
            far = (dist >= 48) & (dist < 96) & cg
            if far.sum() < 200:
                continue
            imgs['plant-halo'] = imgs[ref] + 0.02 * (s50 - g0) * ndimage.gaussian_filter(sil.astype(float), 8.0)
            rings = [(dist >= lo) & (dist < hi_) & cg for lo, hi_ in RINGS]
            if min(r.sum() for r in rings) < 100:
                continue
            for name, im in imgs.items():
                fm = im[far].mean()
                row['arms'][name] = [float((im[r].mean() - fm) / (s50 - g0)) for r in rings]
            row['contrast_dn'] = float(s50 - g0)
            out['tiles'].append(row)
    print('pair', a, 'edge tiles', sum(1 for t in out['tiles'] if t['a'] == a), flush=True)

names = list(out['tiles'][0]['arms']) if out['tiles'] else []
print('\nmedian excess over far ground, in units of the edge contrast, rings', RINGS, '(n = %d tiles)' % len(out['tiles']))
for n in names:
    v = np.array([t['arms'][n] for t in out['tiles']])
    print('%-16s %s' % (n, '  '.join('%+.4f' % m for m in np.median(v, 0))))
for n in names:
    if n.startswith('plane'):
        continue
    v = np.array([np.array(t['arms'][n]) - np.array(t['arms']['planeA']) for t in out['tiles']])
    lo, hi_ = np.percentile([np.median(v[np.random.default_rng(i).integers(0, len(v), len(v))], 0) for i in range(300)], [5, 95], 0)
    print('%-16s minus plane a: %s' % (n, '  '.join('%+.4f [%+.4f,%+.4f]' % (m, l, h) for m, l, h in zip(np.median(v, 0), lo, hi_))))
v = np.array([np.array(t['arms']['planeB']) - np.array(t['arms']['planeA']) for t in out['tiles']])
print('%-16s minus plane a: %s   (control: two planes of the edge)' % ('planeB', '  '.join('%+.4f' % m for m in np.median(v, 0))))
json.dump(out, open(sys.argv[3], 'w'))

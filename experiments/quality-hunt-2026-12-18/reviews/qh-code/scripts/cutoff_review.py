"""Second look, negative "the restoration's blue cutoff costs nothing in today's default": two renders of
the moth with the cutoffs given, today's rule (blue 1.15 x green) against blue at green's; every other
setting the desktop's. The lane measured blue's band power only; a mis-set blue filter would show as a
blue halo or fringe beside edges at low frequency, which the 1 px colour-difference smoothing keeps.

    python -I cutoff_review.py <rule master> <blue-at-green master> <out dir> <x,y,s> [...]

Per window: dE OKLab x100 between the arms over visible pixels (p50, p95, p99, share over 1 and 2);
the same on edge classes (bright and dark side of strong green edges) with the signed mean of OKLab b
(blue-yellow); blue's band power ratio (blue-at-green over rule) by band; a dE map x10 and a pair at native
scale (linear / display white, clipped, sRGB-coded).
"""
import json
import sys

import imagecodecs
import numpy as np
import tifffile
from scipy import ndimage as ndi

a_p, b_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
wins = [tuple(map(int, w.split(','))) for w in sys.argv[4:]]
desc = tifffile.TiffFile(a_p).pages[0].description
white = json.loads(desc.split('DisplayBaseline:')[1].strip().splitlines()[0])['white']
ma, mb = tifffile.memmap(a_p, mode='r'), tifffile.memmap(b_p, mode='r')
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])
ok = lambda v: np.cbrt(np.maximum(v / white, 0) @ M1.T) @ M2.T
enc = lambda v: np.where(np.clip(v, 0, 1) <= 0.0031308, 12.92 * np.clip(v, 0, 1),
                         1.055 * np.clip(v, 0, 1) ** (1 / 2.4) - 0.055)
whole = np.asarray(ma[::4, ::4], np.float64), np.asarray(mb[::4, ::4], np.float64)
same = np.mean(np.all(whole[0] == whole[1], axis=-1))
print(f'white {white}; whole picture at stride 4: samples identical in {100 * same:.2f} %')
for (x, y, s) in wins:
    a = np.asarray(ma[y:y + s, x:x + s], np.float64)
    b = np.asarray(mb[y:y + s, x:x + s], np.float64)
    la, lb = ok(a), ok(b)
    d = 100 * np.sqrt(((la - lb) ** 2).sum(-1))
    lum = a @ [0.2126, 0.7152, 0.0722]
    vis = lum > white / 256
    g = a[..., 1]
    lo, hi = ndi.minimum_filter(g, 3), ndi.maximum_filter(g, 3)
    bright = vis & (g >= 3 * np.maximum(lo, 1e-9)) & (lum < white)
    dark = vis & (g <= hi / 3)
    q = lambda m: (f'p50 {np.median(d[m]):.2f} p95 {np.percentile(d[m], 95):.2f} p99 {np.percentile(d[m], 99):.2f} '
                   f'over 1 {100 * np.mean(d[m] > 1):.2f} % over 2 {100 * np.mean(d[m] > 2):.2f} %') if m.sum() > 20 else 'n/a'
    print(f'window ({x}, {y}) {s}: visible {vis.sum()} px: dE {q(vis)}')
    for name, m in (('bright side', bright), ('dark side', dark)):
        if m.sum() > 20:
            print(f'   {name} {m.sum()} px: dE {q(m)}; mean OKLab b x100 rule {100 * la[m][:, 2].mean():+.3f} '
                  f'blue-at-green {100 * lb[m][:, 2].mean():+.3f}')
    win = np.outer(np.hanning(s), np.hanning(s))
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(s), np.fft.fftfreq(s), indexing='ij'))
    pa = np.abs(np.fft.fft2((a[..., 2] - a[..., 2].mean()) * win)) ** 2
    pb = np.abs(np.fft.fft2((b[..., 2] - b[..., 2].mean()) * win)) ** 2
    print('   blue power, blue-at-green / rule: ' + ' '.join(
        f'{l:.2f}-{h:.2f}: {pb[(f >= l) & (f < h)].sum() / pa[(f >= l) & (f < h)].sum():.3f}'
        for l, h in ((0.01, 0.05), (0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.5))))
    gut = np.full((s, 4, 3), 128, np.uint8)
    imagecodecs.imwrite(f'{out}/moth-x{x}-y{y}-s{s}-cutoff-rule-vs-bluegreen.png',
                        np.concatenate([(enc(a / white) * 255 + .5).astype(np.uint8), gut,
                                        (enc(b / white) * 255 + .5).astype(np.uint8)], 1))
    imagecodecs.imwrite(f'{out}/moth-x{x}-y{y}-s{s}-cutoff-de-x10.png',
                        (np.clip(d / 10, 0, 1) * 255 + .5).astype(np.uint8))

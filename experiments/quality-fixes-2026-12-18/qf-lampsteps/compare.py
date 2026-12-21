"""qf-lampsteps, question 3: where a planted plane step reaches a finished master, and how abruptly.

    python -I compare.py <base master.tiff> <arm master.tiff> <out prefix> [--expect G]

Per pixel, the arm's green over the base's (linear masters of the same capture and map). Lit pixels: base green
at least 0.02 of its 99.9th percentile. Printed: the distribution of the ratio over lit pixels, the share near 1
and near the planted gain G, and the ratio's change over 4 px across x and y (a seam is a large change over a
short distance where the ratio map has two levels). Written: <prefix>-ratio.png (box-downscaled by 8, grey 128
= 1, +-G-1 full scale; orientation only) and <prefix>-seams.txt, the 12 places (64 px tiles) with the largest
95th percentile of the 4 px change among lit pixels, for crops.

Fooled by: anything else that differs between the arms (here only the planted frames; the alignment of each arm
is solved by its own render, so the maps are compared separately), noise at low light (the lit floor keeps it
out), and clipping (a pinned pixel cannot rise; the highlight companions replace them).
"""
import sys

import numpy as np
import tifffile
from PIL import Image


def main():
    a = tifffile.imread(sys.argv[1])[..., 1].astype(np.float32)
    b = tifffile.imread(sys.argv[2])[..., 1].astype(np.float32)
    out = sys.argv[3]
    g = float(sys.argv[sys.argv.index('--expect') + 1]) if '--expect' in sys.argv else None
    lit = a >= 0.02 * np.percentile(a[::5, ::5], 99.9)
    r = np.where(lit, b / np.maximum(a, 1e-9), np.nan)
    v = r[lit]
    q = np.percentile(v, [1, 5, 25, 50, 75, 95, 99])
    print('lit px %d (%.1f %%); ratio percentiles 1/5/25/50/75/95/99: %s' % (
        lit.sum(), 100 * lit.mean(), ' '.join('%.4f' % x for x in q)))
    if g:
        print('share within 0.5 %% of 1: %.3f; within 0.5 %% of %.4f: %.3f; between: %.3f' % (
            np.mean(np.abs(v - 1) < 0.005), g, np.mean(np.abs(v - g) < 0.005 * g),
            np.mean((np.abs(v - 1) >= 0.005) & (np.abs(v - g) >= 0.005 * g))))
    dx = np.abs(r[:, 4:] - r[:, :-4])
    dy = np.abs(r[4:, :] - r[:-4, :])
    for name, d in (('x', dx), ('y', dy)):
        w = d[np.isfinite(d)]
        print('4 px change of the ratio along %s: p50 %.4f p99 %.4f p99.9 %.4f max %.4f' % (
            name, *np.percentile(w, [50, 99, 99.9]), w.max()))
    h, w = r.shape
    f = 8
    small = np.nanmean(r[:h // f * f, :w // f * f].reshape(h // f, f, w // f, f), axis=(1, 3))
    span = abs(g - 1) if g else 0.1
    img = np.clip(128 + 127 * (np.nan_to_num(small, nan=1.0) - 1) / span, 0, 255).astype(np.uint8)
    Image.fromarray(img).save(out + '-ratio.png')
    t = 64
    places = []
    dd = np.full_like(r, np.nan)
    dd[:, :-4] = dx
    for y in range(0, h - t + 1, t):
        for x in range(0, w - t + 1, t):
            blk = dd[y:y + t, x:x + t]
            blk = blk[np.isfinite(blk)]
            if blk.size > t * t // 2:
                places.append((float(np.percentile(blk, 95)), x, y, float(np.nanmedian(r[y:y + t, x:x + t]))))
    places.sort(reverse=True)
    with open(out + '-seams.txt', 'w') as fh:
        for p in places[:12]:
            fh.write('x %d y %d p95 4px change %.4f median ratio %.4f\n' % (p[1], p[2], p[0], p[3]))
    print('top seam tiles:', places[:5])


if __name__ == '__main__':
    main()

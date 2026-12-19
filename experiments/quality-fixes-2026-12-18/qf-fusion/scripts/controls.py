"""qf-fusion: controls of a fix against its base, on two linear masters (float TIFF, BT.709, opened read only).

    python -I controls.py <base.tiff> <fix.tiff> [hue x y w h] ...

Printed:
- changed: the share of pixels whose largest channel moved by more than 1 % of max(base, 0.01), and how many of
  those lie farther than 64 px from any base pixel over 1.0 (white): a fix that acts only beside fused
  highlights changes nothing far from them.
- glint cores: the 400 brightest local maxima of base luma over 2.0 (15 px apart), luma fix / base there: median,
  p5, p95 and the share under 0.9 (a core lost) or over 1.1.
- ground: the four 256 px corners' mean luma, base and fix, and the lowest.
- hue boxes (`hue x y w h`): over the box's pixels with largest channel over 1, the median R/G and B/G and the
  luma-weighted mean of each, base and fix (the dragonfly's cyan).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

Y = np.array([0.2126, 0.7152, 0.0722], np.float32)


def rows(m, step=512):
    for y in range(0, m.shape[0], step):
        yield y, np.asarray(m[y:y + step]).astype(np.float32)


def main():
    bp, fp = sys.argv[1], sys.argv[2]
    b, f = tifffile.memmap(bp, mode='r'), tifffile.memmap(fp, mode='r')
    H, W = b.shape[:2]
    # Bright mask (base max over 1), dilated by 64 px, at 1/8 scale to keep memory small.
    s = 8
    bright = np.zeros((H // s + 1, W // s + 1), bool)
    changed_total = 0
    changed_px = []
    for y, a in rows(b):
        mx = a.max(-1) > 1.0
        yy, xx = np.nonzero(mx)
        bright[(y + yy) // s, xx // s] = True
    near = ndi.binary_dilation(bright, iterations=64 // s + 1)
    far_changed = 0
    for (y, a), (_, c) in zip(rows(b), rows(f)):
        d = np.abs(c - a).max(-1) > 0.01 * np.maximum(a.max(-1), 0.01)
        changed_total += int(d.sum())
        yy, xx = np.nonzero(d)
        far = ~near[(y + yy) // s, xx // s]
        far_changed += int(far.sum())
        if far.any():
            changed_px += list(zip((xx[far])[:5], (y + yy[far])[:5]))
    print('changed: %.4f %% of pixels by over 1 %%; %d of them farther than 64 px from base > 1.0 %s' % (
        100.0 * changed_total / (H * W), far_changed, changed_px[:5]))
    # Glint cores.
    peaks = []
    for y, a in rows(b, 1024):
        lum = a @ Y
        mxf = ndi.maximum_filter(lum, 15)
        yy, xx = np.nonzero((lum == mxf) & (lum > 2.0))
        peaks += [(float(lum[j, i]), i, y + j) for j, i in zip(yy, xx)]
    peaks.sort(reverse=True)
    peaks = peaks[:400]
    ratios = []
    for v, x, y in peaks:
        fv = float(np.asarray(f[y, x]).astype(np.float32) @ Y)
        ratios.append(fv / v)
    r = np.array(ratios)
    if len(r):
        print('glint cores: %d peaks over 2.0; luma fix/base median %.4f p5 %.4f p95 %.4f; under 0.9: %d, over 1.1: '
              '%d' % (len(r), np.median(r), np.percentile(r, 5), np.percentile(r, 95), (r < 0.9).sum(),
                      (r > 1.1).sum()))
        worst = sorted(zip(r, peaks))[:3]
        print('  lowest: %s' % ', '.join('%.3f at (%d, %d) base %.2f' % (q, p[1], p[2], p[0]) for q, p in worst))
    # Ground corners.
    out = []
    for m in (b, f):
        c = []
        for (y, x) in ((0, 0), (0, W - 256), (H - 256, 0), (H - 256, W - 256)):
            blk = np.asarray(m[y:y + 256, x:x + 256]).astype(np.float32) @ Y
            c.append(float(blk.mean()))
        out.append(c)
    print('ground corners mean luma: base %s, fix %s; lowest %.6f / %.6f' % (
        ' '.join('%.6f' % v for v in out[0]), ' '.join('%.6f' % v for v in out[1]), min(out[0]), min(out[1])))
    args = sys.argv[3:]
    while args:
        assert args[0] == 'hue'
        x, y, w, h = (int(v) for v in args[1:5])
        args = args[5:]
        for name, m in (('base', b), ('fix', f)):
            a = np.asarray(m[y:y + h, x:x + w]).astype(np.float32)
            sel = a.max(-1) > 1.0
            R, G, B = a[..., 0][sel], a[..., 1][sel], a[..., 2][sel]
            lum = a[sel] @ Y
            print('hue box (%d,%d %dx%d) %s: px %d; median R/G %.3f B/G %.3f; luma-weighted R/G %.3f B/G %.3f; '
                  'mean luma %.3f' % (x, y, w, h, name, sel.sum(), np.median(R / G), np.median(B / G),
                                      (R * lum).sum() / (G * lum).sum(), (B * lum).sum() / (G * lum).sum(),
                                      lum.mean()))


if __name__ == '__main__':
    main()

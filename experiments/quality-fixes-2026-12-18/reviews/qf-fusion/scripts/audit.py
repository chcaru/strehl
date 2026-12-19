"""qf-review-fusion: whole-frame audit of an arm (B) against a reference (A), linear masters (float TIFF, RGB,
BT.709, white = 1.0), opened read only.

    python -I audit.py <A master> <B master> <out prefix>

Measures, over the whole frame (no rectangles chosen in advance):
  change   per 64 px tile, mean |Y_B - Y_A| over (mean Y_A + 0.001); tiles over 1 % and 5 %, the top ten
  glints   connected components of max(Y_A, Y_B) > 1 whose peak in A is over 2: per component the peak ratio
           B/A, the integrated ratio (sum of Y over the component grown by 2 px), the area over white ratio,
           and for components of 50 px or more the spread of log2 Y inside (texture) B/A
  hue      pixels whose largest channel in A is over 0.5: hue as (log2 R/G, log2 B/G); the distance B - A
  rims     rings around the pixels with Y_A > 4 (fused far over white): mean Y_B / mean Y_A in rings of 1-4,
           4-16, 16-64, 64-256 px, and the share of ring pixels darker or brighter in B by over 5 %
  ground   tiles whose p99.9 luma in A is under 0.002: mean and largest |Y_B - Y_A|, and the largest Y_B
Writes <out prefix>-tiles.npz (the change map) and prints a table.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
T = 64


def luma(m, rows=512):
    H, W = m.shape[:2]
    y = np.empty((H, W), np.float32)
    for r in range(0, H, rows):
        y[r:r + rows] = np.asarray(m[r:r + rows]).astype(np.float32) @ LUMA
    return y


def q(v, ps=(1, 5, 50, 95, 99)):
    if len(v) == 0:
        return 'n 0'
    p = np.percentile(v, ps)
    return 'n %d ' % len(v) + ' '.join('p%g %.3f' % (a, b) for a, b in zip(ps, p))


def main():
    pa, pb, out = sys.argv[1:4]
    ma, mb = tifffile.memmap(pa, mode='r'), tifffile.memmap(pb, mode='r')
    ya, yb = luma(ma), luma(mb)
    H, W = ya.shape
    print('A', pa)
    print('B', pb)
    # change
    th, tw = H // T, W // T
    da = np.abs(yb - ya)[:th * T, :tw * T].reshape(th, T, tw, T).mean(axis=(1, 3))
    ma_ = ya[:th * T, :tw * T].reshape(th, T, tw, T).mean(axis=(1, 3))
    rel = da / (ma_ + 1e-3)
    np.savez_compressed(out + '-tiles.npz', rel=rel, da=da, mean_a=ma_)
    order = np.argsort(rel.ravel())[::-1][:10]
    print('change: tiles %d; over 1 %% %d, over 5 %% %d, over 20 %% %d; top: %s' % (
        rel.size, (rel > 0.01).sum(), (rel > 0.05).sum(), (rel > 0.2).sum(),
        ' '.join('(%d,%d)%.3f' % ((i % tw) * T, (i // tw) * T, rel.ravel()[i]) for i in order)))
    # glints
    lab, n = ndi.label(np.maximum(ya, yb) > 1.0)
    idx = np.arange(1, n + 1)
    pk_a = ndi.maximum(ya, lab, idx)
    pk_b = ndi.maximum(yb, lab, idx)
    area_a = ndi.sum(ya > 1.0, lab, idx)
    area_b = ndi.sum(yb > 1.0, lab, idx)
    keep = pk_a > 2.0
    grown = ndi.grey_dilation(lab, size=5)
    sa = ndi.sum(ya, grown, idx)
    sb = ndi.sum(yb, grown, idx)
    pr = (pk_b / pk_a)[keep]
    ir = (sb / sa)[keep]
    ar = (area_b / np.maximum(area_a, 1))[keep]
    print('glints (components over white with peak_A > 2): %d of %d' % (keep.sum(), n))
    print('  peak B/A       ' + q(pr))
    print('  integrated B/A ' + q(ir))
    print('  area>1 B/A     ' + q(ar))
    worst = idx[keep][np.argsort(pr)[:5]]
    best = idx[keep][np.argsort(pr)[::-1][:5]]
    com = ndi.center_of_mass(np.ones_like(ya), lab, list(worst) + list(best))
    print('  lowest peak ratios at  %s' % ' '.join('(%d,%d) %.3f [peakA %.1f]' % (
        c[1], c[0], pk_b[i - 1] / pk_a[i - 1], pk_a[i - 1]) for c, i in zip(com[:5], worst)))
    print('  highest peak ratios at %s' % ' '.join('(%d,%d) %.3f [peakA %.1f]' % (
        c[1], c[0], pk_b[i - 1] / pk_a[i - 1], pk_a[i - 1]) for c, i in zip(com[5:], best)))
    # peak ratio by height of the glint
    for lo_, hi_ in ((2, 4), (4, 8), (8, 16), (16, 1e9)):
        s = (pk_a[keep] >= lo_) & (pk_a[keep] < hi_)
        print('  peak_A %g..%g: peak B/A %s' % (lo_, hi_, q(pr[s], (5, 50, 95))))
    big = keep & (ndi.sum(np.ones_like(ya), lab, idx) >= 50)
    tex = []
    objs = ndi.find_objects(lab)
    for i in idx[big]:
        sl = objs[i - 1]
        m = lab[sl] == i
        la, lb = np.log2(np.maximum(ya[sl][m], 1e-6)), np.log2(np.maximum(yb[sl][m], 1e-6))
        if la.std() > 0:
            tex.append(lb.std() / la.std())
    print('  texture (sd of log2 Y inside, B/A) over %d components of 50 px or more: %s' % (
        len(tex), q(np.array(tex), (5, 50, 95))))
    del grown
    # hue
    hs = []
    for r in range(0, H, 512):
        a = np.asarray(ma[r:r + 512]).astype(np.float32)
        b = np.asarray(mb[r:r + 512]).astype(np.float32)
        m = (a.max(-1) > 0.5) & (a.min(-1) > 1e-4) & (b.min(-1) > 1e-4)
        if not m.any():
            continue
        ha = np.stack([np.log2(a[m][:, 0] / a[m][:, 1]), np.log2(a[m][:, 2] / a[m][:, 1])], -1)
        hb = np.stack([np.log2(b[m][:, 0] / b[m][:, 1]), np.log2(b[m][:, 2] / b[m][:, 1])], -1)
        hs.append(np.sqrt(((hb - ha) ** 2).sum(-1)))
    hs = np.concatenate(hs) if hs else np.zeros(0)
    print('hue: pixels with max channel over 0.5 in A: %d; distance B-A (stops) p50 %.4f p99 %.4f p99.9 %.4f; '
          'over 0.1 %d, over 0.25 %d, over 0.5 %d' % (
              len(hs), *np.percentile(hs, [50, 99, 99.9]), (hs > 0.1).sum(), (hs > 0.25).sum(), (hs > 0.5).sum()))
    # rims
    f = ya > 4.0
    print('rims: pixels with Y_A > 4: %d' % f.sum())
    if f.any():
        dist = ndi.distance_transform_edt(~f).astype(np.float32)
        for lo_, hi_ in ((1, 4), (4, 16), (16, 64), (64, 256)):
            ring = (dist >= lo_) & (dist < hi_)
            ra, rb = ya[ring], yb[ring]
            ok = ra > 1e-4
            r_ = rb[ok] / ra[ok]
            print('  ring %3d-%3d px: n %d, mean Y_A %.4f, mean Y_B / mean Y_A %.4f; darker by >5 %% %.4f, '
                  'brighter by >5 %% %.4f' % (lo_, hi_, ring.sum(), ra.mean(), rb.mean() / ra.mean(),
                                               (r_ < 0.95).mean(), (r_ > 1.05).mean()))
        del dist
    # ground
    p999 = np.percentile(ya[:th * T, :tw * T].reshape(th, T, tw, T).transpose(0, 2, 1, 3).reshape(th, tw, -1),
                         99.9, axis=-1)
    g = np.kron(p999 < 0.002, np.ones((T, T), bool))
    ga, gb = ya[:th * T, :tw * T][g], yb[:th * T, :tw * T][g]
    if len(ga):
        print('ground: %d tiles; mean Y_A %.3e Y_B %.3e; largest |dY| %.3e; largest Y_B %.3e; pixels changed %d' % (
            (p999 < 0.002).sum(), ga.mean(), gb.mean(), np.abs(gb - ga).max(), gb.max(), (gb != ga).sum()))


if __name__ == '__main__':
    main()

"""Review qf-restack, the replacement: where and in which band two linear masters of one capture differ.

    python -I masterdiff.py <a master.tiff> <b master.tiff> <out prefix>
    python -I masterdiff.py --control <a master.tiff> <out prefix>

Both read only (memmap). Luma Y (BT.709) coded as its cube root (closer to how the eye weighs light, and so
that a glint at 30 times white does not drown the rest). d = code(b) - code(a), split into three bands:
low = G16(d) (Gaussian sigma 16 px), mid = G1(d) - G16(d), fine = d - G1(d). Reports:
  - samples that differ (any channel) and the largest |b - a| (linear);
  - the share of d's energy in each band, over the frame;
  - per 256 px tile: rms of each band of d, the tile's own fine band of a (rms of code(a) - G1(code(a))),
    the fine-band ratio F = fine rms of b over that of a, and the tile's mean of d over its mean code (a level
    change, relative);
  - the shift of b against a by phase correlation of code(Y) on a grid of 512 px tiles with structure.
Writes <prefix>-tiles.txt (tiles by fine rms of d, largest first) and <prefix>-summary.txt.

--control makes b from a's top-left 2048 x 2048 in three ways and reports the same numbers: b1 = a sharpened
(unsharp mask, sigma 0.6, amount 0.3: a restoration-like change), b2 = a shifted by 0.5 px (sub-pixel
interpolation), b3 = a times 1.02 (a level change). Expected: b1 fine and mid with a low share near zero and
no shift; b2 a measured shift of 0.5; b3 most energy in low.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

K = np.array([0.2126, 0.7152, 0.0722], np.float32)
T = 256


def code(p):
    return np.cbrt(np.maximum(p @ K, 0))


def bands(d):
    g1 = ndi.gaussian_filter(d, 1)
    g16 = ndi.gaussian_filter(d, 16)
    return g16, g1 - g16, d - g1


def pc(a, b):
    fa, fb = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    r = fb * np.conj(fa)
    c = np.fft.ifft2(r / (np.abs(r) + 1e-12)).real
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    n = c.shape[0]

    def para(m, z, p):
        den = m - 2 * z + p
        return 0.0 if den == 0 else 0.5 * (m - p) / den

    sy = iy + para(c[(iy - 1) % n, ix], c[iy, ix], c[(iy + 1) % n, ix])
    sx = ix + para(c[iy, (ix - 1) % n], c[iy, ix], c[iy, (ix + 1) % n])
    return (sx - n if sx > n / 2 else sx), (sy - n if sy > n / 2 else sy)


def d_core_mean(cb, ca, s):
    return (cb[s].mean() - ca[s].mean()) / max(float(ca[s].mean()), 1e-3)


def compare(A, B, prefix, label):
    h, w = A.shape[:2]
    m = 48
    e = np.zeros(3)
    ndiff, dmax = 0, 0.0
    rows = []
    for y0 in range(0, h - h % T, T):
        ya, yb = max(0, y0 - m), min(h, y0 + T + m)
        a = np.asarray(A[ya:yb]).astype(np.float32)
        b = np.asarray(B[ya:yb]).astype(np.float32)
        core = slice(y0 - ya, y0 - ya + T)
        ndiff += int((a[core] != b[core]).any(-1).sum())
        dmax = max(dmax, float(np.abs(b[core] - a[core]).max()))
        ca, cb = code(a), code(b)
        lo, mi, fi = bands(cb - ca)
        afine = ca - ndi.gaussian_filter(ca, 1)
        bfine = cb - ndi.gaussian_filter(cb, 1)
        for i, band in enumerate((lo, mi, fi)):
            e[i] += float((band[core] ** 2).sum())
        for x0 in range(0, w - w % T, T):
            s = (core, slice(x0, x0 + T))
            fa = float(np.sqrt((afine[s] ** 2).mean()))
            fb = float(np.sqrt((bfine[s] ** 2).mean()))
            rows.append((float(np.sqrt((fi[s] ** 2).mean())), float(np.sqrt((mi[s] ** 2).mean())),
                         float(d_core_mean(cb, ca, s)), fa, fb / max(fa, 1e-6), float(ca[s].mean()), x0, y0))
    shifts = []
    for y0 in range(256, h - 768, 768):
        for x0 in range(256, w - 768, 768):
            a = code(np.asarray(A[y0:y0 + 512, x0:x0 + 512]).astype(np.float32))
            if a.std() < 0.02:
                continue
            b = code(np.asarray(B[y0:y0 + 512, x0:x0 + 512]).astype(np.float32))
            shifts.append(pc(a, b))
    sh = np.array(shifts) if shifts else np.zeros((0, 2))
    share = e / max(e.sum(), 1e-12)
    rows.sort(reverse=True)
    lit = [r for r in rows if r[5] > 0.1]
    lows = np.abs(np.array([r[2] for r in lit])) if lit else np.zeros(1)
    with open(prefix + '-summary.txt', 'w', encoding='utf-8') as f:
        f.write('%s\n' % label)
        f.write('samples (pixels) differing in any channel: %d of %d; largest |b - a| %.4f (linear)\n' % (
            ndiff, (h - h % T) * w, dmax))
        f.write('energy of d by band (cube-root luma): low (sigma > 16 px) %.4f, mid (1-16 px) %.4f, fine (< 1 px) '
                '%.4f\n' % tuple(share))
        f.write('tile level change |mean d| / mean code over %d lit tiles (mean code > 0.1): max %.4f, p99 %.4f, '
                'median %.5f (0.0066 is 2 %% of light)\n' % (len(lit), lows.max(), np.percentile(lows, 99),
                                                          np.median(lows)))
        if len(sh):
            f.write('shift of b against a over %d tiles: median (%+.3f, %+.3f) px, largest |shift| %.3f px\n' % (
                len(sh), np.median(sh[:, 0]), np.median(sh[:, 1]), np.abs(sh).max()))
        fr = np.array([r[4] for r in rows if r[3] > 0.005])
        if len(fr):
            f.write('fine-band ratio b / a over tiles with detail (fine rms of a > 0.005): median %.3f, p5 %.3f, '
                    'p95 %.3f over %d tiles\n' % (np.median(fr), np.percentile(fr, 5), np.percentile(fr, 95),
                                                  len(fr)))
    with open(prefix + '-tiles.txt', 'w', encoding='utf-8') as f:
        f.write('# fine_rms_d mid_rms_d rel_level_change fine_rms_a F_ratio mean_code_a x y\n')
        for r in rows:
            f.write('%.5f %.5f %+.5f %.5f %.3f %.3f %d %d\n' % r)
    print(open(prefix + '-summary.txt', encoding='utf-8').read())


def main():
    if sys.argv[1] == '--control':
        a = np.asarray(tifffile.memmap(sys.argv[2], mode='r')[2048:4096, 3072:5120]).astype(np.float32)
        b1 = a + 0.3 * (a - ndi.gaussian_filter(a, (0.6, 0.6, 0)))
        b2 = ndi.shift(a, (0.0, 0.5, 0), order=3, mode='nearest')
        b3 = a * 1.02
        for name, b in (('b1 sharpened', b1), ('b2 shifted 0.5 px across', b2), ('b3 times 1.02', b3)):
            compare(a, b, sys.argv[3] + '-' + name.split()[0], 'control %s' % name)
        return
    A = tifffile.memmap(sys.argv[1], mode='r')
    B = tifffile.memmap(sys.argv[2], mode='r')
    compare(A, B, sys.argv[3], '%s against %s' % (sys.argv[2], sys.argv[1]))


if __name__ == '__main__':
    main()

"""qf-depthwin: whole-frame audit of an arm against today, on linear masters (float TIFF, RGB; read only).

    python -I audit.py <today master> <arm master> <out prefix>
    python -I audit.py control <today master> <out prefix>     the measures made to fail (arms made in memory)

Per 64 px tile on luma (BT.709 weights): the mean; two band-passes (difference of Gaussians, sigma 0.7 to 1.4 and
1.4 to 2.8 master px) as rms; the share of pixels whose luma moved by more than 3 % and 0.002 of white. Then:
- detail: tiles with texture (today's band-1 rms over 4 x the median band-1 rms of the smoothest lit tenth) whose
  arm/today rms ratio in either band is under 0.85 (the line) and the 1st percentile of each ratio;
- noise: in the smoothest lit tenth (lit: tile mean over 0.01; smooth: lowest band-1 rms over mean), the median
  band-1 ratio (line at most 1.10);
- voids: pixels where the arm is under half of today and today is over the frame's 20th luma percentile and over
  0.005 of white, 8-connected; components of 4 px or more (line: none);
- ground: tiles with today's mean under 1e-3, the largest change of the tile mean (line under 1e-4);
- the 20 tiles that change most (mean |d luma| over today's tile mean), for the eye.
Writes <prefix>-tiles.npz and <prefix>-summary.txt.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

T = 64
STRIP = 512
PAD = 16
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def strip_luma(m, y0, y1):
    H = m.shape[0]
    a0, a1 = max(y0 - PAD, 0), min(y1 + PAD, H)
    a = np.asarray(m[a0:a1]).astype(np.float32) @ LUMA
    return a, y0 - a0, y0 - a0 + (y1 - y0)


def bands(y):
    g07 = ndi.gaussian_filter(y, 0.7)
    g14 = ndi.gaussian_filter(y, 1.4)
    g28 = ndi.gaussian_filter(y, 2.8)
    return g07 - g14, g14 - g28


def tiles(v, fn):
    h, w = v.shape
    return fn(v[:h // T * T, :w // T * T].reshape(h // T, T, w // T, T), axis=(1, 3))


def run(today, arm, prefix, transform=None):
    mt = tifffile.memmap(today, mode='r')
    ma = None if transform else tifffile.memmap(arm, mode='r')
    H, W = mt.shape[:2]
    ty, tx = H // T, W // T
    # The frame's 20th luma percentile from a subsample.
    sub = np.asarray(mt[::8, ::8]).astype(np.float32) @ LUMA
    p20 = float(np.percentile(sub, 20))
    # Voids are judged only where today is lit: over the 20th percentile and over 0.005 of white (a dark ground's
    # noise halves and doubles by itself).
    vfloor = max(p20, 0.005)
    out = {k: np.zeros((ty, tx), np.float64) for k in ('mt', 'ma', 'b1t', 'b1a', 'b2t', 'b2a', 'chg', 'dab')}
    void = np.zeros((ty * T, tx * T), bool)
    hole = np.zeros((ty * T, tx * T), bool)
    for y0 in range(0, ty * T, STRIP):
        y1 = min(y0 + STRIP, ty * T)
        yt, s0, s1 = strip_luma(mt, y0, y1)
        if transform:
            ya = transform(yt, y0 - s0)
        else:
            ya, _, _ = strip_luma(ma, y0, y1)
        bt1, bt2 = bands(yt)
        ba1, ba2 = bands(ya)
        sl = (slice(s0, s1), slice(0, tx * T))
        r = slice(y0 // T, y1 // T)
        out['mt'][r] = tiles(yt[sl], np.mean)
        out['ma'][r] = tiles(ya[sl], np.mean)
        out['b1t'][r] = np.sqrt(tiles(bt1[sl] ** 2, np.mean))
        out['b1a'][r] = np.sqrt(tiles(ba1[sl] ** 2, np.mean))
        out['b2t'][r] = np.sqrt(tiles(bt2[sl] ** 2, np.mean))
        out['b2a'][r] = np.sqrt(tiles(ba2[sl] ** 2, np.mean))
        d = np.abs(ya[sl] - yt[sl])
        out['chg'][r] = tiles(((d > 0.03 * np.abs(yt[sl])) & (d > 0.002)).astype(np.float32), np.mean)
        out['dab'][r] = tiles(d, np.mean)
        void[y0:y1] = (ya[sl] < 0.5 * yt[sl]) & (yt[sl] > vfloor)
        # A hole: also under half of the arm's own 9 x 9 median, where today is not itself a hole there (today at
        # least 0.75 of its own 9 x 9 median). Haze removal darkens broadly and is not a hole.
        c0 = void[y0:y1]
        if c0.any():
            ma9 = ndi.median_filter(ya, 9)[sl]
            mt9 = ndi.median_filter(yt, 9)[sl]
            hole[y0:y1] = c0 & (ya[sl] < 0.5 * ma9) & (yt[sl] >= 0.75 * mt9)
    lab, n = ndi.label(void, structure=np.ones((3, 3)))
    sizes = ndi.sum(void, lab, index=np.arange(1, n + 1)) if n else np.zeros(0)
    big = np.nonzero(sizes >= 4)[0]
    objs = ndi.find_objects(lab)
    hlab, hn = ndi.label(hole, structure=np.ones((3, 3)))
    hsizes = ndi.sum(hole, hlab, index=np.arange(1, hn + 1)) if hn else np.zeros(0)
    hobjs = ndi.find_objects(hlab)
    hbig = np.nonzero(hsizes >= 4)[0]
    lit = out['mt'] > 0.01
    rel = np.where(lit, out['b1t'] / np.maximum(out['mt'], 1e-9), np.inf)
    smooth = lit & (rel <= np.percentile(rel[lit], 10)) if lit.any() else lit
    noise_ref = np.median(out['b1t'][smooth]) if smooth.any() else 0.0
    tex = out['b1t'] > 4 * noise_ref
    r1 = out['b1a'] / np.maximum(out['b1t'], 1e-12)
    r2 = out['b2a'] / np.maximum(out['b2t'], 1e-12)
    ground = out['mt'] < 1e-3
    dmean = np.abs(out['ma'] - out['mt'])
    score = out['dab'] / np.maximum(out['mt'], 1e-4)
    order = np.argsort(score, axis=None)[::-1][:20]
    lines = ['today %s' % today, 'arm %s' % (arm if not transform else 'control: ' + arm),
             'frame %d x %d, tiles %d x %d, luma p20 %.5f' % (W, H, tx, ty, p20),
             'detail: textured tiles %d (band-1 rms over 4 x %.5f); band 1 ratio p1 %.3f p50 %.3f; band 2 ratio p1 '
             '%.3f p50 %.3f; tiles under 0.85 in either band: %d' % (
                 tex.sum(), noise_ref, np.percentile(r1[tex], 1), np.median(r1[tex]), np.percentile(r2[tex], 1),
                 np.median(r2[tex]), int(((r1 < 0.85) | (r2 < 0.85))[tex].sum())),
             'noise: smoothest lit tenth %d tiles, band-1 ratio median %.3f p90 %.3f' % (
                 smooth.sum(), np.median(r1[smooth]), np.percentile(r1[smooth], 90)),
             'voids: pixels %d in %d components; components of 4 px or more: %d (largest %d)' % (
                 int(void.sum()), n, len(big), int(sizes.max()) if n else 0),
             'holes (voids that are also local holes in the arm and not in today): pixels %d, components of 4 px '
             'or more: %d (largest %d)' % (int(hole.sum()), len(hbig), int(hsizes.max()) if hn else 0),
             'ground: tiles %d, largest change of the tile mean %.2e' % (
                 ground.sum(), dmean[ground].max() if ground.any() else 0.0),
             'changed (|d| > 3 %% and 0.002): share of the frame %.4f; tiles with over 5 %% of px changed %d' % (
                 out['chg'].mean(), int((out['chg'] > 0.05).sum())),
             'luma mean ratio over lit tiles: median %.4f p1 %.4f p99 %.4f' % (
                 np.median((out['ma'] / out['mt'])[lit]), np.percentile((out['ma'] / out['mt'])[lit], 1),
                 np.percentile((out['ma'] / out['mt'])[lit], 99))]
    for i in big[np.argsort(sizes[big])[::-1]][:10]:
        sy, sx = objs[i]
        lines.append('  void component %d px at (%d, %d)' % (sizes[i], sx.start, sy.start))
    for i in hbig[np.argsort(hsizes[hbig])[::-1]][:10]:
        sy, sx = hobjs[i]
        lines.append('  hole component %d px at (%d, %d)' % (hsizes[i], sx.start, sy.start))
    lines.append('20 tiles changing most (x, y master px: mean |d| / mean, today mean, band1 ratio, changed share):')
    for o in order:
        yy, xx = np.unravel_index(o, score.shape)
        lines.append('  (%d, %d): %.3f, %.4f, %.3f, %.3f' % (xx * T, yy * T, score[yy, xx], out['mt'][yy, xx],
                                                           r1[yy, xx], out['chg'][yy, xx]))
    worst = np.argsort(np.where(tex, np.minimum(r1, r2), np.inf), axis=None)[:10]
    lines.append('10 textured tiles losing most detail (x, y: band1, band2 ratio):')
    for o in worst:
        yy, xx = np.unravel_index(o, r1.shape)
        lines.append('  (%d, %d): %.3f, %.3f' % (xx * T, yy * T, r1[yy, xx], r2[yy, xx]))
    txt = '\n'.join(lines) + '\n'
    print(txt)
    open(prefix + '-summary.txt', 'w').write(txt)
    np.savez_compressed(prefix + '-tiles.npz', **out, void_sizes=sizes)


def control(today, prefix):
    rng = np.random.default_rng(3)
    run(today, 'today itself', prefix + '-ctl-same', lambda y, o: y.copy())
    run(today, 'today blurred sigma 0.7 px', prefix + '-ctl-blur', lambda y, o: ndi.gaussian_filter(y, 0.7))

    def hole(y, o):
        z = y.copy()
        # A 3 x 3 hole every 1024 px along the strip where today is lit.
        for x in range(200, y.shape[1] - 200, 1024):
            r = o + 100 if o + 103 < y.shape[0] else y.shape[0] // 2
            z[r:r + 3, x:x + 3] *= 0.2
        return z
    run(today, 'today with planted 3 x 3 holes', prefix + '-ctl-hole', hole)

    def noisy(y, o):
        return y + (rng.normal(0, 0.008, y.shape) * (y > 0.01)).astype(np.float32)
    run(today, 'today plus white noise sigma 0.008 where lit', prefix + '-ctl-noise', noisy)


if __name__ == '__main__':
    if sys.argv[1] == 'control':
        control(sys.argv[2], sys.argv[3])
    else:
        run(sys.argv[1], sys.argv[2], sys.argv[3])

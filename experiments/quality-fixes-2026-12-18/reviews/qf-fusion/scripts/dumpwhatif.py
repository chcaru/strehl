"""qf-review-fusion: what-if arithmetic on the lane's finish dumps (STREHL_QF_FINISH_DUMP), restoration off.

    python -I dumpwhatif.py <dump dir> <call> [<box name>=x,y,w,h ...]

The dump holds the twelve site planes over a region (level-0 plane coordinates; slots as the lane's
finishdump.py: red 0 6 8 10, green 4 1 2 11, blue 5 7 9 3). Values are camera DN above black; white 15871 DN.

For each box (master px), counts per 10 000 px of the green speckle (the lane's rule: G over 1.5 x its 7 x 7
median, over 0.02 of white, over 1.3 x max(R, B)) and of the any-colour rule (any of R, G, B over 1.5 x its
own median and over 0.02 of white), for these reconstructions, each then clamped to the dump's hull [lo, hi]:

  as-dumped  post (control: must equal the pre clamped here)
  shift d    pre + d x white, for d in a grid (the reconstruction moved against the floor)
  mean>=k    pre with levels k and coarser taken from the frames' plain mean (mean_contrib) instead of the
             selection: the reconstruction a coarse average would give, all else as rendered
  unclamped  pre itself (no hull)

and where the reconstruction lies against the hull: the share of pixels the clamp holds at lo, the green
median of pre - lo over white.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

SLOTS = {'r': [0, 6, 8, 10], 'g': [4, 1, 2, 11], 'b': [5, 7, 9, 3]}
SITES = [(0, 0), (1, 0), (0, 1), (1, 1)]
WHITE = 15871.0
PAD = 4


def mosaic(planes, ch):
    sl = SLOTS[ch]
    h, w = planes.shape[-2:]
    out = np.zeros(planes.shape[:-3] + (2 * h, 2 * w), np.float32)
    for s, (dx, dy) in zip(sl, SITES):
        out[..., dy::2, dx::2] = planes[..., s, :, :]
    return out


def rgb(planes):
    return np.stack([mosaic(planes, c) for c in 'rgb'], -1)


def counts(img, sel_pad):
    """img [H, W, 3] in DN; returns (green, any) per 10 000 px inside the padded selection's core."""
    a = img[sel_pad]
    g = a[..., 1]
    medg = ndi.median_filter(g, 7)
    sg = (g > 1.5 * medg) & (g > 0.02 * WHITE) & (g > 1.3 * np.maximum(a[..., 0], a[..., 2]))
    sa = np.zeros(g.shape, bool)
    for c in range(3):
        v = a[..., c]
        sa |= (v > 1.5 * ndi.median_filter(v, 7)) & (v > 0.02 * WHITE)
    core = (slice(PAD, -PAD), slice(PAD, -PAD))
    return 1e4 * sg[core].mean(), 1e4 * sa[core].mean()


def main():
    d, call = pathlib.Path(sys.argv[1]), int(sys.argv[2])
    boxes = {}
    for spec in sys.argv[3:]:
        n, v = spec.split('=')
        boxes[n] = tuple(int(x) for x in v.split(','))
    meta = json.loads((d / ('f%d-meta.json' % call)).read_text())
    ld = lambda n: np.load(d / ('f%d-%s.npy' % (call, n)))
    pre, post, lo, hi = (rgb(ld(n)) for n in ('pre', 'post', 'lo', 'hi'))
    contrib, mean_c = ld('contrib'), ld('mean_contrib')  # [levels, planes, h, w]
    levels = contrib.shape[0]
    x0, y0 = meta['roi'][0] * 2, meta['roi'][1] * 2
    clamp = lambda a: np.minimum(np.maximum(a, lo), hi)
    print('== %s call %d frames %d levels %d roi(master) %d,%d %dx%d' % (
        d, call, meta['frames'], levels, x0, y0, pre.shape[1], pre.shape[0]))
    print('control: max |post - clamp(pre)| / white = %.2e' % (np.abs(post - clamp(pre)).max() / WHITE))
    # Per-level difference selected - mean, as rgb images.
    diff = [rgb(contrib[k] - mean_c[k]) for k in range(levels)]
    for name, (bx, by, bw, bh) in boxes.items():
        sx, sy = bx - x0, by - y0
        sel = (slice(sy, sy + bh), slice(sx, sx + bw))
        selp = (slice(sy - PAD, sy + bh + PAD), slice(sx - PAD, sx + bw + PAD))
        g_pre, g_lo, g_hi = pre[sel][..., 1], lo[sel][..., 1], hi[sel][..., 1]
        held = (pre[sel][..., 1] < g_lo).mean()
        print('-- box %s (%d,%d %dx%d): green pre-lo median %+.4f, lo median %.4f, hi median %.4f, '
              'held at lo %.3f' % (name, bx, by, bw, bh, np.median(g_pre - g_lo) / WHITE,
                                   np.median(g_lo) / WHITE, np.median(g_hi) / WHITE, held))
        print('   selected - mean per level, green mean / white: %s; sum L0-3 %+.4f, L4+ %+.4f' % (
            ' '.join('L%d %+.4f' % (k, diff[k][sel][..., 1].mean() / WHITE) for k in range(levels)),
            sum(diff[k][sel][..., 1].mean() for k in range(min(4, levels))) / WHITE,
            sum(diff[k][sel][..., 1].mean() for k in range(4, levels)) / WHITE))
        rows = [('as-dumped', post)]
        for dd in (-0.03, -0.02, -0.01, -0.005, 0.0, 0.005, 0.01, 0.015, 0.02, 0.03, 0.04):
            rows.append(('shift %+.3f' % dd, clamp(pre + dd * WHITE)))
        for k in (3, 4, 5, 6):
            alt = pre - sum(diff[j] for j in range(k, levels))
            rows.append(('mean>=L%d' % k, clamp(alt)))
            if k == 4:
                altpre = alt
        rows.append(('unclamped', pre))
        for lab, img in rows:
            g, a = counts(img, selp)
            extra = ''
            if lab.startswith('mean>=') or lab.startswith('shift'):
                if lab.startswith('mean>='):
                    k = int(lab[-1])
                    p = pre - sum(diff[j] for j in range(k, levels))
                else:
                    p = pre + float(lab.split()[1]) * WHITE
                extra = '; green held at lo %.3f, pre-lo median %+.4f' % (
                    (p[sel][..., 1] < g_lo).mean(), np.median(p[sel][..., 1] - g_lo) / WHITE)
            print('   %-14s green %6.1f  any %6.1f%s' % (lab, g, a, extra))


if __name__ == '__main__':
    main()

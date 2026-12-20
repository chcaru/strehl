"""qf-review-depthwin: small glints that line 2 does not cover (today's peak luma under 2), split by whether today's
glint holds a negative channel (an overshoot no light can make).

    python -I peaks2.py <today> <arm|scale:0.9>

Components: today's largest channel over 1, 8-connected, 2 px or more. Per component: peak luma arm / today; the
smallest channel anywhere in today's component (negative: an overshoot). Reported for today's peak luma 1..2 and
over 2, each split negative / non-negative: n, p5, p50, the share dimmed under 0.8 and under 0.6.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def main():
    pt, pa = sys.argv[1], sys.argv[2]
    mt = tifffile.memmap(pt, mode='r')
    H = mt.shape[0]
    yt = np.empty(mt.shape[:2], np.float32)
    mx = np.empty(mt.shape[:2], np.float32)
    mn = np.empty(mt.shape[:2], np.float32)
    for y0 in range(0, H, 512):
        a = np.asarray(mt[y0:y0 + 512, :, :3], dtype=np.float32)
        yt[y0:y0 + 512] = a @ LUMA
        mx[y0:y0 + 512] = a.max(-1)
        mn[y0:y0 + 512] = a.min(-1)
    if pa.startswith('scale:'):
        ya = yt * np.float32(float(pa[6:]))
    else:
        ma = tifffile.memmap(pa, mode='r')
        ya = np.empty_like(yt)
        for y0 in range(0, H, 512):
            ya[y0:y0 + 512] = np.asarray(ma[y0:y0 + 512, :, :3], dtype=np.float32) @ LUMA
    lab, n = ndi.label(mx > 1.0, structure=np.ones((3, 3)))
    idx = np.arange(1, n + 1)
    size = ndi.sum(np.ones_like(yt), lab, idx)
    pk = ndi.maximum(yt, lab, idx)
    pr = ndi.maximum(ya, lab, idx) / np.maximum(pk, 1e-6)
    neg = ndi.minimum(mn, lab, idx) < 0
    big = size >= 2
    print('%s vs %s: glint components (largest channel over 1, 2 px or more) %d' % (pt, pa, int(big.sum())))
    for name, band in (('today peak luma 1..2', (pk >= 1) & (pk < 2)), ('today peak luma over 2', pk >= 2),
                       ('today peak luma under 1 (a channel over 1)', pk < 1)):
        for nn, sel in (('negative channel', neg), ('no negative channel', ~neg)):
            s = big & band & sel
            if s.sum() == 0:
                print('  %s, %s: none' % (name, nn))
                continue
            r = pr[s]
            print('  %s, %s: n %d; peak ratio p5 %.3f p50 %.3f; under 0.8 %.3f, under 0.6 %.3f' % (
                name, nn, int(s.sum()), np.percentile(r, 5), np.median(r), float((r < 0.8).mean()),
                float((r < 0.6).mean())))


if __name__ == '__main__':
    main()

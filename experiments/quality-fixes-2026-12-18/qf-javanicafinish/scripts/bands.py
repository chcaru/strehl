"""Noise and detail of two pictures of one place, by spatial frequency.

    python bands.py <A> <B> <register json, A to B, or -> [<name=x,y,size> ...]

Files are HDR exports (.avif or the decoded .npy) or linear masters (.tiff). Luminance over the block's median, blocks of 64 px with
a Hann window, on the same places of A and of B (moved by the nearest whole pixel). Bands in cycles a pixel:
  0.05-0.12, 0.12-0.25, 0.25-0.36   what the lens can carry: detail and noise together
  over 0.50 (corners of the plane)  beyond the lens's cutoff (0.36 red to 0.465 blue): noise only, no detail can be there
Given: B's deviation over A's, the median over the blocks of a brightness band (nits), or for named places all their blocks.
Fooled: any blur or denoising lowers the last band without lowering noise in the others; clipped glints ring into it. So the
flat control comes first: name open ground from masters or key-off exports, where every band is noise.
"""
import json
import sys

import numpy as np

import pairsheet as Q
import pairs as P

B = 64
BANDS = ((.05, .12), (.12, .25), (.25, .36), (.5, .7))
f = np.hypot(np.fft.fftfreq(B)[:, None], np.fft.rfftfreq(B)[None])
K = [(f >= lo) & (f < hi) for lo, hi in BANDS]
W = np.hanning(B)[:, None] * np.hanning(B)[None]


def lum(name):
    if name.endswith('.tiff'):
        import tifffile
        return np.asarray(tifffile.memmap(name)) @ np.array([.2126, .7152, .0722], np.float32)
    return (np.asarray(Q.load(name)) @ P.LUM).astype(np.float32)


def power(b, rel):
    m = np.median(b, (1, 2), keepdims=True)
    v = (b - b.mean((1, 2), keepdims=True)) / (m if rel else 1)
    s = np.abs(np.fft.rfft2(v * W, axes=(1, 2))) ** 2
    return np.stack([s[:, k].mean(1) for k in K], 1), m[:, 0, 0]


def grid(a, b, m, x0, y0, x1, y1):
    u, v = [], []
    for y in range(y0, y1 - B + 1, B):
        for x in range(x0, x1 - B + 1, B):
            q = np.round(m @ [x + B / 2, y + B / 2, 1] - B / 2).astype(int)
            if 0 <= q[0] <= b.shape[1] - B and 0 <= q[1] <= b.shape[0] - B:
                u.append(a[y:y + B, x:x + B])
                v.append(b[q[1]:q[1] + B, q[0]:q[0] + B])
    return np.array(u), np.array(v)


if __name__ == '__main__':
    a, b = lum(sys.argv[1]), lum(sys.argv[2])
    m = np.eye(2, 3) if sys.argv[3] == '-' else np.array(json.load(open(sys.argv[3]))['affine'])
    places = [p.split('=') for p in sys.argv[4:]]
    print('deviation of B over A; bands', BANDS)
    for n, p in places:
        x, y, s = (int(v) for v in p.split(','))
        u, v = grid(a, b, m, x, y, x + s, y + s)
        flat = n.startswith('flat')
        r = np.sqrt(power(v, not flat)[0] / power(u, not flat)[0])
        print('  %-28s %4d blocks: %s' % (n, len(r), '  '.join('%.3f' % t for t in np.median(r, 0))))
    if not sys.argv[1].endswith('.tiff'):
        u, v = grid(a, b, m, 0, 0, a.shape[1], a.shape[0])
        ok = (u > 0).all((1, 2)) & (v > 0).all((1, 2))
        pu, mu = power(u[ok], True)
        pv, _ = power(v[ok], True)
        r = np.sqrt(pv / pu)
        for lo, hi in ((.15, .4), (.4, 1), (1, 3), (3, 10), (10, 30), (30, 200)):
            k = (mu >= lo) & (mu < hi)
            if k.sum() > 20:
                print('  body %5.2f to %3g nits       %5d blocks: %s   | noise band of A over its light %.4f' % (
                    lo, hi, k.sum(), '  '.join('%.3f' % t for t in np.median(r[k], 0)), np.median(np.sqrt(pu[k, 3]))))

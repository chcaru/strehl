"""Fixed pattern of the dark sensor that is common to frames, per photosite, and whether it keeps.

    python dsnu.py <dark tag A> <dark tag B>

Within a tag: the frames of one exposure are split into two halves (odd and even frames); the covariance
over photosites of the two half-means is the variance of the pattern the frames share (temporal noise
does not correlate between halves; a high-pass of 33 x 33 removes any smooth offset first). Reported per
CFA plane in DN, next to one frame's temporal sd, and as a share of one frame's noise power. Sites over
20 DN in either half-mean are set aside and counted (hot and swinging sites are P2's business).
Between tags: the correlation of the two tags' mean frames (same statistic), which says whether a stored
dark map would still fit hours later. Control: the two halves with one of them shifted by 16 photosites
must read zero.
"""
import sys

import numpy as np
from scipy import ndimage

import ptc
M = ptc.M


def halves(folder, names):
    P = [ptc.planes_of(M.load(folder, n)['cfa']) for n in names]
    P = [np.stack([q[c] for c in ('R', 'G1', 'G2', 'B')]).astype(np.float32) for q in P]
    return np.mean(P[0::2], 0), np.mean(P[1::2], 0), len(P)


def hp(x):
    return x - ndimage.uniform_filter(x, 33, mode='nearest')


def cov(a, b):
    keep = (np.abs(a) < 20) & (np.abs(b) < 20)
    return float(np.mean(a[keep] * b[keep]) - a[keep].mean() * b[keep].mean()), float(1 - keep.mean())


def run(tag):
    row = ptc.by_tag(tag)
    fr = M.frames_of(row['folder'])
    codes = [f[4] for f in fr]
    code = max(set(codes), key=lambda c: (codes.count(c), c))       # the exposure with most frames; the longest on a tie
    names = [f[1] for f in fr if f[4] == code]
    print('%s: exposure %.2f s, %d frames' % (tag, (code >> 16) / (code & 0xFFFF), len(names)))
    a, b, n = halves(row['folder'], names)
    res = {}
    for k, c in enumerate(('R', 'G1', 'G2', 'B')):
        ah, bh = hp(a[k]), hp(b[k])
        v, out = cov(ah, bh)
        ctl, _ = cov(ah, np.roll(bh, 16, 1))
        # temporal variance of one frame from the half difference: var(a - b) = sigma^2 (2/n_a + 2/n_b)/2 ...
        na, nb = len(names[0::2]), len(names[1::2])
        keep = (np.abs(ah) < 20) & (np.abs(bh) < 20)
        t = float(np.var((ah - bh)[keep]) / (1 / na + 1 / nb))
        res[c] = (v, ctl, t, out)
        print('%-14s %s frames %d  shared pattern sd %.3f DN (control %.4f DN^2 against %.4f)  one frame temporal sd %.3f DN  pattern / one frame noise power %.3f  set aside %.4f %%' % (
            tag, c, n, np.sqrt(max(v, 0)), ctl, v, np.sqrt(t), v / t, 100 * out))
    return (a + b) / 2, res


if __name__ == '__main__':
    ma, _ = run(sys.argv[1])
    if len(sys.argv) > 2:
        mb, _ = run(sys.argv[2])
        for k, c in enumerate(('R', 'G1', 'G2', 'B')):
            x, y = hp(ma[k]), hp(mb[k])
            keep = (np.abs(x) < 20) & (np.abs(y) < 20)
            v = float(np.mean(x[keep] * y[keep]))
            print('between tags %s: covariance %.4f DN^2 (sd %.3f DN)' % (c, v, np.sqrt(max(v, 0))))

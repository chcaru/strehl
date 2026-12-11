"""Review of p4b, the guard, question 3: B6 plane 7 (group index 6). Where its members disagree, did a member move
there (a local position unlike the group's), or is a member different in sharpness there, or neither (an edge
effect of the guard's model)? Per window of 256 photosites with detail: each member's local displacement against
member 1 (2 x 2 binned, band-passed, phase correlation 1/100 cell), and each member's high-band power over member
1's (a blur reads under 1). The same for the neighbouring group (index 5) as the control.

  python localpos.py <capture> <lane fusion dir> <out.txt>
"""
import json
import sys

import numpy as np
from skimage.registration import phase_cross_correlation

sys.path.insert(0, sys.argv[2])
import rawstack as rs  # noqa: E402

stack = sys.argv[1]
groups = rs.base_groups(stack)
RUN = (6016, 896, 8448, 4224)       # x0, y0, x1, y1 photosites: where the lane found the run of disagreeing tiles
W = 128                              # cells (256 photosites)
f = np.fft.fftfreq(W)
FR = np.hypot(f[:, None], f[None, :])
BP = ((FR > 0.03) & (FR < 0.30)).astype(float)
HI = (FR >= 0.18) & (FR < 0.30)
HANN = np.hanning(W)[:, None] * np.hanning(W)[None, :]
out = open(sys.argv[3], 'w')


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


for gi in (6, 5):
    g = groups[gi]
    bins = []
    for nm in g['files']:
        c, clip, pattern, meta = rs.common.decode(g.get('stack', stack), nm, 'C:/strehl-scratch/impl/p4b-review3/tmp')
        c = np.asarray(c, np.float32)
        H, Wd = (c.shape[0] // 2) * 2, (c.shape[1] // 2) * 2
        bins.append(c[0:H:2, 0:Wd:2] + c[1:H:2, 0:Wd:2] + c[0:H:2, 1:Wd:2] + c[1:H:2, 1:Wd:2])
    b0 = bins[0]
    h, w = b0.shape
    cand = []
    for y in range(64, h - W - 64, W // 2):
        for x in range(64, w - W - 64, W // 2):
            t = b0[y:y + W, x:x + W]
            hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
            lvl = t.mean()
            if lvl > 40 * 4:
                cand.append(((hp ** 2).mean() / lvl, y, x))
    cand.sort(reverse=True)
    rows = []
    for _, y, x in cand[:60]:
        ref = b0[y:y + W, x:x + W]
        R = np.fft.fft2((ref - ref.mean()) * HANN)
        r = [2 * x, 2 * y]
        for k in (1, 2, 3):
            mv = bins[k][y:y + W, x:x + W]
            M = np.fft.fft2((mv - mv.mean()) * HANN)
            s, _, _ = phase_cross_correlation(np.fft.ifft2(R * BP).real, np.fft.ifft2(M * BP).real, upsample_factor=100,
                                              normalization=None)
            hi = (np.abs(M[HI]) ** 2).sum() / (np.abs(R[HI]) ** 2).sum()
            r += [2 * s[1], 2 * s[0], hi]                  # photosites (x, y) displacement, high-band power ratio
        rows.append(r)
    A = np.array(rows)
    inrun = (A[:, 0] >= RUN[0]) & (A[:, 0] <= RUN[2]) & (A[:, 1] >= RUN[1]) & (A[:, 1] <= RUN[3])
    say('== group index %d (plane %d): %d windows with detail, %d inside the run' % (gi, gi + 1, len(A), inrun.sum()))
    for k in range(3):
        dx, dy, hi = A[:, 2 + 3 * k], A[:, 3 + 3 * k], A[:, 4 + 3 * k]
        mx, my = np.median(dx), np.median(dy)
        dev = np.hypot(dx - mx, dy - my)
        say('  member %d: median displacement (%.3f, %.3f); deviation from it, inside the run median %.3f (max %.3f), outside %.3f (max %.3f); high-band power over member 1, inside %.3f, outside %.3f' % (
            k + 2, mx, my, np.median(dev[inrun]) if inrun.any() else np.nan, dev[inrun].max() if inrun.any() else np.nan,
            np.median(dev[~inrun]), dev[~inrun].max(), np.median(hi[inrun]) if inrun.any() else np.nan, np.median(hi[~inrun])))
    for r, i in zip(rows, inrun):
        if i:
            say('    window (%d, %d): m2 (%+.3f, %+.3f) hi %.3f | m3 (%+.3f, %+.3f) hi %.3f | m4 (%+.3f, %+.3f) hi %.3f' % tuple(r))
out.close()

"""Census lane: where the default develop puts the picture, in 8-bit display codes, and what it flattens.

  python tone.py <tag> [...]

Over the developed picture (the desktop's default export when a ground key seeds, else `strehl develop`):
  ground share (exactly 0, 0, 0), subject luma code percentiles, share of subject pixels below code 16 and
  below code 32, share with a channel at code >= 250 (display saturated) and with all three there;
  over the display-saturated pixels: the linear master's largest channel in units of the tone white
  (median, p90, p99, max) - the range the finish folds into the last five codes;
  over the picture: unique 8-bit colours per megapixel in the darkest subject decile (posterisation probe).
Control: the counts are on the cached 8-bit view ((v + 128) // 257 of the 16-bit export), so a pixel at 16-bit
65535 reads 255 and 0 reads 0 exactly.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import look  # noqa: E402

for tag in sys.argv[1:]:
    a = look.cache8(tag, 'dev')
    m = look.master(tag)
    white, _ = look.master_white(tag)
    H, W = a.shape[:2]
    hist = np.zeros(256, np.int64)
    zero = sat1 = sat3 = n = 0
    over = []
    for ys in range(0, H, 512):
        d = np.asarray(a[ys:ys + 512])
        z = d.max(axis=2) == 0
        zero += int(z.sum())
        n += z.size
        Y = (0.2126 * d[..., 0] + 0.7152 * d[..., 1] + 0.0722 * d[..., 2])
        hist += np.bincount(np.rint(Y[~z]).astype(int), minlength=256)[:256]
        s1 = d.max(axis=2) >= 250
        sat1 += int(s1.sum())
        sat3 += int((d.min(axis=2) >= 250).sum())
        if s1.any():
            mc = np.asarray(m[ys:ys + 512, :, :3], np.float32)
            over.append(mc.max(axis=2)[s1] / white)
    sub = n - zero
    c = np.cumsum(hist) / max(1, hist.sum())
    pct = [int(np.searchsorted(c, q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95, 0.99)]
    over = np.concatenate(over) if over else np.zeros(1)
    print('%-8s ground %.3f | subject luma code p5/25/50/75/95/99 %s | below 16: %.3f below 32: %.3f | sat one channel %.5f all %.5f | master/white over saturated px: median %.2f p90 %.2f p99 %.2f max %.1f (tone white %.3f)' % (
        tag, zero / n, pct, c[15], c[31], sat1 / max(1, sub), sat3 / max(1, sub), np.median(over), np.percentile(over, 90), np.percentile(over, 99), over.max(), white))

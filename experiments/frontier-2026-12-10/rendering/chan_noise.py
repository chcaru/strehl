"""Is the fine-band floor in the dark body noise or texture? Channels of a four-shot master come from
different exposures of each site, so NOISE is independent between them while TEXTURE is common.

  python chan_noise.py <master.tiff> [level lo hi]

16 x 16 blocks at master luminance lo..hi (default 0.002..0.012), the smoothest tenth by fine-band rms of
luminance. For those: the fine band (I - Gaussian 1) of R, G, B divided by the block's channel mean
(relative units); the correlation of the bands between channels; and the independent part of each channel
(what is left of R after removing the part proportional to G, and so on), as a relative sigma.
"""
import sys
import numpy as np
from scipy import ndimage as ndi
import rl

m = rl.Master(sys.argv[1])
lo, hi = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0.002, 0.012)
B = 16
blocks = []
for y0 in range(0, m.H - 512 + 1, 512):
    v = np.asarray(m.px[y0:y0 + 512], np.float32)
    y = rl.luma(v)
    hp = [v[..., c] - ndi.gaussian_filter(v[..., c], 1) for c in range(3)]
    hy = y - ndi.gaussian_filter(y, 1)
    hh, ww = 512 // B, m.W // B
    blk = lambda a: a[:hh * B, :ww * B].reshape(hh, B, ww, B).transpose(0, 2, 1, 3).reshape(hh * ww, B * B)
    ly = blk(y).mean(1)
    sel = (ly >= lo) & (ly < hi)
    if not sel.any():
        continue
    ry = np.sqrt((blk(hy)[sel] ** 2).mean(1)) / ly[sel]
    means = [blk(v[..., c])[sel].mean(1) for c in range(3)]
    bands = [blk(hp[c])[sel] / np.maximum(means[c][:, None], 1e-9) for c in range(3)]
    blocks.append((ry, bands))
ry = np.concatenate([b[0] for b in blocks])
bands = [np.concatenate([b[1][c] for b in blocks]) for c in range(3)]
cut = np.percentile(ry, 10)
s = ry <= cut
R, G, Bc = [b[s].astype(np.float64) for b in bands]
sd = lambda a: float(np.sqrt((a ** 2).mean()))
cor = lambda a, b: float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))
print('%s: %d blocks at luminance %.4f..%.4f, smoothest tenth = %d blocks (luminance band rms <= %.4f of level)' % (sys.argv[1].split('/')[-2], len(ry), lo, hi, int(s.sum()), cut))
print('  relative band sigma  R %.4f  G %.4f  B %.4f (over 0.872 for white-noise sigma)' % (sd(R), sd(G), sd(Bc)))
print('  correlation  R-G %.3f  B-G %.3f  R-B %.3f' % (cor(R, G), cor(Bc, G), cor(R, Bc)))
for nm, a, b in (('R given G', R, G), ('B given G', Bc, G), ('G given R', G, R)):
    k = (a * b).sum() / (b * b).sum()
    print('  %s: common gain %.2f, independent part sigma %.4f' % (nm, k, sd(a - k * b)))

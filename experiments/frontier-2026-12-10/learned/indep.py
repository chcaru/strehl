"""Are the RESTORED halves as independent as the fold-only halves? (A default half render prepares every
plane's highlight exposure; if any frame of the other parity reached the picture, the halves would share
noise and Noise2Noise's target would leak.)

  python indep.py <fold-odd> <fold-even> <def-odd> <def-even>

On 64 px cells of the frame, green: the correlation coefficient of the two halves after a 9 px high-pass, for
the fold-only pair and for the restored pair, in the cells with the least structure (lowest tenth of
fold-pair correlation... no: lowest tenth of the half-mean's own high-pass energy over its noise), by level
class (ground / subject). Independent halves read about 0 where there is no structure, and the restored pair
must read no higher than the fold-only pair.
"""
import sys

import torch

import lib

fo, fe, do, de = (lib.to_t(lib.load(p))[1] for p in sys.argv[1:5])
C = 64


def cells(t):
    H, W = t.shape
    h, w = H // C, W // C
    return t[:h * C, :w * C].reshape(h, C, w, C).permute(0, 2, 1, 3).reshape(h * w, C * C)


def hp(t):
    return t - lib.box(t[None], 9)[0]


def corr(a, b):
    a, b = cells(hp(a)), cells(hp(b))
    a = a - a.mean(1, keepdim=True)
    b = b - b.mean(1, keepdim=True)
    return (a * b).sum(1) / ((a * a).sum(1) * (b * b).sum(1)).sqrt().clamp_min(1e-30)


cf, cd = corr(fo, fe), corr(do, de)
lev = cells(0.5 * (fo + fe)).mean(1)
ref = torch.quantile(lev[::3], 0.9)
ground = lev < 0.02 * ref
for name, m in (('ground', ground), ('subject', ~ground)):
    q = torch.quantile(cf[m], 0.2)
    low = m & (cf <= q)          # the least structured fifth of cells, chosen on the FOLD pair
    print('%-8s cells %5d: median correlation fold-only %.3f, restored %.3f | least structured fifth (by the fold-only pair): fold-only %.3f, restored %.3f'
          % (name, int(m.sum()), cf[m].median(), cd[m].median(), cf[low].median(), cd[low].median()))

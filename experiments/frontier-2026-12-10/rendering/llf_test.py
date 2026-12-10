"""Controls for llf.py and the planted-texture measure.

1. Identity: alpha 1, beta 1 must return the input.
2. A synthetic scene: a body at -4 stops with a +-0.1 stop fine texture and a 5-stop step to a bright slab
   carrying the same texture. With beta 0.5 the step must fall to about 2.5 stops (it is 5 = sigma + beta
   (5 - sigma) -> 1 + 2 = 3 for sigma 1) and the texture must keep gain 1 on both sides; a global gamma 0.5
   must read 0.5 for both.
"""
import numpy as np
from scipy import ndimage as ndi
import llf

rng = np.random.default_rng(5)
H = W = 512
tex = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 1.2) - ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 4)
tex = (tex / tex.std() * 0.1).astype(np.float32)
l = np.full((H, W), -4.0, np.float32)
l[:, W // 2:] += 5.0
l = l + tex
o = llf.llf(l, sigma=1.0, alpha=1.0, beta=1.0)
print('identity: max abs error %.2e stops' % float(np.abs(o - l).max()))
for beta in (0.5, 0.3):
    o = llf.llf(l, sigma=1.0, alpha=1.0, beta=beta, pivot=-4.0)
    step = float(np.median(o[:, W // 2 + 60:]) - np.median(o[:, :W // 2 - 60]))
    for nm, sl in (('dark side', (slice(40, -40), slice(40, W // 2 - 60))), ('bright side', (slice(40, -40), slice(W // 2 + 60, -40)))):
        a = tex[sl].astype(np.float64)
        b = (o[sl] - np.median(o[sl])).astype(np.float64)
        print('beta %.1f %-11s texture gain %.3f' % (beta, nm, (a * b).sum() / (a * a).sum()), end='; ')
    print('step %.2f stops (expected %.2f)' % (step, 1 + beta * 4))
    # halo: overshoot beside the step
    prof = np.median(o - tex, 0)
    left = prof[W // 2 - 60:W // 2 - 2]
    right = prof[W // 2 + 2:W // 2 + 60]
    print('   profile beside the step: dark side min %.3f max %.3f (plateau %.3f); bright side min %.3f max %.3f (plateau %.3f)'
          % (left.min(), left.max(), np.median(prof[40:W // 2 - 80]), right.min(), right.max(), np.median(prof[W // 2 + 80:-40])))
g = -4.0 + 0.5 * (l - (-4.0))
a = tex[40:-40, 40:W // 2 - 60].astype(np.float64)
b = (g[40:-40, 40:W // 2 - 60] - np.median(g[40:-40, 40:W // 2 - 60])).astype(np.float64)
print('global gamma 0.5: texture gain %.3f' % ((a * b).sum() / (a * a).sum()))

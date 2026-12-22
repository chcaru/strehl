"""The hunt's block measure (kept.py, armstat.py) on a crop of the fold's own result, before restoration, colour matrix and any cut at zero.

Block = 32 picture px (16 level-0 px). Kept = the result's fine green detail projected on the detail of the plane that is sharp there, both
from the hunt: its raws' sharp detail `sharp.npy`, power P and sharp plane k (`kept.npz`). 1 = all, 0 = none. The unit is DN.
Can be fooled: noise lowers nothing and raises nothing on average (it does not go with the sharp detail); a result with exaggerated contrast
reads over 1; any plane that shows the same texture less sharp reads between 0 and 1.
"""
import pathlib
import sys

import numpy as np

import fold as F

sys.dont_write_bytecode = True
H = 'C:/strehl-scratch/impl/wt/qf-javanicahunt/experiments/quality-fixes-2026-12-18/qf-javanicahunt/scripts'
KEPT = pathlib.Path('C:/strehl-scratch/impl/qf-javanicahunt/kept')
sys.path.insert(1, H)
_a, sys.argv = sys.argv, ['kept.py', '-']
import kept as K  # noqa: E402
sys.argv = _a

z = np.load(KEPT / 'kept.npz')
k_, p_, _, tex_ = K.judge(z['P'], z['Q'])
use_ = tex_ & K.animal(z['L'])
kd_ = np.load(KEPT / 'judge.npz')['kept']            # the default master's kept
sharp_ = np.load(KEPT / 'sharp.npy', mmap_mode='r')
near_ = None


class Rect:
    def __init__(self, r, margin=192):
        x, y, w, h = F.RECTS[r]
        self.s = np.s_[y // 16:(y + h) // 16, x // 16:(x + w) // 16]
        self.k, self.p, self.use, self.kd, self.L = (v[self.s] for v in (k_, p_, use_, kd_, z['L']))
        self.sharp = np.asarray(sharp_[self.s], np.float32)
        m = margin // 16
        inner = np.zeros(self.k.shape, bool)
        inner[(m if y else 0):(None if y + h >= 3168 else -m), m:-m] = 1
        self.use = self.use & inner
        self.bx, self.by = np.meshgrid(np.arange(w // 16) * 32 + 2 * x, np.arange(h // 16) * 32 + 2 * y)       # picture px
        self.lost = self.use & (self.kd < .3)
        self.held = self.use & (self.kd > .8) & (self.L < 60)

    def kept(self, green):
        """`green`: level-0 green in DN over black, numpy, the crop's size."""
        return (K.det(green) * self.sharp).mean((2, 3)) / np.maximum(self.p, 1e-9)

    def at(self, x, y, w, h):
        return (self.bx >= x) & (self.bx < x + w) & (self.by >= y) & (self.by < y + h)


PLACES = {0: {'flakes north (3072,4576) 352x512': (3072, 4576, 352, 512), 'flakes south (3232,4960) 288x384': (3232, 4960, 288, 384)},
          1: {'rim right (2112,1024) 256x96': (2112, 1024, 256, 96), 'rim right (2240,1280) 192x320': (2240, 1280, 192, 320)},
          2: {}}


def line(name, q, w):
    v = q[w]
    return '%-36s %4d blocks: median %5.2f, under 0.3 %5.1f %%, under 0.6 %5.1f %%' % (name, w.sum(), np.median(v), 100 * (v < .3).mean(), 100 * (v < .6).mean())

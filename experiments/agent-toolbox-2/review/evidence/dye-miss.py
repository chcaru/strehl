"""A hidden vote that the dye does not see.   python -B dye-miss.py

shares.py proves its dye on a kernel whose hidden vote is a mean, which moves with any change of light. Kernels of this engine also vote by limits (a gate, a clamp, a greatest value). Here the vote is
hidden in a limit: the whole picture is lifted by a tenth when the brightest pixel passes 600. The one dye of shares.py (light times 1.3 plus 7) does not reach it."""
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb2-synthesis/experiments/agent-toolbox-2/synthesis')
import shares as s  # noqa: E402

k = lambda p: p.times(1.1 if p.v.max() > 600 else 1.)  # noqa: E731
p, who = s.picture()
o = k(p)
for name, f in (('the dye of shares.py', lambda v: v * 1.3 + 7), ('a dye of three times the light', lambda v: v * 3)):
    v = np.where(who == 2, f(p.v), p.v)
    q = k(s.V(v, np.stack([np.where(who == i, v, 0.) for i in range(4)])))
    moved = np.abs(q.v - o.v) > 1e-9
    print('%-32s moved %5d pixels, unaccounted %5d' % (name, moved.sum(), (moved & ~((np.abs(o.c[2]) > 0) | o.t[2])).sum()))

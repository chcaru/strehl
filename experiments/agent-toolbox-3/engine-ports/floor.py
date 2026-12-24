"""How much of a finished window lies on the engine's floor: the least value any plane had at that very pixel (the
input-range clamp, `clamp_hull`), and what the sharpest plane had there.    python -B floor.py [arm]"""
import sys
import numpy as np
import window as W

arm = sys.argv[1] if len(sys.argv) > 1 else 'none'
tap = np.memmap('G:/strehl-work/tb3-engine-ports/tap.f32', '<f4', 'r', shape=(131, 12, W.H, W.W))
out = np.fromfile(W.WIN + arm + '.f32', '<f4').reshape(12, W.H, W.W)
lo = np.full(out.shape, np.inf, 'f4')
hi = -lo
for k in range(131):
    p = np.asarray(tap[k])
    np.minimum(lo, p, out=lo)
    np.maximum(hi, p, out=hi)
on = out <= lo
print(arm, 'greens on the floor: %.1f %% of the window' % (100 * on[1:3].mean()), 'on the ceiling %.2f %%' % (100 * (out >= hi)[1:3].mean()))
r0, r1, c0, c1 = 350, 550, 18, 218
print('in the crop beside the ridge: %.1f %%' % (100 * on[1:3, r0:r1, c0:c1].mean()))
s = np.asarray(tap[106])
print('there plane 106 has %.0f DN (median), the finished picture %.0f, the floor %.0f' % tuple(
    np.median(a[1:3, r0:r1, c0:c1][on[1:3, r0:r1, c0:c1]]) for a in (s, out, lo)))

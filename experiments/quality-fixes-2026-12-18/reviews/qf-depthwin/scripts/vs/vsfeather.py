"""qf-review-depthwin, the veil prototype's review: a soft hand-over at the act map's side boundaries, as a
PIXEL-SPACE STAND-IN (not the engine's form: the engine would feather `a` at level 2 before the collapse).

    python -I vsfeather.py <today master> <arm master> <dump prefix> <out master> <sigma cells> [<step ratio>]

From the plan dump (1188 x 792 cells, 8 master px a cell): act a, depth ds, near depth znear, luma. A cell
boundary is a STEP when the unacted neighbour is far (ds <= znear - 12) and brighter than the acted cell by
<step ratio> (default 1.5): the eye's edge against the pronotum. Before blurring, unacted cells that border an
acted cell across a step are set to that cell's act (so the feather never reaches into the step side); every
other boundary is feathered. m = clip(gauss(a_ext, sigma) / a, 0, 1) on acted cells (1 elsewhere), upsampled
bilinearly to master px; out = today + m * (arm - today). The stand-in can only weaken the arm's effect, never
extend it. Prints the share of the effect kept, over the acted support and near the step.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

tp, ap, dp, op, sig = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
ratio = float(sys.argv[6]) if len(sys.argv) > 6 else 1.5
W, H = 1188, 792


def grid(name):
    return np.fromfile('%s-%s.f32' % (dp, name), '<f4').reshape(H, W)


a, ds, zn, lu = grid('act'), grid('ds'), grid('znear'), grid('luma')
acted = a > 0
ext = a.copy()
step_cells = 0
for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
    sa = np.roll(np.roll(a, dy, 0), dx, 1)        # the neighbour's act, seen from each cell
    sl = np.roll(np.roll(lu, dy, 0), dx, 1)
    sz = np.roll(np.roll(zn, dy, 0), dx, 1)
    # this cell is unacted, its neighbour is acted, and this cell is the far, brighter side of a step
    m = (~acted) & (sa > 0) & np.isfinite(ds) & (ds <= sz - 12) & (lu >= ratio * sl)
    step_cells += int(m.sum())
    ext = np.where(m, np.maximum(ext, sa), ext)
blur = ndi.gaussian_filter(ext.astype(np.float64), sig, mode='nearest')
mult = np.ones_like(a, dtype=np.float64)
mult[acted] = np.clip(blur[acted] / a[acted], 0, 1)
print('acted cells %d; far-bright step cells kept hard %d; multiplier on acted cells: mean %.3f, p10 %.3f, '
      'share under 0.5 %.3f' % (int(acted.sum()), step_cells, float(mult[acted].mean()),
                                float(np.percentile(mult[acted], 10)), float((mult[acted] < 0.5).mean())))
full = ndi.zoom(mult.astype(np.float32), 8, order=1, mode='nearest', grid_mode=True)
t = tifffile.memmap(tp, mode='r')
r = tifffile.memmap(ap, mode='r')
Hm, Wm, C = t.shape
o = tifffile.memmap(op, shape=t.shape, dtype=np.float32, photometric='rgb' if C == 3 else None)
for y in range(0, Hm, 512):
    tt = np.asarray(t[y:y + 512], np.float32)
    rr = np.asarray(r[y:y + 512], np.float32)
    mm = full[y:y + 512, :Wm, None]
    o[y:y + 512] = tt + mm * (rr - tt)
o.flush()
print('wrote', op)

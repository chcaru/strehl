"""qf-veilbuild: prove that two arms differ only inside the veil seam plan's support.

    python -I support.py <today master> <arm master> <plan dump prefix> [halo cells]

The plan acts on level-2 cells (act > 0). Its support is those cells grown by `halo` cells (default 3: the level-2
change reaches the plane through two EXPANDs, about +-2 cells, plus the lateral CA shift and the four-shot assembly),
mapped to master pixels by the master's size over the grid's (8 px a cell on a four-shot master, 4 on a plane-sized
one). Counts pixels where any channel differs bit for bit, inside and outside the support. Outside must be 0.
Prints the frame share of the support and of the acted cells.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

pt, pa, pre = sys.argv[1:4]
halo = int(sys.argv[4]) if len(sys.argv) > 4 else 3
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
gw, gh = int(info['width']), int(info['height'])
act = np.fromfile(pre + '-act.f32', dtype='<f4').reshape(gh, gw)
mt, ma = tifffile.memmap(pt, mode='r'), tifffile.memmap(pa, mode='r')
assert mt.shape == ma.shape, (mt.shape, ma.shape)
H, W = mt.shape[:2]
s = W / gw
assert abs(H / gh - s) < 1e-9 and s == int(s), (W, H, gw, gh)
s = int(s)
acted = act > 0
sup = ndi.binary_dilation(acted, structure=np.ones((3, 3), bool), iterations=halo) if halo else acted
inside = out = 0
outside_where = []
for y0 in range(0, H, 512):
    y1 = min(y0 + 512, H)
    t = np.asarray(mt[y0:y1]).view(np.uint32 if mt.dtype == np.float32 else np.uint16)
    a = np.asarray(ma[y0:y1]).view(t.dtype)
    diff = (t != a).any(axis=2) if t.ndim == 3 else (t != a)
    m = np.repeat(np.repeat(sup[y0 // s:(y1 + s - 1) // s], s, 0), s, 1)[: y1 - y0, :W]
    inside += int((diff & m).sum())
    o = diff & ~m
    out += int(o.sum())
    if o.any() and len(outside_where) < 5:
        ys, xs = np.nonzero(o)
        outside_where.append((int(xs[0]), int(ys[0] + y0)))
print('master %d x %d, grid %d x %d (%d px a cell), halo %d cells' % (W, H, gw, gh, s, halo))
print('acted cells %d (%.4f of the frame); support %.4f of the frame' % (int(acted.sum()), float(acted.mean()),
                                                                          float(sup.mean())))
print('pixels differing: inside the support %d, OUTSIDE %d%s' % (inside, out, (
    ' first at %s' % outside_where) if out else ''))
print('VERDICT: %s' % ('only the plan differs' if out == 0 else 'something besides the plan differs'))

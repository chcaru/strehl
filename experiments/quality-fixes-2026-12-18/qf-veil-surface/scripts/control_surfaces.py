"""Lane qf-veil-surface (b): control surfaces that the score must fail, written beside a real surface npz.

    python -I control_surfaces.py <dump prefix> <region> <surface npz> <out prefix>

- `<out>-const.npz`: one depth everywhere (the median of the surface's depths); alpha kept.
- `<out>-argmax.npz`: the per-pixel argmax over frames of the raw level-1 pooled evidence, with no aggregation and
  no clean-up (the map the lane's arms read, without their footprint means); alpha kept.
The score must fail these where the stack has depth (the constant) and where bokeh lies (the argmax).
"""
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402

d = DL.Dump(sys.argv[1], int(sys.argv[2]))
s = dict(np.load(sys.argv[3]))
out = sys.argv[4]
const = dict(s)
const['D'] = np.full_like(s['D'], np.nanmedian(s['D']))
np.savez_compressed(out + '-const.npz', **const)
best = None
arg = None
for f in d.frames:
    ev = d.load(f, 1, 'ev').astype(np.float32)
    if best is None:
        best, arg = ev.copy(), np.full(ev.shape, f, np.float32)
    else:
        m = ev > best
        best[m], arg[m] = ev[m], f
am = dict(s)
am['D'] = arg
np.savez_compressed(out + '-argmax.npz', **am)
print('written', out + '-const.npz', out + '-argmax.npz')

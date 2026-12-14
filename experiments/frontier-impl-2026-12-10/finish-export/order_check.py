"""The frontier round's resize-order figures re-measured on this lane's scarab master (lane finish-export).

  python order_check.py <master.tiff>

`resize_order.py`'s method (rendering.md 3f) on the two 1520 px regions at factor 4, box filter both ways,
the round's twin of the default SDR chain with D1's placement: D develops at native size and averages
display-linear light; S averages the master and develops. Reported: share of output pixels over display
luminance 0.8 and mean display luminance, so D5's acceptance line can be read against the same master.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'frontier-2026-12-10' / 'rendering'))
import rl  # noqa: E402

m = rl.Master(sys.argv[1])


def place_d1(v):
    n = np.maximum(rl.luma(v), 0.0722 * v.max(-1))
    s_ = 1.0 / (m.white - m.black)
    y = (n - m.black) * s_
    soft = 0.5 * (y + np.sqrt(y * y + 0.004 ** 2))
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.where(n > 0, np.minimum(soft / n, s_) * m.egain, 0)
    return v * g[..., None].astype(np.float32)


m.place = place_d1


def box(a, f):
    h, w = a.shape[0] // f * f, a.shape[1] // f * f
    return a[:h, :w].reshape(h // f, f, w // f, f, -1).mean((1, 3))


res = {}
for x, y in ((6600, 2200), (4800, 2600)):
    v = m.crop(x, y, 1520, 1520)
    full = rl.srgb_decode(np.clip(m.display(v), 0, 1))
    D = box(full, 4)
    S = rl.srgb_decode(np.clip(m.display(box(v, 4).astype(np.float32)), 0, 1))
    row = {}
    for tag, im in (('full', full), ('D tone then resize', D), ('S resize then tone', S)):
        yl = rl.luma(im)
        row[tag] = {'share_over_0.8': float((yl > 0.8).mean()), 'mean': float(yl.mean())}
    res['x%d y%d' % (x, y)] = row
    print(x, y, json.dumps(row))

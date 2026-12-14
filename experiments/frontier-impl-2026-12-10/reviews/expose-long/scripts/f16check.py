"""Review of lane expose-long: control on the float16 copies. B6-d's dark tiles from its float32 master (truth)
against (a) its stored float16 tiles, raw and corrected; (b) a synthetic two-rounding copy at a 3.2 s scale
(x 3.17, float16, / 3.17, float16), raw and corrected. Needs out/B6-d2/master.tiff, a repeat render of B6-d with the same bytes."""
import json
import sys

import numpy as np
import tifffile

sys.path.insert(0, '.')
import measure as M

sel = json.loads((M.TIL / 'select.json').read_text())['tiles']
idx = [i for i, r in enumerate(sel) if r['dark']][:120]
m = tifffile.imread(str(M.OUT / 'B6-d2' / 'master.tiff'))[..., :3]
g = M.geom('B6-d')
a32 = np.stack([M.cut(m, g, sel[i]['y'], sel[i]['x']) for i in idx])
a16 = np.asarray(M.tiles('B6-d')[idx], np.float64)
s = 3.17
syn = ((a32 * s).astype(np.float16).astype(np.float64) / s).astype(np.float16).astype(np.float64)
o32 = M.own_power(a32)
for name, a, tag, sc in (('stored f16, one rounding', a16, 'B6-d', [1, 1, 1]),
                         ('synthetic two roundings at x3.17', syn, 'X', [s, s, s])):
    raw, cor = M.own_power(a), M.own_power(a, tag, sc)
    for k in ('B1', 'B2', 'B3'):
        print('%-34s %s raw %s corrected %s' % (name, k, np.round(np.median(raw[k] / o32[k], 0), 4),
                                               np.round(np.median(cor[k] / o32[k], 0), 4)))

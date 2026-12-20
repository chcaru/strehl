"""Lane qf-huekeep round 3: in each pair window, the share of above-white pixels with a Rec.2020 channel
over the peak (1000.1 nits) before the peak's map, today against hue-light (round 2, uncapped, numpy)
and hue-light capped (round 3, numpy; it agrees with the product's dump to 0.006 nits), and the cores'
light against today's.

usage: python r3_windows.py
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
import curves as C  # noqa: E402
from hk import Y709, Y2020, load  # noqa: E402
from light_np import light_form  # noqa: E402

for name, x0, y0 in (('r3-dragonfly', 5952, 2496), ('r3-dragonfly', 9024, 1536), ('r3-green-scarab', 5760, 3072),
                     ('r3-butterfly', 0, 1344), ('r3-green-gold-pub', 4800, 4224)):
    idx, pre, light, flg, meta = load(name)
    W = meta['width']
    i = np.int64(idx & 0x7FFFFFFF)
    x, y = i % W, i // W
    ab = (idx & 0x80000000) != 0
    m = ab & (x >= x0) & (x < x0 + 384) & (y >= y0) & (y < y0 + 384)
    p = pre[m]
    lin = {'today': C.to_light(C.today(p)), 'light-r2': C.to_light(light_form(p)),
           'cap': C.to_light(light_form(p, cap=True))}
    over = {k: 100 * np.mean(v.max(1) > 1000.1) for k, v in lin.items()}
    yy = p @ Y709
    core = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0) & (yy >= 2)
    lt = C.gamut_blend(lin['today']) @ Y2020
    lc = C.gamut_blend(lin['cap']) @ Y2020
    r = lc / np.maximum(lt, 1e-9)
    cs = f'cores {core.sum()}: light/today p50 {np.median(r[core]):.2f} p95 {np.percentile(r[core], 95):.2f}, over 1.25x {np.sum(r[core] > 1.25)}' if core.sum() > 20 else 'cores under 20'
    print(f'{name[3:]} ({x0},{y0}): above-white {m.sum()}; over the peak before the map: today {over["today"]:.1f} %, '
          f'hue-light r2 {over["light-r2"]:.1f} %, capped {over["cap"]:.1f} %; light/today all p50 {np.median(r):.2f} '
          f'p95 {np.percentile(r, 95):.2f}; {cs}')

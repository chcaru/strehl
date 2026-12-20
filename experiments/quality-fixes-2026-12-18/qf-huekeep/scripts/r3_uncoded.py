"""Lane qf-huekeep round 3: the product's capped `hue-light` arm (arm 6 of an r3-* dump, uncoded light after
the peak's map) against today (arm 0) and `hue` (arm 2), and the numpy copy against the product.

usage: python r2_uncoded.py <r2 dump name> [...]
"""
import json
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
import curves as C  # noqa: E402
from hk import D, Y709, Y2020, load, sat, turn, uv709, uv2020  # noqa: E402
from light_np import light_form  # noqa: E402

for name in sys.argv[1:]:
    idx, pre, light, flg, meta = load(name)
    js = json.load(open(D + name + '.json'))
    ab = (idx & 0x80000000) != 0
    p = pre[ab]
    L0, Lh, Ll = light[0][ab], light[2][ab], light[6][ab]
    npl = C.gamut_blend(C.to_light(light_form(p, cap=True)))
    err = np.abs(npl - Ll)
    print(f'\n{name}: counts {json.dumps({k: v for k, v in js.items() if isinstance(v, int)})}')
    print(f'  numpy copy against the product (above-white light): max |diff| {err.max():.4f} nits, '
          f'p99.9 {np.percentile(err, 99.9):.5f}')
    under = ~ab
    d_under = np.abs(light[6][under] - light[0][under]).max() if under.any() else 0.0
    print(f'  sampled under-white pixels: largest |hue-light - today| {d_under}')
    y0 = L0 @ Y2020
    lit = y0 > 1
    for nm, L in (('hue', Lh), ('hue-light', Ll)):
        r = (L @ Y2020) / np.maximum(y0, 1e-9)
        print(f'  {nm:9s} light/today (lit above-white) p0.1 {np.percentile(r[lit], 0.1):.3f} p5 {np.percentile(r[lit], 5):.3f} '
              f'p50 {np.median(r[lit]):.3f} p95 {np.percentile(r[lit], 95):.3f} max {r[lit].max():.2f}; under 0.8 '
              f'{100 * np.mean(r[lit] < 0.8):.2f} %; under 0.25 {np.sum(r[lit] < 0.25)}; a channel at the peak '
              f'{np.sum(L.max(1) >= 0.9999 * meta["peak"])} (today {np.sum(L0.max(1) >= 0.9999 * meta["peak"])})')
    y = p @ Y709
    cyan = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0)
    up = uv709(p)
    for lab, m in (('cores Y>=2', cyan & (y >= 2)), ('glints Y1-2', cyan & (y >= 1) & (y < 2)),
                   ('cores Y>=8', cyan & (y >= 8)), ('in-gamut Y>=1', (p.min(1) >= 0) & (y >= 1)),
                   ('all above white', np.ones(len(p), bool))):
        if m.sum() < 20:
            continue
        cells = []
        for nm, L in (('today', L0), ('hue', Lh), ('hue-light', Ll)):
            cu = uv2020(L[m])
            s = sat(cu) / np.maximum(sat(up[m]), 1e-9)
            cells.append(f'{nm} |turn| {np.median(np.abs(turn(cu, up[m]))):5.2f} sat {np.median(s):.2f} '
                         f'whitened {100 * np.mean(s < 0.5):4.1f} %')
        print(f'  {lab:15s} n={m.sum():7d}: ' + ' | '.join(cells))
    # The give-back by brightness: |turn| of `hue-light` and `hue` by log2 of pre's largest channel.
    lm = np.log2(p.max(1))
    col = sat(up) > 0.02
    cu_h, cu_l, cu_0 = uv2020(Lh), uv2020(Ll), uv2020(L0)
    rows = []
    for lo, hi in ((0, 0.5), (0.5, 1), (1, 1.5), (1.5, 2), (2, 3), (3, 9)):
        m = col & (lm >= lo) & (lm < hi)
        if m.sum() < 20:
            continue
        rows.append(f'[{lo},{hi}) n {m.sum()}: today {np.median(np.abs(turn(cu_0[m], up[m]))):.2f} '
                    f'hue {np.median(np.abs(turn(cu_h[m], up[m]))):.2f} light {np.median(np.abs(turn(cu_l[m], up[m]))):.2f}')
    print('  coloured above-white |turn| p50 by stops over white: ' + '; '.join(rows))

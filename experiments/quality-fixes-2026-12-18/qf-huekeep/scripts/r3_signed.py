"""Lane qf-huekeep round 3, a question only (nothing built): what would removing the cores' extra light
cost? The capped form's light target clamps today's negative channels to 0 (round 2's choice, against
hue-lum's specks). Variant `signed`: the same form with the target from today's signed BT.709 luminance
(k = max(1, Y(today) / Y(base)) where both are positive), then the same cap. Numpy, on dumps.

usage: python r3_signed.py <dump> [...]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
import curves as C  # noqa: E402
from hk import Y709, Y2020, load, turn, uv709, uv2020  # noqa: E402


def form(v, signed, c=0.55):
    tv = C.today(v, c)
    m = v.max(-1)
    t = C.curve1(m, c)
    s = np.clip(np.log2(np.maximum(m, 1e-12)) / 2.0, 0, 1)
    w = (s * s * (3 - 2 * s))[..., None]
    base = tv * (1 - w) + v / m[..., None] * t[..., None] * w
    if signed:
        yt, yb = tv @ Y709, base @ Y709
    else:
        yt, yb = np.maximum(tv, 0) @ Y709, np.maximum(base, 0) @ Y709
    k = np.where((yb > 0) & (yt > yb), yt / np.where(yb > 0, yb, 1), 1.0)
    lb = (base @ C.M709_2020.T).max(-1)
    lt = (tv @ C.M709_2020.T).max(-1)
    kc = np.maximum(1000.0 / 203.0, lt) / np.where(lb > 0, lb, 1)
    k = np.where(lb > 0, np.minimum(k, kc), k)
    return base * k[..., None]


for name in sys.argv[1:]:
    idx, pre, light, flg, meta = load(name)
    p = pre[(idx & 0x80000000) != 0]
    lt = C.gamut_blend(C.to_light(C.today(p)))
    y = p @ Y709
    core = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0) & (y >= 2)
    gl = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0) & (y >= 1) & (y < 2)
    up = uv709(p)
    for nm, sg in (('capped', False), ('signed', True)):
        L = C.gamut_blend(C.to_light(form(p, sg)))
        r = (L @ Y2020) / np.maximum(lt @ Y2020, 1e-9)
        t = np.abs(turn(uv2020(L), up))
        cs = (f'cores light p50 {np.median(r[core]):.2f} p95 {np.percentile(r[core], 95):.2f} over 1.25x '
              f'{np.sum(r[core] > 1.25)}, under 0.8x {100 * np.mean(r[core] < 0.8):.1f} %; turn cores '
              f'{np.median(t[core]):.2f} glints {np.median(t[gl]):.2f}') if core.sum() > 20 else 'cores under 20'
        print(f'{name} {nm}: all light p5 {np.percentile(r, 5):.2f} p50 {np.median(r):.2f}, under 0.8x '
              f'{100 * np.mean(r < 0.8):.1f} %, under 0.25x {np.sum(r < 0.25)}; {cs}')

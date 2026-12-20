"""Lane qf-huekeep rounds 2 and 3 (`cap`, the peak cap): the form `hue-light` in numpy (float64), before the product build, on
synthetic colours and on the five pictures' dumps (uncoded light through the peak's map).

usage: python light_np.py <dump> [<dump> ...]
Form (the review's clamped luminance target with its two-stop hand-over from today's own ratios):
  tv = curve(v) per channel; t = curve(m); w = smoothstep(log2 m / 2)
  base = tv (1 - w) + (v / m) t w;  k = max(1, Y(max(tv, 0)) / Y(max(base, 0)));  out = base k
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
import curves as C  # noqa: E402
from hk import Y709, Y2020, load, sat, turn, uv709, uv2020  # noqa: E402


def light_form(v, c=0.55, stops=2.0, cap=False):
    v = np.asarray(v, dtype=np.float64)
    tv = C.today(v, c)
    above = (v > 1).any(-1)
    m = v.max(-1)
    t = C.curve1(m, c)
    s = np.clip(np.log2(np.maximum(m, 1e-12)) / stops, 0, 1)
    w = (s * s * (3 - 2 * s))[..., None]
    base = tv * (1 - w) + v / m[..., None] * t[..., None] * w
    yt = np.maximum(tv, 0) @ Y709
    yb = np.maximum(base, 0) @ Y709
    k = np.where(yb > 0, np.maximum(1.0, yt / np.where(yb > 0, yb, 1)), 1.0)
    if cap:  # round 3: the largest Rec.2020 channel never over max(peak, today's own)
        lb = (base @ C.M709_2020.T).max(-1)
        lt = (tv @ C.M709_2020.T).max(-1)
        kc = np.maximum(1000.0 / 203.0, lt) / np.where(lb > 0, lb, 1)
        k = np.where(lb > 0, np.minimum(k, kc), k)
    out = base * k[..., None]
    return np.where(above[..., None], out, tv)


FORMS = (('today', C.today), ('hue', C.hue_form), ('light', light_form), ('cap', lambda v: light_form(v, cap=True)))


def falls(cols, f, e):
    n = 0
    for c in cols:
        o = f(c[None, :] * e[:, None])
        for ch in range(3):
            if c[ch] > 0:
                if np.any(np.diff(o[:, ch]) < -1e-9 * np.abs(o[1:, ch])):
                    n += 1
                    break
    return n


syn = np.array([[0.08, 0.6, 1.0], [-0.222, 0.71, 1.0], [1.0, 0.75, 0.25], [1.0, 0.05, 0.4],
                [0.3, 1.0, -0.02], [-0.416 / 1.870, 1.328 / 1.870, 1.0], [1.0, 0.8606, -0.0567],
                [1.0, 0.3055, 0.0363], [-0.1409, 0.518, 1.0], [1.0, 0.7, 0.5]])
e = 1.00001 + np.arange(4001) * 0.005
print('synthetic colours (10): gap to today at 1 + 1e-4 (relative to 1 + |today|), falls over 4000 steps')
for nm, f in FORMS[1:]:
    g = max(np.max(np.abs(f((c * 1.0001)[None])[0] - C.today(c * 1.0001)) / (1 + np.abs(C.today(c * 1.0001))))
            for c in syn)
    print(f'  {nm:6s} gap {g:.2e} (line 1e-5); colours that fall {falls(syn, f, e)}')
grey = np.array([[1.7, 1.7, 1.7], [5.0, 5.0, 5.0]])
print(f'  grey equals today: {np.array_equal(light_form(grey), C.today(grey))}, capped {np.array_equal(light_form(grey, cap=True), C.today(grey))}')

rng = np.random.default_rng(20261220)
er = 1.00001 + np.arange(2001) * 0.01
for name in sys.argv[1:]:
    idx, pre, light, flg, meta = load(name)
    ab = (idx & 0x80000000) != 0
    p = pre[ab]
    under = pre[~ab]
    ch = np.abs(light_form(under) - C.today(under)).max() if len(under) else 0.0
    L = {nm: C.gamut_blend(C.to_light(f(p))) for nm, f in FORMS}
    lin = {nm: C.to_light(f(p)) for nm, f in FORMS}
    y0 = L['today'] @ Y2020
    print(f'\n{name}: above-white {len(p)}; under-white sampled pixels changed by `light`: max {ch}')
    for nm in ('hue', 'light', 'cap'):
        r = (L[nm] @ Y2020) / np.maximum(y0, 1e-9)
        lit = y0 > 1
        print(f'  {nm:6s} light/today (lit) p0.1 {np.percentile(r[lit], 0.1):.3f} p5 {np.percentile(r[lit], 5):.3f} '
              f'p50 {np.median(r[lit]):.3f} p95 {np.percentile(r[lit], 95):.3f}; under 0.8 {100 * np.mean(r[lit] < 0.8):.2f} %; '
              f'under 0.25 {np.sum(r[lit] < 0.25)}; largest channel/today p50 '
              f'{np.median(lin[nm].max(1) / np.maximum(lin["today"].max(1), 1e-9)):.3f}; over the peak before the map '
              f'{np.sum(lin[nm].max(1) > 1000)} (today {np.sum(lin["today"].max(1) > 1000)}); over 1000.1 nits '
              f'{np.sum(lin[nm].max(1) > 1000.1)} (today {np.sum(lin["today"].max(1) > 1000.1)}); pushed over 1000.1 where today is '
              f'under it {np.sum((lin[nm].max(1) > 1000.1) & (lin["today"].max(1) <= 1000.1))}')
    y = p @ Y709
    cyan = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0)
    up = uv709(p)
    for lab, m in (('cores Y>=2', cyan & (y >= 2)), ('glints Y1-2', cyan & (y >= 1) & (y < 2)),
                   ('in-gamut Y>=1', (p.min(1) >= 0) & (y >= 1)), ('cores Y>=8', cyan & (y >= 8))):
        if m.sum() < 20:
            continue
        cells = []
        for nm in ('today', 'hue', 'light', 'cap'):
            cu = uv2020(L[nm][m])
            s = sat(cu) / np.maximum(sat(up[m]), 1e-9)
            cells.append(f'{nm} |turn| {np.median(np.abs(turn(cu, up[m]))):5.2f} sat {np.median(s):.2f} '
                         f'whitened {100 * np.mean(s < 0.5):4.1f} %')
        print(f'  {lab:13s} n={m.sum():6d}: ' + ' | '.join(cells))
    pick = rng.choice(len(p), size=min(2000, len(p)), replace=False)
    cols = p[pick] / p[pick].max(1, keepdims=True)
    gap = max(np.max(np.abs(light_form((c * 1.0001)[None])[0] - C.today(c * 1.0001)) / (1 + np.abs(C.today(c * 1.0001))))
              for c in cols)
    capf = FORMS[3][1]
    print(f'  order on {len(cols)} real colours ramped 1..21: `cap` falls on {falls(cols, capf, er)}, '
          f'`light` falls on {falls(cols, light_form, er)}, '
          f'`hue` on {falls(cols, C.hue_form, er)}; real-colour gap at 1 + 1e-4 {gap:.2e}')

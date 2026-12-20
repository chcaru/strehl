"""Review qf-review-huekeep, round 2: where do hue-light's extra peak pixels come from, and does a
capped form keep the cores' hue without pushing more of them over the peak? Numpy copies, before the
peak's gamut map (the map whitens a colour with a Rec.2020 channel over the peak or under 0).

Forms: today; hue (lane round 1); r2 (the two-stop hand-over from today's ratios, today's light
untouched by any target); hue-light (r2 at the clamped light target, as built in 48fa3c21e);
hl-cap (hue-light, but its gain k never takes the largest Rec.2020 channel over
max(peak, today's largest Rec.2020 channel)); hl-cap1 (the same cap, but k never under 1).

usage: python h10.py <dump prefix> [...]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402
from forms import hue, r2, today  # noqa: E402

WHITE, PEAK = 203.0, 1000.0


def clampY(a):
    return np.maximum(a, 0) @ col.Y709


def hue_light(v, cap=None):
    t = today(v)
    b = r2(v, 2.0)
    yt, yb = clampY(t), clampY(b)
    k = np.where((yb > 0) & (yt > yb), yt / np.where(yb > 0, yb, 1), 1.0)
    if cap is not None:
        lb = (b @ col.M709_2020.T * WHITE).max(-1)
        lt = (t @ col.M709_2020.T * WHITE).max(-1)
        allowed = np.maximum(PEAK, lt)
        kc = np.where(lb > 0, allowed / np.where(lb > 0, lb, 1), np.inf)
        k = np.minimum(k, kc)
        if cap == 'floor1':
            k = np.maximum(k, np.minimum(1.0, kc))
    return b * k[..., None]


FORMS = {'today': today, 'hue': lambda v: hue(v), 'r2': lambda v: r2(v, 2.0), 'hue-light': hue_light,
         'hl-cap': lambda v: hue_light(v, 'cap'), 'hl-cap1': lambda v: hue_light(v, 'floor1')}
for prefix in sys.argv[1:]:
    idx, rec, flg, meta = col.load_dump(prefix)
    A = (idx & 0x80000000) != 0
    pre = rec[A, 0:3].astype(np.float64)
    Y = pre @ col.Y709
    m = pre.max(1)
    cyan = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0)
    core = cyan & (Y >= 2)
    gl = cyan & (Y >= 1) & (Y < 2)
    hp, _ = col.hue_of('uv', pre @ col.M709_2020.T)
    out = {k: f(pre) for k, f in FORMS.items()}
    L = {k: o @ col.M709_2020.T * WHITE for k, o in out.items()}
    over = {k: (l > PEAK * 1.0001).any(1) | (l < -1e-6).any(1) for k, l in L.items()}
    ovp = {k: (l > PEAK * 1.0001).any(1) for k, l in L.items()}
    print(f'== {prefix.split("/")[-1]}: above-white {A.sum()}, cores {core.sum()}, glints Y1-2 {gl.sum()}')
    for k in FORMS:
        h, _ = col.hue_of('uv', L[k])
        t = np.abs(col.dh(h, hp))
        yr = (L[k] @ col.Y2020) / np.maximum(L['today'] @ col.Y2020, 1e-9)
        mx = L[k].max(1)
        print(f'{k:9s} turn |u\'v\'| cores {np.median(t[core]) if core.sum() else float("nan"):.2f} glints '
              f'{np.median(t[gl]) if gl.sum() else float("nan"):.2f} | light/today p5/p50/p95 '
              f'{np.percentile(yr, 5):.2f}/{np.median(yr):.2f}/{np.percentile(yr, 95):.2f} | over the peak: all '
              f'{ovp[k].sum()}, cores {ovp[k][core].sum()}, of cores today keeps under it {np.sum(ovp[k][core] & ~ovp["today"][core])}'
              f' | cores largest channel / peak p95 {np.percentile(mx[core] / PEAK, 95) if core.sum() else 0:.2f}')
    # decomposition: of hue-light's new over-peak cores, how many are already over in r2 (hand-over)
    new = ovp['hue-light'] & ~ovp['today']
    print(f'hue-light over the peak where today is not: {new.sum()}; of these over already in r2 (the hand-over, '
          f'today\'s light): {np.sum(new & ovp["r2"])}; only after the light target k: {np.sum(new & ~ovp["r2"])}')
    # cores today keeps under the peak: their turn with each form
    ok = core & ~ovp['today']
    for k in ('today', 'hue', 'hue-light', 'hl-cap', 'hl-cap1'):
        h, _ = col.hue_of('uv', L[k])
        print(f'   cores today keeps under the peak (n={ok.sum()}): {k} turn {np.median(np.abs(col.dh(h, hp))[ok]):.2f}, '
              f'pushed over {np.sum(ovp[k][ok])}')

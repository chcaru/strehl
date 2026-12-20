"""Lane qf-huekeep, P5 (a) after its result: can any form that keeps `pre`'s hue (the aim of P1) meet
the line as written, which compares the share of hue steps with today's?

usage: python p5pre.py <full dump name>
Pairs as in steps.py (right and down neighbours, both above white, both over 20 nits in both arms,
saturation over 0.01 in all three). New subset: both pixels with `pre`'s largest channel 2 or more,
where `hue`'s weight is 1, so its light has `pre`'s hue angle exactly (the peak's map keeps the
angle). There any hue-keeping form scores `pre`'s share by construction.
Controls of the measure: today against itself (ratio 1); `hue` with a planted 15-degree turn on a
random 5 % of above-white pixels (must read a rise against `pre`).
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import D, Y2020, hue, load, sat, uv709, uv2020  # noqa: E402

name = sys.argv[1]
idx, pre, light, flg, meta = load(name)
W = meta['width']
ab = (idx & 0x80000000) != 0
lin = np.int64(idx[ab] & 0x7FFFFFFF)
p = pre[ab]
t0 = np.fromfile(D + name + '-full-today.f32', dtype=np.float32).reshape(-1, 3)[lin].astype(np.float64)
t1 = np.fromfile(D + name + '-full-prod.f32', dtype=np.float32).reshape(-1, 3)[lin].astype(np.float64)
g = ((flg[ab] & 1) | ((flg[ab] >> 6) & 1)) == 1
order = np.argsort(lin)
sl = lin[order]
cp, c0, c1 = uv709(p), uv2020(t0), uv2020(t1)
hp, h0, h1 = hue(cp), hue(c0), hue(c1)
rng = np.random.default_rng(20261219)
plant = rng.random(len(p)) < 0.05
h1p = np.where(plant, h1 + 15.0, h1)
ok = (sat(cp) > 0.01) & (sat(c0) > 0.01) & (sat(c1) > 0.01) & (t0 @ Y2020 > 20) & (t1 @ Y2020 > 20)
a_list, b_list = [], []
for off in (1, W):
    nb = lin + off
    pos = np.searchsorted(sl, nb)
    pos = np.minimum(pos, len(sl) - 1)
    found = sl[pos] == nb
    if off == 1:
        found &= (lin % W) != W - 1
    a_list.append(np.nonzero(found)[0])
    b_list.append(order[pos[found]])
a = np.concatenate(a_list)
b = np.concatenate(b_list)
keep = ok[a] & ok[b]
a, b = a[keep], b[keep]


def share(h, m):
    d = np.abs((h[a][m] - h[b][m] + 180) % 360 - 180)
    return 100 * np.mean(d > 10) if m.sum() else float('nan')


hi = p.max(1) >= 2
wb = p.max(1) <= 1.5
dev = np.abs((h1 - hp + 180) % 360 - 180)
print(f'{name}: pixels with pre max >= 2: {hi.sum()}; |hue angle of `hue` light - pre| there: max '
      f'{dev[hi & ok].max():.2e} deg (the peak map keeps the angle)')
for lab, m in (('all above-white pairs', np.ones(len(a), bool)), ('gamut boundary', g[a] | g[b]),
               ('white boundary (pre max 1..1.5)', wb[a] | wb[b]),
               ('both pre max >= 2 (hue weight 1)', hi[a] & hi[b]),
               ('gamut boundary, both pre max >= 2', (g[a] | g[b]) & hi[a] & hi[b])):
    sp, st, sh, spl = share(hp, m), share(h0, m), share(h1, m), share(h1p, m)
    print(f'  {lab}: pairs {m.sum()}; share over 10 deg pre {sp:.2f} % today {st:.2f} % hue {sh:.2f} %; '
          f'ratio hue/today {sh / st:.2f} (line 1.10), pre/today {sp / st:.2f}, hue/pre {sh / sp:.2f}; '
          f'controls: today/today {st / st:.2f}, planted/pre {spl / sp:.2f}')

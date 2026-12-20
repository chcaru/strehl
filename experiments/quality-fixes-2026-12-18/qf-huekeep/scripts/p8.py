"""Lane qf-huekeep, P8 after its result: is the continuity tolerance mis-set, or does the form have a
real kink at white, and how large is it on screen?

usage: python p8.py <dump of the dragonfly> <dump of the green scarab> <dump of the butterfly>
For a few colours (each normalised so its largest channel is 1, then scaled by an exposure k):
  - the gap of `hue` to today at k = 1 + d, relative to today, for small d (the line asked 1e-5 at
    d = 1e-4);
  - the slope of each channel just under and just over white, today and `hue`;
  - a variant that blends from today's per-channel value instead of from the look's ratios times the
    shoulder (`c1`, not built), the same checks, to show whether the line could be met;
  - the kink in the export's terms: the PQ code (of 1023) of each Rec.2020 channel after the peak's
    map along a ramp k = 0.9 .. 1.2, step 0.001; the change of slope at white against the largest
    change of slope elsewhere on the ramp, in codes per step.
Then the variant's P1 score and luminance on the dragonfly's cores (uncoded, numpy copy).
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
import curves as C  # noqa: E402
from hk import Y709, Y2020, load, pq, sat, turn, uv709, uv2020  # noqa: E402


def c1_form(v, c=0.55, stops=1.0):
    t0 = C.today(v, c)
    above = (v > 1).any(1)
    m = v.max(1)
    t = C.curve1(m, c)
    s = np.clip(np.log2(np.maximum(m, 1e-12)) / stops, 0, 1)
    w = s * s * (3 - 2 * s)
    own = v / m[:, None] * t[:, None]
    out = t0 + (own - t0) * w[:, None]
    return np.where(above[:, None], out, t0)


FORMS = (('today', C.today), ('hue', C.hue_form), ('c1', c1_form))


def colour_near_white(name, sel):
    idx, pre, light, flg, meta = load(name)
    p = pre[(idx & 0x80000000) != 0]
    m = p.max(1)
    q = p / m[:, None]
    keep = sel(q) & (m < 1.05)
    return np.median(q[keep], axis=0), keep.sum()


cols = [('dragonfly glint (review median)', np.array([-0.416, 1.328, 1.870]) / 1.870)]
for nm, dname, sel in (('green scarab yellow, median near white', sys.argv[2], lambda q: (q[:, 0] > 0.8) & (q[:, 2] < 0.5)),
                       ('butterfly, median near white', sys.argv[3], lambda q: np.ones(len(q), bool)),
                       ('dragonfly cyan, median near white', sys.argv[1], lambda q: q[:, 0] < 0)):
    c, n = colour_near_white(dname, sel)
    cols.append((f'{nm} (n {n})', c))
cols.append(('mild in-gamut (1, 0.7, 0.5)', np.array([1.0, 0.7, 0.5])))

for lab, col in cols:
    print(f'\n{lab}: ratios {np.round(col, 4)}')
    for d in (1e-4, 1e-3, 1e-2, 1e-1):
        v = (col * (1 + d))[None, :]
        t0 = C.today(v)
        row = []
        for nm, f in FORMS[1:]:
            g = np.abs(f(v) - t0).max() / np.abs(t0).max()
            row.append(f'{nm} gap/today {g:.2e} ({g / d:.3f} d)')
        print(f'  k = 1 + {d:g}: ' + '; '.join(row))
    h = 1e-6
    for nm, f in FORMS:
        lo = (f((col * 1.0)[None, :]) - f((col * (1 - h))[None, :]))[0] / h
        hi = (f((col * (1 + h))[None, :]) - f((col * 1.0)[None, :]))[0] / h
        print(f'  {nm:5s} slope d(value)/dk per channel under white {np.round(lo, 4)} over white {np.round(hi, 4)}')
    ks = np.arange(0.9, 1.2 + 1e-9, 0.001)
    v = col[None, :] * ks[:, None]
    for nm, f in FORMS:
        L = C.gamut_blend(C.to_light(f(v)))
        code = pq(L) * 1023
        d2 = np.abs(np.diff(code, 2, axis=0))
        iw = np.argmin(np.abs(ks[1:-1] - 1.0))
        away = np.concatenate([d2[:iw - 3], d2[iw + 4:]])
        print(f'  {nm:5s} PQ code ramp 0.9..1.2 step 0.001: change of slope at white {d2[iw - 1:iw + 2].max(0).round(3)} '
              f'codes/step, largest elsewhere {away.max(0).round(3)}; slope near white {np.diff(code, axis=0)[iw].round(3)}')
    k2 = np.linspace(1.0, 21.0, 4001)
    for nm, f in FORMS[1:]:
        out = f(col[None, :] * k2[:, None])
        dm = np.diff(out, axis=0)
        bad = ((dm < -1e-12) & (out[1:] > 0)).any(1).sum()
        print(f'  {nm:5s} non-decreasing over k 1..21 (4000 steps, positive channels): {bad} decreasing steps')

idx, pre, light, flg, meta = load(sys.argv[1])
ab = (idx & 0x80000000) != 0
p = pre[ab]
y = p @ Y709
cyan = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0)
up = uv709(p)
print(f'\n{sys.argv[1]}: cyan cores and glints, uncoded light from the numpy copies')
for lab, m in (('P1 cores Y>=2', cyan & (y >= 2)), ('glints Y 1..2', cyan & (y >= 1) & (y < 2)),
               ('all above white', np.ones(len(p), bool))):
    Lt = C.gamut_blend(C.to_light(C.today(p[m])))
    for nm, f in FORMS:
        L = C.gamut_blend(C.to_light(f(p[m])))
        t = np.abs(turn(uv2020(L), up[m]))
        r = (L @ Y2020) / np.maximum(Lt @ Y2020, 1e-9)
        print(f'  {lab:15s} n={m.sum():7d} {nm:5s} |turn| p50 {np.median(t):5.2f}  luminance / today p5 {np.percentile(r, 5):.3f} '
              f'p50 {np.median(r):.3f}  largest channel over today {(f(p[m]).max(1) > C.today(p[m]).max(1) * (1 + 1e-9)).sum()}')

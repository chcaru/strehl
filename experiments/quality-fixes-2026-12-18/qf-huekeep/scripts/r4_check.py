"""Lane qf-huekeep round 4, the check before building: does the signed light target bring back what
`hue-lum` died of (near-black specks in deep blue and cyan highlights, a fall in order)?

Forms (numpy, float64, from `pre` of the dumps; peak map as the product's):
  capped  round 3 as built: k = max(1, Y(max(today,0)) / Y(max(base,0))), then the peak cap.
  signed  the target from signed BT.709 luminance: k = Y(today) / Y(base) where both are positive and
          today's is higher, else 1; then the same cap.
  lum     `hue-lum` (round 1) for reference: hue1's colour scaled to today's signed luminance, no floor.

Specks: an above-white pixel whose displayed light (Rec.2020 Y after the peak map) is under 0.25 (and
0.5) of today's; reported over all above-white pixels and over two subsets of `pre`: deep blue
(B the largest, R and G under a quarter of B) and cyan (R under 0 < G, B). Order: colours ramped over
1..21 times white in 2 001 steps; a colour falls if any channel with a positive developed value falls
(as the product's unit test), on 2 000 random above-white colours and on up to 2 000 of each subset per
picture, plus synthetic deep blues and cyans with negative channels.

usage: python r4_check.py <dump> [...]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
import curves as C  # noqa: E402
from hk import Y709, Y2020, load  # noqa: E402

PEAK = 1000.0 / 203.0


def form(v, kind, c=0.55):
    v = np.asarray(v, dtype=np.float64)
    tv = C.today(v, c)
    above = (v > 1).any(-1)
    if kind == 'lum':
        return np.where(above[..., None], lum_form(v, c), tv)
    m = v.max(-1)
    t = C.curve1(m, c)
    s = np.clip(np.log2(np.maximum(m, 1e-12)) / 2.0, 0, 1)
    w = (s * s * (3 - 2 * s))[..., None]
    base = tv + (v / m[..., None] * t[..., None] - tv) * w
    if kind == 'signed':
        yt, yb = tv @ Y709, base @ Y709
    else:
        yt, yb = np.maximum(tv, 0) @ Y709, np.maximum(base, 0) @ Y709
    ok = (yb > 0) & (yt > yb)
    k = np.where(ok, yt / np.where(ok, yb, 1), 1.0)
    lb = (base @ C.M709_2020.T).max(-1)
    lt = (tv @ C.M709_2020.T).max(-1)
    kc = np.maximum(PEAK, lt) / np.where(lb > 0, lb, 1)
    k = np.where(lb > 0, np.minimum(k, kc), k)
    return np.where(above[..., None], base * k[..., None], tv)


def lum_form(v, c):
    """hue-lum: hue1 (ratios from the look's at white to the colour's own over one stop) at today's
    signed luminance (the product's HueLum, round 1)."""
    tv = C.today(v, c)
    m = v.max(-1)
    t = C.curve1(m, c)
    s = np.clip(np.log2(np.maximum(m, 1e-12)) / 1.0, 0, 1)
    w = (s * s * (3 - 2 * s))[..., None]
    u = v / m[..., None]
    look = np.where(v == m[..., None], 1.0, C.curve1(u, c))
    out = (look + (u - look) * w) * t[..., None]
    yt, yo = tv @ Y709, out @ Y709
    ok = (yt > 0) & (yo > 0)
    k = np.where(ok, yt / np.where(ok, yo, 1), 1.0)
    return out * k[..., None]


FORMS = ('capped', 'signed', 'lum')


def falls(cols, kind, e):
    n = 0
    for col in cols:
        o = form(col[None, :] * e[:, None], kind)
        for ch in range(3):
            if col[ch] > 0 and np.any(np.diff(o[:, ch]) < -1e-9 * np.abs(o[1:, ch])):
                n += 1
                break
    return n


e = 1.00001 + np.arange(2001) * 0.01
syn = np.array([[-0.2, -0.05, 1.0], [-0.3, -0.1, 1.0], [0.02, 0.05, 1.0], [-0.1, 0.1, 1.0], [-0.05, -0.02, 1.0],
                [-0.5, 0.8, 1.0], [-0.6, 1.0, 0.7], [-0.416 / 1.87, 1.328 / 1.87, 1.0], [-0.3, 0.3, 1.0],
                [-0.8, 0.5, 1.0], [-0.15, 0.0, 1.0], [-0.25, 0.02, 1.0]])
print('synthetic deep blues and cyans (12), falls over 1..21: ' +
      ', '.join(f'{k} {falls(syn, k, e)}' for k in FORMS))
for col in syn:
    print(f'  {col}: signed Y of pre {col @ Y709:+.4f}; light/today at 1.5, 3, 8 times: ' + '; '.join(
        k + ' ' + ' '.join(f'{(C.gamut_blend(C.to_light(form(col * x, k)[None]))[0] @ Y2020) / max(C.gamut_blend(C.to_light(C.today(col * x)[None]))[0] @ Y2020, 1e-9):.2f}'
                           for x in (1.5, 3.0, 8.0)) for k in FORMS))

rng = np.random.default_rng(20261220)
for name in sys.argv[1:]:
    idx, pre, light, flg, meta = load(name)
    p = pre[(idx & 0x80000000) != 0]
    lt = C.gamut_blend(C.to_light(C.today(p))) @ Y2020
    blue = (p.argmax(1) == 2) & (p[:, 0] < 0.25 * p[:, 2]) & (p[:, 1] < 0.25 * p[:, 2])
    cyan = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0)
    print(f'\n{name}: above-white {len(p)}, deep blue {blue.sum()}, cyan {cyan.sum()}')
    for k in FORMS:
        r = (C.gamut_blend(C.to_light(form(p, k))) @ Y2020) / np.maximum(lt, 1e-9)
        cells = []
        for lab, sel in (('all', np.ones(len(p), bool)), ('deep blue', blue), ('cyan', cyan)):
            if sel.sum() == 0:
                cells.append(f'{lab} none')
                continue
            cells.append(f'{lab} under 0.25 {np.sum(r[sel] < 0.25)}, under 0.5 {np.sum(r[sel] < 0.5)}, min {r[sel].min():.3f}')
        print(f'  {k:6s} specks: ' + ' | '.join(cells))
    picks = [('random', rng.choice(len(p), size=min(2000, len(p)), replace=False))]
    for lab, sel in (('deep blue', blue), ('cyan', cyan)):
        ii = np.nonzero(sel)[0]
        if len(ii):
            picks.append((lab, rng.choice(ii, size=min(2000, len(ii)), replace=False)))
    for lab, ii in picks:
        cols = p[ii] / p[ii].max(1, keepdims=True)
        print(f'  order, {lab} ({len(ii)} colours ramped 1..21): ' + ', '.join(f'{k} falls {falls(cols, k, e)}' for k in FORMS))

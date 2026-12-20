"""Review qf-review-huekeep: numpy copies of today's shoulder, the lane's `hue` and `hue-lum`, and a
variant `r2` I did not build (ratios handed over from TODAY'S OWN per-pixel ratios, not the look's at
white, with a smoothstep weight on log2 m over `stops`). P8: continuity at white (gap at 1 + d) and
order (every channel non-decreasing in exposure). Also the hue turn and luminance along a ramp.
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402

C = 0.55


def enc(l):
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * np.abs(l) ** (1 / 2.4) - 0.055)


def dec(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def curve(l):
    l = np.asarray(l, dtype=np.float64)
    x = enc(np.maximum(l, 0))
    s = np.where(x <= 1, x + (x * x * (3 - 2 * x) - x) * C, 1 + (x - 1) * max(1 - C, 0.01))
    return np.where(l < 0, l, dec(s))


def sstep(m, stops):
    s = np.clip(np.log2(m) / stops, 0, 1)
    return s * s * (3 - 2 * s)


def today(v):
    return curve(v)


def hue(v, stops=1.0, lum=False):
    m = v.max(-1, keepdims=True)
    t = curve(m)
    u = v / m
    look = np.where(v == m, 1.0, curve(u))
    w = sstep(m, stops)
    out = (look + (u - look) * w) * t
    if lum:
        k = (today(v) @ col.Y709) / (out @ col.Y709)
        out = out * k[..., None]
    return out


def r2(v, stops=1.0, lum=False):
    """Hand over from today's own ratios at this exposure (w = 0 is today exactly)."""
    m = v.max(-1, keepdims=True)
    tv = today(v)
    tm = tv.max(-1, keepdims=True)
    u = v / m
    w = sstep(m, stops)
    out = ((tv / tm) * (1 - w) + u * w) * tm
    if lum:
        k = (tv @ col.Y709) / (out @ col.Y709)
        out = out * k[..., None]
    return out


COLS = np.array([[0.08, 0.6, 1.0], [-0.222, 0.71, 1.0], [1.0, 0.75, 0.25], [1.0, 0.05, 0.4],
                 [0.3, 1.0, -0.02], [-0.416 / 1.870, 1.328 / 1.870, 1.0]])
FORMS = {'hue': lambda v: hue(v), 'hue-lum': lambda v: hue(v, lum=True),
         'r2 1 stop': lambda v: r2(v, 1), 'r2 2 stops': lambda v: r2(v, 2),
         'r2 2 stops lum': lambda v: r2(v, 2, True), 'hue 2 stops': lambda v: hue(v, 2)}
print('P8 continuity: largest relative gap to today at 1 + d, and order (falls over 4000 steps)')
for name, f in FORMS.items():
    gaps, falls = [], 0
    for c in COLS:
        for d in (1e-3, 1e-4):
            v = c * (1 + d)
            g = np.max(np.abs(f(v[None])[0] - today(v)) / (1 + np.abs(today(v))))
            gaps.append((d, g))
        e = 1.00001 + np.arange(4001) * 0.005
        vv = c[None] * e[:, None]
        o = f(vv)
        for k in range(3):
            if c[k] >= 0:
                falls += int(np.sum(np.diff(o[:, k]) < -1e-9 * np.abs(o[1:, k])))
    g3 = max(g for d, g in gaps if d == 1e-3)
    g4 = max(g for d, g in gaps if d == 1e-4)
    print(f'{name:16s} gap at 1+1e-3 {g3:.2e}  at 1+1e-4 {g4:.2e} (line 1e-5)  falls {falls}')

print('\nAlong a ramp, the dragonfly glint colour (R:G:B -0.222 : 0.71 : 1): u\'v\' turn against the colour,'
      ' luminance against today')
c = COLS[5]
hp, _ = col.hue_of('uv', (c[None] @ col.M709_2020.T))
for e in (0.9, 0.99, 1.0, 1.01, 1.1, 1.2, 1.41, 1.68, 2.0, 2.83, 4.0, 8.0):
    v = c[None] * e
    row = [f'x{e:5.2f}']
    for name, f in [('today', today)] + list(FORMS.items()):
        o = f(v) if e > 1 else today(v)
        h, _ = col.hue_of('uv', o @ col.M709_2020.T)
        y = (o @ col.Y709)[0] / (today(v) @ col.Y709)[0]
        row.append(f'{name} {col.dh(h, hp)[0]:+6.2f} {y:4.2f}')
    print(' | '.join(row))

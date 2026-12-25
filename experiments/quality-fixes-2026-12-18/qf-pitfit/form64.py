"""The engine's form against the form as the independent review wrote it from the page alone, in 64 bits, on the bench's own replay. The line: 99 % of the values within 0.01 DN.
Twice: the page's noise, and the noise of the planes (the hidden check `engine-noise`). Needs the review's `reviews/qf-pitfit/spec3.py` (commit a8b9986a1) on the path, its two folders changed.
    python -B form64.py <window> <program's tag>        (under 6 GB; one job of hold.py's)"""
import json
import pathlib
import sys

import numpy as np

W, TAG = sys.argv[1:]
sys.argv = ['spec3.py', W, 'base']
import spec3 as s                                                                # noqa: E402

m, w, n = s.m, s.w, s.n
lo = np.full(m.shapes[0], np.inf, np.float32)
hi, vlo, vhi = -lo, np.zeros_like(lo), np.zeros_like(lo)
for q in range(n):
    d = w._read(q)
    green = .5 * (d[1] + d[2])
    for at, held, var in ((green < lo, lo, vlo), (green > hi, hi, vhi)):
        held[at], var[at] = green[at], d[-1][at]


def engine(arm):
    d = pathlib.Path('G:/strehl-work/qf-pitfit/folds/%s-%s-%s' % (TAG, W, arm))
    head = json.load(open(d / 'fold.json'))
    a, b = head['size']
    return np.fromfile(d / 'light-processor.f32', '<f4').reshape(-1, b, a), np.fromfile(d / 'pits-processor.f32', '<f4').reshape(b, a), head['processor']['pits']['check']


def tell(name, arm, form, mask):
    light, m_, check = engine(arm)
    inside = (slice(150, -150),) * 2
    off = np.abs(light - form)[(slice(None), *inside)]
    moved = np.abs(form - s.today)[(slice(None), *inside)] > .5
    a, b = np.quantile(off, .99), np.quantile(off[moved], .99)
    print('%s %s (fold.json: %s): 99 %% within %.4f DN, of the moved %.4f; over 2 DN off %d of %d; farthest %.1f; mask 99 %% within %.4f; acts on %.4f, engine %.4f: %s'
          % (W, name, check, a, b, (off > 2).sum(), off.size, off.max(), np.quantile(np.abs(m_ - mask)[inside], .99), (mask > 0).mean(), (m_ > 0).mean(), 'PASS' if a < .01 else 'FAIL'), flush=True)
    return light, m_


page, mask = s.make(s.S['page'], s.PAGE)
by_hand, by_hand_mask = tell('the form', 'pits', page, mask)
src = open(s.__file__, encoding='utf-8').read()
code = src[src.index('def make('):src.index('def keep(')]
assert code.count('slo, shi = sp(lo), sp(hi)') == 1
s.vlo, s.vhi = vlo, vhi
exec(code.replace('slo, shi = sp(lo), sp(hi)', 'slo, shi = np.sqrt(2 * vlo)[None], np.sqrt(2 * vhi)[None]'), s.__dict__)
own, own_mask = s.make(s.S['page'], s.PAGE)
theirs, theirs_mask = tell('by the planes\' noise', 'noise', own, own_mask)
tell('the wrong pair, which must fail', 'noise', page, mask)
c = (slice(150, -150),) * 2
d = np.abs(theirs - by_hand)[(slice(None), *c)]
by, at = [np.sqrt(2 * v / (1.8 + .4 * np.maximum(x, 0))) for v, x in ((vlo, lo), (vhi, hi))]
print('%s the engine, planes\' noise against by hand: the mask is over 0.05 off on %.2f %% of the sites; the light over 5 DN off on %.2f %% of the values; the spread is over 1.05 of the hand\'s on %.2f %% of the sites; at the brightest plane 99 %% within %.2f of it'
      % (W, 100 * (np.abs(theirs_mask - by_hand_mask) > .05).mean(), 100 * (d > 5).mean(), 100 * ((by > 1.05) | (at > 1.05)).mean(), np.quantile(at, .99)))

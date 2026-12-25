"""The engine's form of round 4 against the form of round 4 on the bench's own replay, in 64 bits. The line, fixed before any fold: 99 % of the values within 0.01 DN.
Two more since the review of step 3, for that line cannot tell the two noises apart on the beetle: no value over 1 DN off, and the mask within 0.0001 at 99 %. A fold passes by all three.
The replay is the independent review's `reviews/qf-pitfit/spec3.py` (commit a8b9986a1, its two folders changed); round 4's four changes are put into it here, from the page alone (q3-spec.md at 613da9f85).
Twice: the check `hand-noise` (1.8 + 0.4 v, as the pit lane's arrays have it) and the form itself (the camera's model). Must fail: the engine's fold of round 3, and the wrong pair.
    python -B form4.py <window> <program's tag> <round 3's tag>        (under 6 GB; one job of hold.py's)"""
import gc
import json
import pathlib
import sys

import numpy as np

W, TAG, OLD = sys.argv[1:]
sys.argv = ['spec3.py', W, 'base']
import spec3 as s                                                                # noqa: E402

m, w, n = s.m, s.w, s.n
m.weights = None                                                                 # the sums are made
gc.collect()
low = np.full(m.shapes[0], np.inf, np.float32)
high, vlo, vhi = -low, np.zeros_like(low), np.zeros_like(low)
for q in range(n):
    d = w._read(q)
    green = .5 * (d[1] + d[2])
    for at, held, var in ((green < low, low, vlo), (green > high, high, vhi)):
        held[at], var[at] = green[at], d[-1][at]


def spreads(v, noise, luma, var):
    """D: the noise at a site's own light, times what the merge's own variance has over the model at that plane."""
    dark, gain = noise
    model = lambda x: dark + gain * np.maximum(x.astype(float), 0)
    return np.sqrt(model(v) * (var / (model(luma) / 2)))


def share(best):
    """B: how much of the form stands, by the best factor."""
    with np.errstate(divide='ignore'):
        return np.clip(np.log(best / 1e-12) / np.log(1e9), 0, 1)


def left(x, smooth):
    """C: the smooth part taken away twice, never more than is there, never against its sign."""
    return np.where(smooth * x > 0, np.sign(x) * np.minimum(2 * np.abs(smooth), np.abs(x)), 0)


src = open(s.__file__, encoding='utf-8').read()
code = src[src.index('def make('):src.index('def keep(')]
for old, new in (('slo, shi = sp(lo), sp(hi)', 'slo, shi = spreads(lo, a["noise"], low, vlo), spreads(hi, a["noise"], high, vhi)'),
                 ("np.where(d['best'] < a['nobody'], m.levels[k], t)", "m.levels[k] + share(d['bestw']) * (t - m.levels[k])"),               # A and B
                 ("for _ in range(a['blurs']): e = sm(e)", 'e = left(e, sm(e))')):
    assert code.count(old) == 1, old
    code = code.replace(old, new)
s.__dict__.update(spreads=spreads, share=share, left=left, low=low, high=high, vlo=vlo, vhi=vhi)
exec(code, s.__dict__)


def engine(tag, arm):
    d = pathlib.Path('G:/strehl-work/qf-pitfit/folds/%s-%s-%s' % (tag, W, arm))
    head = json.load(open(d / 'fold.json'))
    a, b = head['size']
    return np.fromfile(d / 'light-processor.f32', '<f4').reshape(-1, b, a), np.fromfile(d / 'pits-processor.f32', '<f4').reshape(b, a), head['processor']['pits']


def tell(name, tag, arm, form, mask):
    light, m_, told = engine(tag, arm)
    inside = (slice(150, -150),) * 2
    off = np.abs(light - form)[(slice(None), *inside)]
    moved = np.abs(form - s.today)[(slice(None), *inside)] > .5
    a, b = np.quantile(off, .99), np.quantile(off[moved], .99)
    far = np.quantile(np.abs(m_ - mask)[inside], .99)
    print('%s %s (%s, fold.json: %s): 99 %% within %.4f DN, of the moved %.4f; over 2 DN off %d of %d; farthest %.1f; mask 99 %% within %.5f; acts on %.4f, engine %.4f: %s'
          % (W, name, tag, told['check'], a, b, (off > 2).sum(), off.size, off.max(), far, (mask > 0).mean(), (m_ > 0).mean(), ' and '.join(w for w, bad in (('LIGHT', a >= .01), ('FARTHEST', off.max() > 1), ('MASK', far > 1e-4)) if bad) + ' FAIL' if a >= .01 or off.max() > 1 or far > 1e-4 else 'PASS'), flush=True)


HAND, MODEL = (1.8, .4), (1.334 ** 2, .4040)                                     # DN^2 and DN^2 a DN: the engine's profile of this camera at ISO 100
print('%s the planes\' noise over the model\'s: least %.4f, half %.4f, 99 %% %.2f' % (W, *[float(np.quantile(np.concatenate([(v / (MODEL[0] + MODEL[1] * np.maximum(x, 0)) * 2).ravel() for v, x in ((vlo, low), (vhi, high))]), q)) for q in (0, .5, .99)]), flush=True)
form, mask = s.make(s.S['page'], s.PAGE | dict(noise=HAND))
tell('noise by hand', TAG, 'hand', form, mask)
tell('round 3, which must fail', OLD, 'pits', form, mask)
form, mask = s.make(s.S['page'], s.PAGE | dict(noise=MODEL))
tell('the form', TAG, 'pits', form, mask)
tell('round 3, which must fail', OLD, 'pits', form, mask)
tell('the wrong pair', TAG, 'hand', form, mask)
